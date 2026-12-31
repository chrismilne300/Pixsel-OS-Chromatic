[CmdletBinding()]
param([switch]$SelfTest)
Set-StrictMode -Version 2
$ErrorActionPreference='Stop'
$exe='C:\msys64\ucrt64\bin\openFPGALoader.exe'
$archive='C:\msys64\var\cache\pacman\pkg\mingw-w64-ucrt-x86_64-openFPGALoader-1.2.0-1-any.pkg.tar.zst'
$exeHash='8303ef37244ae860e07990c5daacc84311bf394715d03481b5367af258642e28'
$archiveHash='25db574b01eb6efba40175538f3970200cf6f803df57f503d7cf44e3a3d55e5b'
function Get-HashSafe($Path) {
    try {(Get-FileHash -LiteralPath $Path -Algorithm SHA256 -ErrorAction Stop).Hash.ToLowerInvariant()} catch {''}
}
function Test-Gate($Links,$Composite,$ExeOK,$ArchiveOK,$Consent) {
    $Links=@($Links); $Composite=@($Composite)
    return ($ExeOK -and $ArchiveOK -and $Consent -ceq 'EMPTY SLOT SCAN' -and $Links.Count -eq 1 -and $Composite.Count -eq 1 -and $Links[0].Status -eq 'OK' -and $Links[0].Service -eq 'WinUSB' -and $Composite[0].Status -eq 'OK')
}
function Test-ID([string]$Output,[int]$Code) {
    if ($Code -ne 0 -or $Output -match '(?i)error|failed|unable|unknown|not found') {return $false}
    $patterns=@('(?im)^\s*index\s+0:\s*$','(?im)^\s*idcode\s+0x0*1281b\s*$','(?im)^\s*manufacturer\s+Gowin\s*$','(?im)^\s*family\s+GW5A\s*$','(?im)^\s*model\s+GW5A-25\s*$','(?im)^\s*irlength\s+8\s*$')
    foreach ($pattern in $patterns) {if ([regex]::Matches($Output,$pattern).Count -ne 1) {return $false}}
    foreach ($field in @('index','idcode','manufacturer','family','model','irlength')) {
        if ([regex]::Matches($Output,('(?im)^\s*'+$field+'\b')).Count -ne 1) {return $false}
    }
    return $true
}
function Get-DeviceGate {
    $links=@(); $main=@()
    $devices=@(Get-PnpDevice -PresentOnly -ErrorAction Stop)
    foreach ($d in $devices) {
        if ($d.InstanceId -match '^USB\\VID_33AA&PID_0120(?:[&\\]|$)') {
            $service=''
            try {$service=[string](Get-PnpDeviceProperty -InstanceId $d.InstanceId -KeyName 'DEVPKEY_Device_Service' -ErrorAction Stop).Data} catch {}
            $links+= [pscustomobject]@{Status=[string]$d.Status;Service=$service -replace '^(?!WinUSB$).*','other'}
        }
        if ($d.InstanceId -match '^USB\\VID_374E&PID_0101\\') {$main+= [pscustomobject]@{Status=[string]$d.Status}}
    }
    [pscustomobject]@{Links=$links;Composite=$main}
}
function Invoke-IDScan {
    $r=[ordered]@{status='PROCESS_ERROR';attempted=$true;exit_code=$null;identity=$null;stdout_length=0;stderr_length=0;termination_confirmed=$null}
    $p=New-Object System.Diagnostics.Process
    try {
        $p.StartInfo.FileName=$exe
        $p.StartInfo.Arguments='--detect --cable gwu2x'
        $p.StartInfo.WorkingDirectory=[IO.Path]::GetDirectoryName($exe)
        $p.StartInfo.UseShellExecute=$false
        $p.StartInfo.CreateNoWindow=$true
        $p.StartInfo.RedirectStandardOutput=$true
        $p.StartInfo.RedirectStandardError=$true
        $p.StartInfo.EnvironmentVariables['PATH']=([IO.Path]::GetDirectoryName($exe)+';'+$env:WINDIR+'\System32;'+$env:WINDIR)
        if (-not $p.Start()) {return $r}
        $o=$p.StandardOutput.ReadToEndAsync(); $e=$p.StandardError.ReadToEndAsync()
        if (-not $p.WaitForExit(20000)) {
            $r.status='TIMEOUT'
            try {$p.Kill(); $r.termination_confirmed=$p.WaitForExit(2000)} catch {$r.termination_confirmed=$false}
            return $r
        }
        $r.termination_confirmed=$true
        if (-not $o.Wait(2000) -or -not $e.Wait(2000)) {return $r}
        $r.exit_code=$p.ExitCode
        $r.stdout_length=$o.Result.Length; $r.stderr_length=$e.Result.Length
        Write-Host $o.Result; Write-Host $e.Result
        $r.status='ID_NOT_CONFIRMED'
        if (Test-ID ($o.Result+"`n"+$e.Result) $r.exit_code) {
            $r.status='FPGA_ID_MATCH'
            $r.identity=[ordered]@{idcode='0x0001281b';manufacturer='Gowin';family='GW5A';model='GW5A-25';irlength=8}
        }
        return $r
    } catch {return $r} finally {$p.Dispose()}
}
function Invoke-Tests {
    $good="index 0:`n idcode 0x1281b`n manufacturer Gowin`n family GW5A`n model GW5A-25`n irlength 8"
    $link=[pscustomobject]@{Status='OK';Service='WinUSB'}
    $main=[pscustomobject]@{Status='OK'}
    $checks=@(
        (Test-ID $good 0)
        (-not (Test-ID $good 1))
        (-not (Test-ID '' 0))
        (-not (Test-ID ($good -replace '1281b','1281c') 0))
        (-not (Test-ID ($good+"`n"+$good) 0))
        (-not (Test-ID ($good+"`nindex 1:") 0))
        (-not (Test-ID ($good+"`nJTAG init failed") 0))
        (-not (Test-ID ($good -replace 'GW5A-25','GW5A-60') 0))
        (Test-Gate @($link) @($main) $true $true 'EMPTY SLOT SCAN')
        (-not (Test-Gate @($link) @($main) $false $true 'EMPTY SLOT SCAN'))
        (-not (Test-Gate @($link) @($main) $true $false 'EMPTY SLOT SCAN'))
        (-not (Test-Gate @($link) @($main) $true $true ''))
        (-not (Test-Gate @($link,$link) @($main) $true $true 'EMPTY SLOT SCAN'))
        (-not (Test-Gate @($link) @() $true $true 'EMPTY SLOT SCAN'))
        (-not (Test-Gate @([pscustomobject]@{Status='OK';Service='other'}) @($main) $true $true 'EMPTY SLOT SCAN'))
        (-not (Test-Gate @([pscustomobject]@{Status='Error';Service='WinUSB'}) @($main) $true $true 'EMPTY SLOT SCAN'))
    )
    for ($n=0;$n -lt $checks.Count;$n++) {if (-not $checks[$n]) {throw "SELFTEST FAILED: $n"}}
    Write-Host "R02 SELFTEST PASS $($checks.Count)/16 (synthetic, no device calls)"
}
if ($SelfTest) {Invoke-Tests; return}
Invoke-Tests
Write-Host 'PIXSEL CHROMATIC DIAGNOSTICS R02 - detection only'
Write-Host 'A - original passive USB inventory and reconnect tests'
Write-Host 'F - active FPGA ID (empty cartridge slot, one scan)'
Write-Host 'Q - quit'
Write-Host 'USB03-08 remain locked: FPGA load, Kaico ID, SD sector, ROM list, extract, transfer.'
$choice=Read-Host 'Choose A, F or Q'
if ($choice -ieq 'A' -or $choice -eq '') {
    & (Join-Path $PSScriptRoot 'PixselChromaticDiagnostics.ps1')
    return
}
if ($choice -ine 'F') {return}
Write-Host 'Power off before removing cartridge. Connect and power on with empty slot.'
Write-Host 'Close other FPGA tools. Active JTAG TAP scan only; no firmware programming.'
$consent=Read-Host 'Type EMPTY SLOT SCAN to approve one scan (or Enter to cancel)'
if ($consent -cne 'EMPTY SLOT SCAN') {Write-Host 'Cancelled'; return}
$report=[ordered]@{
    schema='pixsel.chromatic.diagnostics/2';tool='CHR-USB-R02';created_utc=[DateTime]::UtcNow.ToString('o')
    exe_sha256=Get-HashSafe $exe;archive_sha256=Get-HashSafe $archive
    inventory=$null;stock_boot='NOT_RUN';scan=$null;sd_sectors_read=0;firmware_loaded=$false;cart_commands=$false
    blocked_stages=@('CHR-USB03','CHR-USB04','CHR-USB05','CHR-USB06','CHR-USB07','CHR-USB08')
}
try {
    $gate=Get-DeviceGate; $report.inventory=$gate
    if (Test-Gate $gate.Links $gate.Composite ($report.exe_sha256 -ceq $exeHash) ($report.archive_sha256 -ceq $archiveHash) $consent) {
        # Recheck hashes and live device gate just before subprocess.
        $gate=Get-DeviceGate
        if (Test-Gate $gate.Links $gate.Composite ((Get-HashSafe $exe) -ceq $exeHash) ((Get-HashSafe $archive) -ceq $archiveHash) $consent) {$report.scan=Invoke-IDScan}
    }
} catch {Write-Host 'Gate query failed; no scan authorized.'}
if ($null -eq $report.scan) {$report.scan=[ordered]@{status='GATE_BLOCKED';attempted=$false}}
if ($report.scan.attempted) {
    Write-Host "Result: $($report.scan.status). Do not retry on error."
    Write-Host 'Power off, disconnect USB, switch on normally with slot empty.'
    $boot=Read-Host 'Stock boot normal? Type YES or NO, or Enter if not checked'
    if ($boot -ceq 'YES') {$report.stock_boot='OWNER_CONFIRMED_NORMAL'}
    elseif ($boot -ceq 'NO') {$report.stock_boot='OWNER_REPORTED_FAILURE'}
    else {$report.stock_boot='NOT_CONFIRMED'}
}
$dir=Join-Path ([Environment]::GetFolderPath('LocalApplicationData')) 'PixselStudios\ChromaticDiagnostics'
[void][IO.Directory]::CreateDirectory($dir)
$path=Join-Path $dir ('CHR-USB-R02-'+[DateTime]::UtcNow.ToString('yyyyMMdd-HHmmss')+'-'+[Guid]::NewGuid().ToString('N').Substring(0,8)+'.json')
$json=$report|ConvertTo-Json -Depth 8
[IO.File]::WriteAllText($path,$json,(New-Object System.Text.UTF8Encoding($false)))
Write-Host "Report: $path"
Write-Host $json
