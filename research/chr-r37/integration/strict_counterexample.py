import sys,json,pathlib
p=pathlib.Path(sys.argv.pop(1))
exec(compile(p.read_text().split('results=[]')[0],str(p),'exec'))
assert version=='R37C'
stock=native.replay(517,'fault');base=bytearray.fromhex(stock['after_scan'])
offset=0xc4a2-0xc12a
tag=1297
for i,slot in enumerate((0,4,5)):
 base[offset+4*i:offset+4*i+4]=((tag<<4)|slot).to_bytes(4,'little')
false_match=run_view(base)
assert false_match['displayed']==['ALPHA.GB','PIXSEL LAB.GBC']
base[offset+4:offset+8]=base[offset:offset+4]
duplicate=run_view(base)
assert duplicate['displayed']==[] and duplicate['status_line']=='NO STOCK CACHE'
print(json.dumps(dict(scope='Synthetic ambiguity and duplicate controls; no physical access',false_match=false_match,duplicate=duplicate),indent=2))
