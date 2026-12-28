"""Independently check R26 transport/gate receipts, not hardware.
Usage: python audit_r26.py /path/to/full.raw
The raw stdout may contain documented non-JSON prefix/suffix.
No owner archive or device opens.
"""
import copy, hashlib, json, sys
from collections import Counter
from pathlib import Path

def check(d):
    assert d['physical_access'] is False and d['physical_writes']==0
    assert d['native_parser_cpu'] is False and d['fixture_metadata_only'] is True
    totals=Counter();cases={}
    for name,case in d['scenarios'].items():
        recs=case['cpu_records'];gate=case['gate_records']
        assert len(recs)==case['cpu_calls']
        cursor=0;failed=None;counts=Counter()
        for i,g in enumerate(gate,1):
            assert g['request']==i
            a=g['raw_attempts']; assert 0<=a<=2
            chunk=recs[cursor:cursor+a];cursor+=a
            if failed is not None:
                assert not chunk and not g['returned_bytes'] and g['result']==failed
                counts['suppressed_requests']+=1
                continue
            for c in chunk:
                assert c['physical_hardware'] is False and c['effective_cart_writes']==0
                assert c['stack_balanced'] and c['guard_bytes_unchanged']
                assert c['lba']==g['lba'] and 0<=c['lba']<case['capacity']
                p=c['packet'];assert p['command']==82 and p['argument']==c['lba']
                expected=b'\xff\x52'+c['lba'].to_bytes(4,'big')+b'\xff'*3
                t=bytes.fromhex(p['tx']); assert t==expected[:len(t)]
                assert c['blocked_cart_writes']>=len(t)
                # R26 does not record a CMD12 stop or wire CRC, count exact log limitations.
                counts['blocked_cart_writes']+=c['blocked_cart_writes']
                counts['cpu_transactions']+=1
                if c['success']:
                    assert len(t)==9 and p['rx']==1 and c['source_lbas']==[c['lba']]
                    assert c['packet_lba']==c['lba'] and c['status']==0
                    assert c['returned_bytes']==c['copy_writes']==512
                    assert c['stream_reads']==515
                    assert c['cursor']==(c['lba']+1)&0xffffffff
                    counts['payload_cpu_bytes']+=512
                else:
                    assert c['returned_bytes']==c['copy_writes']==0 and c['payload_sha256'] is None
                    assert c['cursor']==0xffffffff and c['status'] in (0xd2,0xd3)
                    counts['failed_cpu_transactions']+=1
            if g['result']=='verified':
                assert a==2 and g['returned_bytes']==512 and all(c['success'] for c in chunk)
                assert [c['payload_sha256'] for c in chunk]==g['copy_sha256']==[g['reference_sha256']]*2
                assert [c['source_sha256'] for c in chunk]==[g['reference_sha256']]*2
                assert g['copy_crc32']==[g['reference_crc32']]*2
                counts['verified_pairs']+=1
            else:
                assert g['returned_bytes']==0 and g['result'] in ('transport-failed','paired-byte-mismatch')
                if g['result']=='transport-failed':
                    assert 1<=a<=2 and not chunk[-1]['success']
                else:
                    assert a==2 and all(c['success'] for c in chunk)
                    assert chunk[0]['payload_sha256']!=chunk[1]['payload_sha256']
                failed=g['result']
                counts['failed_gate_requests']+=1
        assert cursor==len(recs) and cursor<=1024
        assert case['gate_clean']==(failed is None)
        assert case['gate_fault']==str(failed)
        if failed:
            assert case['pages'][-1]['result']['valid'] is False
            assert case['pages'][-1]['result']['raw_zeroed'] is True
        cases[name]=dict(counts)
        totals.update(counts)
    return dict(cases=cases,totals=dict(totals))

def main():
    f=Path(sys.argv[1]);raw=f.read_bytes();data=raw.decode('utf-8')
    pos=data.index('{\n  "scenarios"')
    d=json.JSONDecoder().raw_decode(data[pos:])[0]
    r=check(d)
    # Verify the auditor rejects LBA drift, effective cart write, mismatched copy
    # digest and unexpected post-fault transport call in deliberately bad logs.
    for name,mutate in [
        ('lba drift',lambda x:x['scenarios']['superfloppy']['cpu_records'][0].update(lba=1)),
        ('effective cart write',lambda x:x['scenarios']['superfloppy']['cpu_records'][0].update(effective_cart_writes=1)),
        ('gate digest mismatch',lambda x:x['scenarios']['superfloppy']['gate_records'][0].update(copy_sha256=['0'*64]*2)),
        ('transport after sticky fault',lambda x:x['scenarios']['corrupt_payload']['gate_records'][-1].update(raw_attempts=1)),
    ]:
        bad=copy.deepcopy(d);mutate(bad)
        try: check(bad)
        except AssertionError: pass
        else: raise AssertionError('auditor accepted '+name)
    print(json.dumps(dict(receipt_sha256=hashlib.sha256(raw).hexdigest(),negative_auditor_checks=4,physical_access=False,**r),indent=2))
if __name__=='__main__':main()
