[CmdletBinding()]
param([switch]$SelfTest)
Set-StrictMode -Version 2
$ErrorActionPreference='Stop'
$root='C:\Gowin\Gowin_V1.9.12.04_x64'
function Get-ProgrammerFiles([string]$InstallRoot) {
    if (-not (Test-Path -LiteralPath $InstallRoot -PathType Container)) {return @()}
    @(Get-ChildItem -LiteralPath $InstallRoot -Filter 'programmer*.exe' -File -Recurse -ErrorAction Stop |
        Where-Object {$_.Name -in @('programmer_cli.exe','programmer.exe')} |
        Sort-Object FullName)
}
function Get-HelpTarget($Entries) {
    $cli=@($Entries | Where-Object {$_.Name -ieq 'programmer_cli.exe'})
    if ($cli.Count -eq 1) {return $cli[0]}
    return $null
}
function New-HelpInfo([string]$ExePath) {
    $p=New-Object Diagnostics.ProcessStartInfo
    $p.FileName=$ExePath
    $p.Arguments='--help'
    $p.WorkingDirectory=[IO.Path]::GetDirectoryName($ExePath)
    $p.UseShellExecute=$false
    $p.CreateNoWindow=$true
    $p.RedirectStandardOutput=$true
    $p.RedirectStandardError=$true
    return $p
}
function Read-Help([string]$ExePath,[string]$OutDir) {
    $process=New-Object Diagnostics.Process
    $r=[ordered]@{started=$false;terminated=$false;exit_code=$null;status='NOT_STARTED'}
    try {
        $process.StartInfo=New-HelpInfo $ExePath
        if (-not $process.Start()) {return $r}
        $r.started=$true
        $o=$process.StandardOutput.ReadToEndAsync()
        $e=$process.StandardError.ReadToEndAsync()
        if (-not $process.WaitForExit(15000)) {
            $r.status='HELP_TIMEOUT'
            try {$process.Kill();$r.terminated=$process.WaitForExit(3000)} catch {}
            return $r
        }
        $r.terminated=$true;$r.exit_code=$process.ExitCode
        if (-not $o.Wait(2000) -or -not $e.Wait(2000)) {$r.status='HELP_CAPTURE_FAILED';return $r}
        [IO.File]::WriteAllText((Join-Path $OutDir 'programmer-help.stdout.txt'),$o.Result)
        [IO.File]::WriteAllText((Join-Path $OutDir 'programmer-help.stderr.txt'),$e.Result)
        $r.status='HELP_CAPTURED'
        return $r
    } catch {
        $r.status='HELP_EXCEPTION'
        if ($r.started) {try {if (-not $process.HasExited) {$process.Kill()};$r.terminated=$process.WaitForExit(3000)} catch {}}
        return $r
    } finally {$process.Dispose()}
}
if ($SelfTest) {
    $base=Join-Path ([IO.Path]::GetTempPath()) ('Pixsel-R79-selftest-'+[Guid]::NewGuid().ToString('N'))
    [void][IO.Directory]::CreateDirectory($base)
    try {
        if (@(Get-ProgrammerFiles $base).Count -ne 0) {throw 'Empty inventory failed'}
        $one=Join-Path $base 'Programmer\bin'
        [void][IO.Directory]::CreateDirectory($one)
        [IO.File]::WriteAllText((Join-Path $one 'programmer_cli.exe'),'fixture - never executed')
        [IO.File]::WriteAllText((Join-Path $one 'programmer.exe'),'fixture - never executed')
        $a=@(Get-ProgrammerFiles $base)
        if ($a.Count -ne 2) {throw 'Expected two fixture items'}
        $t=Get-HelpTarget $a
        if ($null -eq $t -or $t.Name -ne 'programmer_cli.exe') {throw 'Wrong target'}
        $p=New-HelpInfo $t.FullName
        if ($p.Arguments -cne '--help' -or $p.FileName -cne $t.FullName -or $p.UseShellExecute) {throw 'Unsafe arguments'}
        $two=Join-Path $base 'Other'
        [void][IO.Directory]::CreateDirectory($two)
        [IO.File]::WriteAllText((Join-Path $two 'programmer_cli.exe'),'fixture - never executed')
        if ($null -ne (Get-HelpTarget @(Get-ProgrammerFiles $base))) {throw 'Ambiguous CLI accepted'}
        if ($null -ne (Get-HelpTarget @())) {throw 'Absent CLI accepted'}
        Write-Host 'R79 inventory self-test PASS 5/5; no executable, no device, no programmer operations.'
    } finally {Remove-Item -LiteralPath $base -Recurse -Force}
    return
}
Write-Host 'CHR-R79 - DISCONNECTED OFFLINE PROGRAMMER INVENTORY ONLY'
Write-Host 'No device scan, firmware load, flash operation, driver installation or compilation.'
Write-Host 'Physically unplug the Chromatic USB cable. Leave it disconnected.'
if ((Read-Host 'Type DISCONNECTED INVENTORY to proceed') -cne 'DISCONNECTED INVENTORY') {Write-Host 'Cancelled.';return}
# No JTAG/device operation. Windows PnP inventory is only a safeguard for
# accidental presence of a known Chromatic link or USB composite.
$found=@(Get-PnpDevice -PresentOnly | Where-Object {$_.InstanceId -match '^USB\\VID_(33AA&PID_0120|374E&PID_0101)(?:[&\\]|$)'})
if ($found.Count -ne 0) {throw 'Chromatic-related USB device present. Unplug and stop.'}
$stamp=[DateTime]::UtcNow.ToString('yyyyMMdd-HHmmss')+'-'+[Guid]::NewGuid().ToString('N').Substring(0,8)
$work=Join-Path $env:LOCALAPPDATA ('PixselStudios\ChromaticDiagnostics\R79-Inventory-'+$stamp)
[void][IO.Directory]::CreateDirectory($work)
$entries=@(Get-ProgrammerFiles $root)
$report=[ordered]@{checkpoint='CHR-R79';mode='DISCONNECTED_HELP_ONLY';created_utc=[DateTime]::UtcNow.ToString('o');pnp_known_chromatic_present=$false;install_root=$root;files=@();help=$null;device_calls=0;programming_requested=$false}
foreach ($f in $entries) {
    $report.files+= [ordered]@{name=$f.Name;relative_path=$f.FullName.Substring($root.Length+1);file_version=[string]$f.VersionInfo.FileVersion;product_version=[string]$f.VersionInfo.ProductVersion;size_bytes=$f.Length;sha256=(Get-FileHash -LiteralPath $f.FullName -Algorithm SHA256).Hash.ToLowerInvariant()}
}
$t=Get-HelpTarget $entries
if ($null -ne $t) {$report.help=Read-Help $t.FullName $work}
else {$report.help=[ordered]@{status='NO_UNIQUE_OFFICIAL_CLI_IN_KNOWN_INSTALL';started=$false}}
$report|ConvertTo-Json -Depth 8|Set-Content -LiteralPath (Join-Path $work 'CHR-R79-programmer-inventory.json') -Encoding UTF8
$zip=Join-Path ([Environment]::GetFolderPath('Desktop')) ('CHR-R79-Programmer-Inventory-'+$stamp+'.zip')
Compress-Archive -LiteralPath @(Get-ChildItem -LiteralPath $work -File | ForEach-Object {$_.FullName}) -DestinationPath $zip
Write-Host ('Created: '+$zip)
Write-Host 'Upload this one ZIP. Keep Chromatic disconnected. Do not run Programmer operations.'
