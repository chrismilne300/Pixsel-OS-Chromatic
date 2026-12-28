import json
from pathlib import Path
a=json.load(open('../evidence/menu-receipt.json'))['tests']
b=json.load(open('evidence/menu-receipt.json'))['tests']
checks=[]
for model in ('dmg','cgb'):
    for name,screen in a['PXR19F-'+model]['screens'].items():
        p=b['PXR19P-'+model]['screens'][name]
        assert screen['sha256']==p['sha256'] and screen['state']==p['state']
        checks.append({'model':model,'screen':name,'sha256':p['sha256']})
assert len(checks)==14
Path('evidence/visual-comparison.json').write_text(json.dumps({'identical':len(checks),'checks':checks},indent=2)+'\n')
print('Byte-identical screenshots + WRAM states:',len(checks))
