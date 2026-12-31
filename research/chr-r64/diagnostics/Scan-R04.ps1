[CmdletBinding()]
param([switch]$SelfTest)
Set-StrictMode -Version 2
$ErrorActionPreference='Stop'
if ($SelfTest) {
    & (Join-Path $PSScriptRoot 'Scan-R03.ps1') -SelfTest
    & (Join-Path $PSScriptRoot 'Build-Gowin-R04.ps1') -SelfTest
    return
}
Write-Host 'PIXSEL CHROMATIC DIAGNOSTICS R04 (CHR-R64)'
Write-Host 'D - retained R03 diagnostics (U/G/O)'
Write-Host 'B - build pinned stock reference ONLY; disconnect Chromatic first'
Write-Host 'Q - quit'
$choice=Read-Host 'Choose D, B or Q'
if ($choice -ieq 'D') {& (Join-Path $PSScriptRoot 'Scan-R03.ps1')}
elseif ($choice -ieq 'B') {& (Join-Path $PSScriptRoot 'Build-Gowin-R04.ps1')}
