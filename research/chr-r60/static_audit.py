from pathlib import Path
import hashlib,re,json
p=Path(__file__).parent
s=(p/'Scan-R02.ps1').read_text()
old=(p/'PixselChromaticDiagnostics.ps1').read_bytes()
assert hashlib.sha256(old).hexdigest()=='ebb563bad903181ec52e8d2561779edf71002d0471ab2c34ecc97b45029fb931'
assert s.count("Arguments='--detect --cable gwu2x'")==1
assert s.count('.Start()')==1
assert s.count('Invoke-IDScan')==2
assert 'ReadToEndAsync()' in s and 'WaitForExit(20000)' in s
assert 'Get-DeviceGate' in s and 'EMPTY SLOT SCAN' in s and 'WinUSB' in s
assert 'Get-HashSafe $exe' in s and 'Get-HashSafe $archive' in s
assert not re.search(r'--write|--reset|--flash|Invoke-Expression|Invoke-WebRequest|SerialPort|Set-PnpDevice',s,re.I)
assert "if ($SelfTest) {Invoke-Tests; return}" in s
assert all(f'CHR-USB0{i}' in s for i in range(3,9))
assert 'sd_sectors_read=0' in s and 'firmware_loaded=$false' in s
assert 'OWNER_CONFIRMED_NORMAL' in s
print(json.dumps({'static_checks':'PASS','original_r01_exact':True,'windows_runtime':'NOT_RUN_LOCAL','physical_device':'NOT_RUN_R02','sd_sectors':0}))
