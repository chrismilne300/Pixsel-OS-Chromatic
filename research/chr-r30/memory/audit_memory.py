import json,re,hashlib
from pathlib import Path
reports=[]
for data in ('C100','C200'):
    raw=Path(data+'.raw.log').read_text()
    record=json.loads(next(x for x in raw.splitlines() if x.startswith('{')))
    m=Path('memory_'+data+'.map').read_text()
    v=re.search(r'(?m)^_DATA\s+([0-9A-F]{8})\s+([0-9A-F]{8})\s+=\s+(\d+)\. bytes',m)
    assert v and int(v[1],16)==int(data,16) and int(v[2],16)==1185 and int(v[3])==1185
    assert re.search(r'0000C800\s+_shadow_OAM\b',m)
    x=re.search(r'([0-9A-F]{8})\s+_static_pressure\b',m)
    assert x and int(x[1],16)==int(data,16)+17
    record['link_data_range']=[data,f'{int(data,16)+1184:04X}']
    record['link_pressure_start']=x[1][-4:]
    record['map_sha256']=hashlib.sha256(m.encode()).hexdigest()
    for k in ('hardware_oam_mismatch','receipt_mismatches','static_mismatches','dma_c0','cart_writes','serial_writes'):
        assert record[k]==0
    assert record['frames']==64 and int(record['minimum_sp'],16)>=0xdba0
    assert record['dma_count']>=64 and record['dma_count']==record['dma_c8']
    if data=='C100':assert record['driver_workspace_mismatches']==224 and record['cursor_mismatches']==5 and record['selector_mismatches']==3 and record['native_fault']==1
    else:assert all(record[k]==0 for k in ('driver_workspace_mismatches','cursor_mismatches','selector_mismatches','native_fault'))
    reports.append(record)
print(json.dumps(dict(kind='independent emulator-only R28 native memory A/B with R30 reservations, not integrated transport',gbdk_archive_sha256='8a292e767610ccfa73c2c14d73e7900075b425f68329f1a8eb7697015915edad',sameboy_sha256='314df98c0998d49aed444e0f23157c42b26314e2603ad193459c23d7b0008e7c',full_menu_data_pressure=1168,total_link_data=1185,physical_access=False,release_rom=False,reports=reports),indent=2))
