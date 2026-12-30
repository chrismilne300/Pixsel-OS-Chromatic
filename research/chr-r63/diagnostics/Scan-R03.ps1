[CmdletBinding()]
param([switch]$SelfTest)
Set-StrictMode -Version 2
$ErrorActionPreference='Stop'
. (Join-Path $PSScriptRoot 'Offline-Sectors-R03.ps1')
if ($SelfTest) {
    Invoke-SectorTests
    & (Join-Path $PSScriptRoot 'Scan-R02.ps1') -SelfTest
    & (Join-Path $PSScriptRoot 'PixselChromaticDiagnostics.ps1') -SelfTest
    & (Join-Path $PSScriptRoot 'Gowin-Preflight.ps1') -SelfTest
    return
}
Invoke-SectorTests
Write-Host 'PIXSEL CHROMATIC DIAGNOSTICS R03'
Write-Host 'U - retained R02 hardware inventory / FPGA ID menu (same safeguards)'
Write-Host 'G - offline Gowin compilation preflight'
Write-Host 'O - validate existing offline sector files; no disk or USB commands'
Write-Host 'Q - quit'
Write-Host 'USB03-08 remain locked; no FPGA firmware load, cartridge commands, SD I/O, extraction or transfer enabled.'
$choice=Read-Host 'Choose U, G, O or Q'
if ($choice -ieq 'U') {
    & (Join-Path $PSScriptRoot 'Scan-R02.ps1')
    return
}
if ($choice -ieq 'G') {
    & (Join-Path $PSScriptRoot 'Gowin-Preflight.ps1')
    return
}
if ($choice -ine 'O') {return}
Write-Host 'Select existing local 512-byte binary capture files only. Do not enter a drive/device path.'
try {
    $mbrpath=Read-Host 'Reference LBA 0 binary file (Enter to cancel)'
    if ([string]::IsNullOrWhiteSpace($mbrpath)) {return}
    $vbrpath=Read-Host 'Reference partition boot sector binary file'
    $m=Read-LocalSector $mbrpath
    $v=Read-LocalSector $vbrpath
    $g=Get-Fat32Geometry $m $v
    $n=Read-Host "Reference first root directory sector (LBA $($g.root_lba)) binary file"
    $root=Read-LocalSector $n
    $lbaText=Read-Host "Candidate LBA (0, $($g.partition_lba), $($g.root_lba)); Enter for reference-only report"
    $r=[ordered]@{status='REFERENCE_ONLY';bytes_compared=0}
    if (-not [string]::IsNullOrWhiteSpace($lbaText)) {
        [uint32]$wanted=0
        if (-not [uint32]::TryParse($lbaText,[ref]$wanted)) {throw 'Invalid unsigned LBA'}
        $candidate=Read-LocalSector (Read-Host 'Candidate 512-byte binary file')
        $r=Compare-Sector $g $m $v $root $wanted $candidate
    }
    $reference=@(
        [ordered]@{lba=0;sha256=Get-SectorHash $m}
        [ordered]@{lba=$g.partition_lba;sha256=Get-SectorHash $v}
        [ordered]@{lba=$g.root_lba;sha256=Get-SectorHash $root}
    )
    $report=[ordered]@{schema='pixsel.chromatic.offline-sector/1';tool='CHR-USB-R03';created_utc=[DateTime]::UtcNow.ToString('o');geometry=$g;reference=$reference;comparison=$r;provenance='OWNER_SUPPLIED_OFFLINE_FILES_UNVERIFIED';sd_sectors_read=0;firmware_loaded=$false;cart_commands=$false;blocked_stages=@('CHR-USB03','CHR-USB04','CHR-USB05','CHR-USB06','CHR-USB07','CHR-USB08')}
    $dir=Join-Path ([Environment]::GetFolderPath('LocalApplicationData')) 'PixselStudios\ChromaticDiagnostics'
    [void][IO.Directory]::CreateDirectory($dir)
    $path=Join-Path $dir ('CHR-USB-R03-O-'+[DateTime]::UtcNow.ToString('yyyyMMdd-HHmmss')+'-'+[Guid]::NewGuid().ToString('N').Substring(0,8)+'.json')
    $json=$report|ConvertTo-Json -Depth 8
    [IO.File]::WriteAllText($path,$json,(New-Object System.Text.UTF8Encoding($false)))
    Write-Host "Report: $path"
    Write-Host $json
    Write-Host 'This result compares files only. It does NOT prove a cartridge or physical SD read.'
} catch {
    Write-Host ('Offline test rejected: '+$_.Exception.Message)
}
