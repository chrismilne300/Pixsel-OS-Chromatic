[CmdletBinding()]
param([switch]$SelfTest)
Set-StrictMode -Version 2
$ErrorActionPreference='Stop'
# File inventory only. Never launches a tool, reads licence contents or opens USB.
function Get-CompilerDisposition([bool]$Found,[bool]$Baseline,[bool]$LocalLicense) {
    if (-not $Found) {return 'COMPILER_NOT_FOUND'}
    if (-not $LocalLicense) {return 'LICENSE_NOT_FOUND_AT_DEFAULT_PATH'}
    if (-not $Baseline) {return 'VERSION_REQUALIFICATION_REQUIRED'}
    return 'OFFLINE_BUILD_NOT_RUN'
}
function Test-BaselineVersion([string]$Version) {
    return ($Version -match '(?<![0-9.])1\.9\.12\.03(?![0-9.])')
}
function Invoke-PreflightSelfTest {
    $cases=@(
        ((Get-CompilerDisposition $false $false $false) -ceq 'COMPILER_NOT_FOUND')
        ((Get-CompilerDisposition $false $true $true) -ceq 'COMPILER_NOT_FOUND')
        ((Get-CompilerDisposition $true $true $false) -ceq 'LICENSE_NOT_FOUND_AT_DEFAULT_PATH')
        ((Get-CompilerDisposition $true $false $true) -ceq 'VERSION_REQUALIFICATION_REQUIRED')
        ((Get-CompilerDisposition $true $true $true) -ceq 'OFFLINE_BUILD_NOT_RUN')
        (Test-BaselineVersion 'Gowin V1.9.12.03')
        (-not (Test-BaselineVersion '1.9.12.04'))
        (-not (Test-BaselineVersion '1.9.12.030'))
        (-not (Test-BaselineVersion '11.9.12.03'))
        (-not (Test-BaselineVersion ''))
    )
    for($i=0;$i -lt $cases.Count;$i++) {if (-not $cases[$i]) {throw "GOWIN PREFLIGHT FAILED: $i"}}
    Write-Host ('GOWIN PREFLIGHT SELFTEST PASS '+$cases.Count+'/10 (synthetic; no device calls)')
}
Invoke-PreflightSelfTest
if ($SelfTest) {return}
$found=@()
$roots=@('C:\Gowin')
foreach($base in @($env:ProgramFiles,${env:ProgramFiles(x86)})) {
    if ($base) {$roots+= (Join-Path $base 'Gowin')}
}
foreach ($root in ($roots | Select-Object -Unique)) {
    if (-not (Test-Path -LiteralPath $root -PathType Container)) {continue}
    $dirs=@($root)
    $dirs+= @(Get-ChildItem -LiteralPath $root -Directory -ErrorAction SilentlyContinue | Where-Object {($_.Attributes -band [IO.FileAttributes]::ReparsePoint) -eq 0} | ForEach-Object {$_.FullName})
    foreach ($dir in $dirs) {
        foreach ($rel in @('gw_sh.exe','bin\gw_sh.exe','IDE\bin\gw_sh.exe')) {
            $p=Join-Path $dir $rel
            if (Test-Path -LiteralPath $p -PathType Leaf) {
                try {
                    $f=Get-Item -LiteralPath $p
                    $v=[string]$f.VersionInfo.ProductVersion
                    $found += [pscustomobject]@{
                        version=$v; file_version=[string]$f.VersionInfo.FileVersion
                        baseline_version_match=(Test-BaselineVersion $v)
                        sha256=(Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.ToLowerInvariant()
                    }
                } catch {Write-Warning 'Compiler metadata not readable; not qualified.'}
            }
        }
    }
}
$lic=Test-Path -LiteralPath 'C:\Gowin\gowin.lic' -PathType Leaf
$baseline=@($found|Where-Object {$_.baseline_version_match}).Count -gt 0
$report=[ordered]@{
    schema='pixsel.chromatic.gowin-preflight/1'
    tool='CHR-USB-R03'
    created_utc=[DateTime]::UtcNow.ToString('o')
    compiler_candidates=@($found)
    expected_baseline_version='1.9.12.03'
    owner_installed_version='1.9.12.04'
    default_license_file_present=$lic
    license_verified=$false
    status=(Get-CompilerDisposition ($found.Count -gt 0) $baseline $lic)
    target_part='GW5A-EV25UG256CC1/I0'
    compilation_attempted=$false
    device_calls=0
    sd_sectors_read=0
    firmware_loaded=$false
    blocked_stages=@('CHR-USB03','CHR-USB04','CHR-USB05','CHR-USB06','CHR-USB07','CHR-USB08')
}
Write-Host 'Local file inventory only. No licence validation, compiler execution, USB or FPGA access.'
Write-Host 'If not found, compiler may be installed elsewhere. Do not reinstall solely for this test.'
$json=$report|ConvertTo-Json -Depth 6
$dir=Join-Path ([Environment]::GetFolderPath('LocalApplicationData')) 'PixselStudios\ChromaticDiagnostics'
[void][IO.Directory]::CreateDirectory($dir)
$path=Join-Path $dir ('CHR-USB-R03-GOWIN-'+[DateTime]::UtcNow.ToString('yyyyMMdd-HHmmss')+'-'+[Guid]::NewGuid().ToString('N').Substring(0,8)+'.json')
[IO.File]::WriteAllText($path,$json,(New-Object System.Text.UTF8Encoding($false)))
Write-Host "Report: $path"
Write-Host $json
