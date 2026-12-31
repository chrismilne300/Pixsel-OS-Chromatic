#!/usr/bin/env python3
"""Generate R09 compile-only package using exact R07 build gate; no device operation."""
import argparse, hashlib, json, shutil
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('r07',type=Path);p.add_argument('original',type=Path)
p.add_argument('original_config',type=Path);p.add_argument('patch',type=Path);p.add_argument('out',type=Path)
a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);(a.out/'patch').mkdir(exist_ok=True)
sha=lambda b:hashlib.sha256(b).hexdigest()
blob=lambda b:hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
old=json.loads((a.r07/'Diagnostic-Delta-R07.json').read_text())
m=json.loads((a.r07/'Build-Manifest-R04.json').read_text())
assert sha((a.r07/'Build-Manifest-R04.json').read_bytes())=='47cff51e3448d5349a10b49faf3507b0827e75411a654d8c94617b34ff1e89bd'
assert sha((a.r07/'Diagnostic-Delta-R07.json').read_bytes())=='a813fc3ee68053c5d55a9f8dd8dfac216dbbd10bd8e7b460eab9ce12dad0e93f'
paths=[x['path'] for x in old['source_deltas']]+['esp32t/src/rtl/EMU/cartridge_interface.v','esp32t/impl/evt1_x2_process_config.json']
pins={x['path']:x for x in m['targets']['fork_reference']['inputs']}
d=dict(old,checkpoint='CHR-R76',identity='PIXSEL-R76-ID',source_deltas=[])
for path in paths:
    name=Path(path).name
    b=(a.original_config if name=='evt1_x2_process_config.json' else a.original/path).read_bytes()
    assert len(b)==pins[path]['size'] and blob(b)==pins[path]['sha1'],path
    c=(a.patch/name).read_bytes()
    d['source_deltas'].append(dict(path=path,payload='patch/'+name,original_size=len(b),original_sha256=sha(b),original_git_blob=blob(b),patched_size=len(c),patched_sha256=sha(c),patched_git_blob=blob(c)))
    (a.out/'patch'/name).write_bytes(c)
manifest=json.dumps(d,indent=2)+'\n';(a.out/'Diagnostic-Delta-R09.json').write_text(manifest)
s=(a.r07/'Build-Gowin-R07.ps1').read_text()
def rep(x,y):
 global s
 assert s.count(x)==1,(x,s.count(x));s=s.replace(x,y,1)
s=s.replace('CHR-R72','CHR-R77').replace('R07','R09').replace('CHR-R71','CHR-R76').replace('R71','R76')
rep('a813fc3ee68053c5d55a9f8dd8dfac216dbbd10bd8e7b460eab9ce12dad0e93f',sha(manifest.encode()))
rep('@($d.source_deltas).Count -ne 4','@($d.source_deltas).Count -ne 6')
# Exact top required before applying the isolated SDC cleanup.
oldtop=old['source_deltas'][0];top=d['source_deltas'][0]
rep(f"{oldtop['patched_size']} '{oldtop['patched_sha256']}' '{oldtop['patched_git_blob']}'",
    f"{top['patched_size']} '{top['patched_sha256']}' '{top['patched_git_blob']}'")
rep('$last=$d.source_deltas[3]','$last=$d.source_deltas[5]')
rep('R09 actual identity source delta PASS 6/6 (4 exact replacements','R09 actual identity source delta PASS 8/8 (6 exact replacements')
rep('Applying exact four-file R76 identity-only diagnostic source delta.','Applying 5 exact HDL replacements and 1 project USERCODE delta (security and CRC unchanged).')
rep('four exact audited diagnostic source replacements','five exact audited HDL replacements and one pinned project USERCODE delta')
# Add a deterministic production assertion and receipt for security/CRC and USERCODE.
rep('$report.diagnostic_source_delta=@($d.source_deltas)',
'''$report.diagnostic_source_delta=@($d.source_deltas)
    $cfg=[IO.File]::ReadAllText((Join-Path $root 'esp32t/impl/evt1_x2_process_config.json'))
    if ($cfg -cnotmatch '(?m)^    "SECURITY_BIT": true,$' -or
        $cfg -cnotmatch '(?m)^    "CRC_CHECK": true,$' -or
        $cfg -cnotmatch '(?m)^    "USERCODE": "50585276",$') {throw 'Unexpected configuration options.'}
    $report.expected_usercode='50585276';$report.security_requested=$true;$report.crc_requested=$true''')
rep("compiler_version=$null; compiler_file_version=$null; compiler_sha256=$null; compatibility_delta=$null;",
    "compiler_version=$null; compiler_file_version=$null; compiler_sha256=$null; compatibility_delta=$null; expected_usercode=$null; security_requested=$false; crc_requested=$false;")
rep("Type DISCONNECTED BUILD IDENTITY to proceed') -cne 'DISCONNECTED BUILD IDENTITY'", "Type DISCONNECTED BUILD R76 to proceed') -cne 'DISCONNECTED BUILD R76'")
rep("mode='R76_USB_ISOLATED_IDENTITY_COMPILE_ONLY'", "mode='R76_STOCK_PAD_RESET_HARDENED_COMPILE_ONLY'")
(a.out/'Build-Gowin-R09.ps1').write_text(s)
for n in ('Build-Manifest-R04.json','LICENSE'):shutil.copyfile(a.r07/n,a.out/n)
(a.out/'Start-Build-R09.cmd').write_text((a.r07/'Start-Build-R07.cmd').read_text().replace('R07','R09'))
