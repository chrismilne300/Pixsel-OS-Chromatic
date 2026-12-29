"""Linux-side package/source checks only. Not PowerShell or USB execution."""
from pathlib import Path
import hashlib,json,re,zipfile,sys
root=Path(__file__).parent
script=(root/"PixselChromaticDiagnostics.ps1").read_text()
launcher=(root/"Start-Diagnostics.cmd").read_text()
tests=[]
def check(name,condition):
    assert condition,name
    tests.append(name)
check("eight named stages",len(re.findall(r"^    'CHR-USB0[1-8]'=",script,re.M))==8)
check("six gated stage results",len(re.findall(r"New-StageResult 'CHR-USB0[3-8]' 'BLOCKED'",script))==6)
check("stage 2 preflight only","New-StageResult 'CHR-USB02' 'PREFLIGHT_ONLY'" in script)
check("present-only PnP","Get-PnpDevice -PresentOnly -ErrorAction Stop" in script)
check("read-only properties","DEVPKEY_Device_HardwareIds" in script)
check("no device APIs",not re.search(r"(?i)SerialPort|CreateFile\(|libusb|DeviceIoControl|WinUsb|Write-Volume|Format-Volume|Set-PnpDevice|Disable-PnpDevice|Enable-PnpDevice|pnputil|--write-flash|--reset",script))
check("only explorer subprocess",len(re.findall(r"\bStart-Process\b",script))==1 and "'explorer.exe'" in script)
check("no downloaded code or invoke expression",not re.search(r"(?i)Invoke-WebRequest|Invoke-RestMethod|Invoke-Expression|DownloadString|Import-Module",script))
check("report on local appdata","GetFolderPath('LocalApplicationData')" in script)
check("report unique file","[Guid]::NewGuid()" in script)
check("no raw instance id in report schema","instance_id=" not in script.lower())
check("no hardware claims","sectors_read=0; sd_write=$false; save_write=$false" in script)
check("Windows synthetic selftest startup","Invoke-SelfTest\nWrite-Host" in script)
check("selftest cases count",script.count("$count++")==18)
check("launcher no profiles","-NoProfile" in launcher)
check("launcher no elevation",not re.search(r"(?i)runas|\badmin\b",launcher))
check("launcher target local script",'%~dp0PixselChromaticDiagnostics.ps1' in launcher)
for name in ["PixselChromaticDiagnostics.ps1","Start-Diagnostics.cmd","README.txt"]:
    data=(root/name).read_bytes()
    check("ASCII "+name,all(x<128 for x in data))
if len(sys.argv)>1:
    with zipfile.ZipFile(sys.argv[1]) as z:
        expected=["PixselChromaticDiagnostics.ps1","Start-Diagnostics.cmd","README.txt"]
        check("ZIP file list",sorted(z.namelist())==sorted(expected))
        check("ZIP CRC",z.testzip() is None)
        for name in expected:
            check("ZIP bytes "+name,z.read(name)==(root/name).read_bytes())
print(json.dumps({"type":"static/package checks only","passed":len(tests),"checks":tests,"windows_execution":False,"hardware_test":False,"ps_selftests_written":18},indent=2))
