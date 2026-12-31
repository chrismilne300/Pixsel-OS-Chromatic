#!/usr/bin/env python3
"""Build a source-only, disconnected compilation package; no bitstream/device."""
import argparse,hashlib,json,shutil,re
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('r67a',type=Path);p.add_argument('upstream',type=Path);p.add_argument('candidate',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
a.output.mkdir(parents=True,exist_ok=True)
sha=lambda b:hashlib.sha256(b).hexdigest()
blob=lambda b:hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
old=json.loads((a.r67a/'Diagnostic-Delta-R06.json').read_text())
paths=[x['path'] for x in old['source_deltas']]+['esp32t/src/rtl/BSP/system_monitor.sv']
d=dict(old,checkpoint='CHR-R71',identity='PIXSEL-R71-ID',source_deltas=[])
for path in paths:
    name=Path(path).name;b=(a.upstream/path).read_bytes(); c=(a.candidate/name).read_bytes()
    d['source_deltas'].append(dict(path=path,payload='patch/'+name,original_size=len(b),original_sha256=sha(b),original_git_blob=blob(b),patched_size=len(c),patched_sha256=sha(c),patched_git_blob=blob(c)))
    (a.output/'patch').mkdir(exist_ok=True);(a.output/'patch'/name).write_bytes(c)
manifest=json.dumps(d,indent=2)+'\n'
(a.output/'Diagnostic-Delta-R07.json').write_text(manifest)
s=(a.r67a/'Build-Gowin-R06A.ps1').read_text()
def rep(old,new):
    global s
    assert s.count(old)==1,(old,s.count(old))
    s=s.replace(old,new,1)
s=s.replace('CHR-R67A','CHR-R72').replace('R06A','R07').replace('Diagnostic-Delta-R06.json','Diagnostic-Delta-R07.json')
s=s.replace('R06/CHR-R67: build verified reference plus three','R07/CHR-R72: build verified reference plus four')
rep("f789c1477afe036ee27d8d610682480974272761074aaada113ae7fbfd11d1ee",sha(manifest.encode()))
rep("$d.checkpoint -cne 'CHR-R67' -or $d.identity -cne 'PIXSEL-R67-ID'", "$d.checkpoint -cne 'CHR-R71' -or $d.identity -cne 'PIXSEL-R71-ID'")
rep('@($d.source_deltas).Count -ne 3','@($d.source_deltas).Count -ne 4')
top=d['source_deltas'][0]
rep("28845 '74aeac0771a12bf530bf10a5257be4a3938051b570e311901a96579ddabc18f2' 'dff0b8ef61811c0e1445dce4093b582b44fefbea'",f"{top['patched_size']} '{top['patched_sha256']}' '{top['patched_git_blob']}'")
rep('$last=$d.source_deltas[2]','$last=$d.source_deltas[3]')
rep('R06 actual identity source delta PASS 5/5 (3 exact replacements','R07 actual identity source delta PASS 6/6 (4 exact replacements')
rep('Applying exact three-file identity-only diagnostic source delta.', 'Applying exact four-file R71 identity-only diagnostic source delta.')
rep("[string]$SdcFixtureFile,", """[string]$SdcFixtureFile,
    [string]$StockRecoveryPath = (Join-Path $env:USERPROFILE 'Downloads\\V18_14_14d4d7ba30da12477dd8f0af739b6e5ef7653805.fs'),""")
# Build prerequisites verify local official recovery bytes, not flash/readback.
rep("status='BLOCKED'; stage='compiler_inventory';","status='BLOCKED'; stage='stock_recovery_asset'; stock_recovery_asset=$null;")
rep("try {\n    $f = Get-Item -LiteralPath $CompilerPath", """try {
    $stockFile=Get-Item -LiteralPath $StockRecoveryPath -ErrorAction Stop
    if ($stockFile.PSIsContainer -or ($stockFile.Attributes -band [IO.FileAttributes]::ReparsePoint) -or $stockFile.Length -ne 7465794) {throw 'Official v18.14 recovery asset missing or wrong size.'}
    $stockSha=(Get-FileHash -LiteralPath $stockFile.FullName -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($stockSha -cne '3e37ee1f3b3aa8bce2075f6e8217053023114ce21c46492c65269577f0277fde') {throw 'Official v18.14 recovery asset SHA256 mismatch.'}
    $report.stock_recovery_asset=[ordered]@{name=$stockFile.Name;size_bytes=$stockFile.Length;sha256=$stockSha;release='v18.14';verification='LOCAL_FILE_MATCHES_RELEASE_METADATA_ONLY';installed_flash_equivalence=$false}
    Write-Host 'Official stock recovery file matches released size/SHA256; no device action.'
    $report.stage='compiler_inventory'
    $f = Get-Item -LiteralPath $CompilerPath""")
s=s.replace("mode='ISOLATED_IDENTITY_SDC_REPAIR_COMPILE_ONLY'","mode='R71_USB_ISOLATED_IDENTITY_COMPILE_ONLY'")
(a.output/'Build-Gowin-R07.ps1').write_text(s)
for name in ['Build-Manifest-R04.json','LICENSE']:shutil.copyfile(a.r67a/name,a.output/name)
(a.output/'Start-Build-R07.cmd').write_text((a.r67a/'Start-Build-R06A.cmd').read_text().replace('R06A','R07'))
