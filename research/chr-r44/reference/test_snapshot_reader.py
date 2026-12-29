"""R44 fixture: reuse R43 original ROM sector map, materialize sparse regular files.
Args as R43 test, preceded by R43 integration directory."""
import copy,json,os,sys,tempfile,subprocess
from pathlib import Path
r43=Path(sys.argv.pop(1));sys.path.insert(0,str(r43))
import test_real_rom_fixture as baseline
from snapshot_reader import capture,compare,Snapshot,Refused,verify_sector,load_json_file
library=r43/'catalogue43.so'
def refuse(fn):
    try:fn()
    except (Refused,OSError,ValueError,RuntimeError):return
    raise AssertionError('unexpected success')
def materialize(path,blocks,bytes_total,base):
    # Only a new local temporary regular file. Never opens existing disk/device.
    delta=base-baseline.BASE
    with open(path,'xb') as f:
        f.truncate(bytes_total)
        for old,raw in blocks.items():
            data=bytearray(raw)
            if old==0:
                data[454:458]=baseline.p32(base);data[458:462]=baseline.p32(bytes_total//512-base)
                lba=0
            elif old==baseline.BASE:
                data[28:32]=baseline.p32(base);data[32:36]=baseline.p32(bytes_total//512-base);lba=base
            else:lba=old+delta
            f.seek(lba*512);f.write(data)
def main():
    results=[]
    blocks,_=baseline.build()
    with tempfile.TemporaryDirectory(prefix='px44-snapshot-') as d:
        p=Path(d)/'8gb.img';materialize(p,blocks,8053063680,64)
        identity=p.stat()
        a=capture(library,p,'ROM Hacks/Research Builds',baseline.LONG)
        assert a['selected']['sha256']==baseline.sha(baseline.roms[1]) and a['selected']['bytes']==32768
        assert p.stat().st_mtime_ns==identity.st_mtime_ns and p.stat().st_ctime_ns==identity.st_ctime_ns
        assert a['trace'][0]['lba']==0 and a['trace'][1]['lba']==64
        results.append({'case':'8gb reference from real regular image fixture','bytes':a['disk_bytes'],'trace_sectors':a['sector_count'],'rom':a['selected']})
        # Separate fixture observation, not hardware-captured bytes.
        observed=Path(d)/'sector0.bin'
        observed.write_bytes(blocks[0])
        one=verify_sector(a,0,observed);assert one['match'] and not one['physical_origin_attested']
        results.append({'case':'single separate sector observation matches offline reference',**one})
        observed.write_bytes(bytes(512));refuse(lambda:verify_sector(a,0,observed))
        refuse(lambda:verify_sector(a,0,p))
        results.append({'case':'wrong sector and wrong observation length refused'})
        b=capture(library,p,'GB');assert len(b['rows'])==45
        results.append({'case':'45 filenames from file-backed snapshot','rows':len(b['rows']),'sectors':b['sector_count']})
        b=capture(library,p,'ROM Hacks/Research Builds',baseline.LONG);assert a==b
        result=compare(a,b);assert result['matched_sectors']==a['sector_count'] and not result['physical_origin_attested']
        results.append({'case':'independent repeat exact ordered digest match',**result})
        for kind in ('digest','order','short','invalid'):
            wrong=copy.deepcopy(b)
            if kind=='digest':wrong['trace'][0]['sha256']='0'*64
            elif kind=='order':wrong['trace'][0],wrong['trace'][1]=wrong['trace'][1],wrong['trace'][0]
            elif kind=='short':wrong['trace'].pop()
            else:wrong['trace'][0]['lba']=True
            refuse(lambda:compare(a,wrong));results.append({'case':'trace '+kind+' rejected'})
        q=Path(d)/'4gb.img';materialize(q,blocks,4008706048,8192)
        c=capture(library,q,'ROM Hacks/Research Builds',baseline.LONG)
        assert c['selected']==a['selected'] and c['trace'][1]['lba']==8192
        results.append({'case':'4gb reported geometry fixture read accepted','bytes':c['disk_bytes'],'partition_start_lba':8192,'rom':c['selected'],'trace_sectors':c['sector_count']})
        for path in (Path(d)/'missing',Path('/dev/null')):
            refuse(lambda:Snapshot(path))
        symlink=Path(d)/'sym';symlink.symlink_to(p);refuse(lambda:Snapshot(symlink))
        fifo=Path(d)/'fifo';os.mkfifo(fifo);refuse(lambda:Snapshot(fifo))
        results.append({'case':'device symlink FIFO missing refused'})
        j=Path(d)/'json';j.write_text('{"trace":[],"trace":[]}')
        refuse(lambda:load_json_file(j));refuse(lambda:load_json_file(fifo));refuse(lambda:load_json_file(symlink))
        j.write_text(json.dumps(a));assert load_json_file(j)==a
        results.append({'case':'bounded JSON parsing and duplicate key rejection'})
        cli=Path(__file__).with_name('snapshot_reader.py')
        proc=subprocess.run([sys.executable,str(cli),'capture','--library',str(library),'--image',str(q),'--directory','ROM Hacks/Research Builds','--rom',baseline.LONG],capture_output=True,check=True)
        assert json.loads(proc.stdout)==c
        results.append({'case':'CLI capture reproduces direct API receipt'})
        with Snapshot(p) as s:
            assert len(s.client.read(0))==512
            with p.open('r+b') as f:f.seek(0);f.write(b'X')
            refuse(lambda:s.client.read(0));assert s.client.closed
        results.append({'case':'temporary fixture mutation closes session'})
        refuse(lambda:capture(library,p,'../bad'))
        refuse(lambda:capture(library,q,'GB','foo.srm'))
        results.append({'case':'path traversal and save selection refused'})
        # Save only sample trace metadata in repository receipt; no ROM bytes.
        print(json.dumps({'cases':len(results),'results':results,'physical_io':False,'device_writes':False,'source_roms':'original Pixsel bytes in synthetic sparse image','example_reference':a},indent=2))
if __name__=='__main__':main()
