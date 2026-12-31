# Pixsel Studios | PIXSEL OS - Chromatic Edition | CHR-USB Diagnostic R01
# Requires Windows PowerShell 5.1. No external modules installed or programs run.
# Device inventory only: never open serial, JTAG, USB device, disk, or cartridge handles.
[CmdletBinding()]
param([switch]$SelfTest, [switch]$InventoryOnly)
Set-StrictMode -Version 2.0
$ErrorActionPreference = 'Stop'
$ToolVersion = 'CHR-USB-R01'
$ReferenceFirmware = [ordered]@{ mcu='0.13.8'; fpga='18.14'; fw='4.6'; fpga_release_sha256='3e37ee1f3b3aa8bce2075f6e8217053023114ce21c46492c65269577f0277fde' }
$StageNames = [ordered]@{
    'CHR-USB01'='USB interface identification'
    'CHR-USB02'='FPGA communication'
    'CHR-USB03'='Volatile FPGA loading and stock recovery'
    'CHR-USB04'='Kaico cartridge identification'
    'CHR-USB05'='Read a physical SD sector'
    'CHR-USB06'='List physical SD ROMs'
    'CHR-USB07'='Read a ROM to the PC'
    'CHR-USB08'='Transfer a homebrew ROM to the cartridge'
}

function Get-CandidateIdentity {
    param([string]$Text)
    if ($Text -match '^USB\\VID_374E&PID_0101(?:[&\\]|$)') {
        $kind='Chromatic USB composite'
        if ($Text -match '&MI_([0-9A-F]{2})(?:[&\\]|$)') {
            switch ($Matches[1].ToUpperInvariant()) {
                '00' {$kind='Chromatic video interface (MI_00)'}
                '02' {$kind='Chromatic serial interface (MI_02)'}
                default {$kind='Chromatic other USB interface'}
            }
        }
        return $kind
    }
    if ($Text -match '^USB\\VID_33AA&PID_0120(?:[&\\]|$)') { return 'GWU2X FPGA link candidate' }
    return $null
}

function Format-Candidate {
    param($Device, [string[]]$HardwareIds)
    $iid = [string]$Device.InstanceId
    $kind = Get-CandidateIdentity $iid
    if ($null -eq $kind) { return $null }
    # Remove serial/instance suffixes and arbitrary friendly names.
    $prefix = ($iid -split '\\')[1].ToUpperInvariant()
    if ($prefix -match '^VID_(374E&PID_0101|33AA&PID_0120)(?:&(?:REV_[0-9A-F]{4}|MI_[0-9A-F]{2}))*') { $prefix=$Matches[0] }
    $safeIds = @($HardwareIds | Where-Object {
        $_ -match '^USB\\VID_(374E&PID_0101|33AA&PID_0120)(?:&(?:REV_[0-9A-F]{4}|MI_[0-9A-F]{2}))*$'
    } | ForEach-Object { $_.ToUpperInvariant() } | Sort-Object -Unique)
    $com = $null
    if ($kind -eq 'Chromatic serial interface (MI_02)' -and [string]$Device.FriendlyName -match '\(COM([0-9]+)\)') {
        $com = 'COM' + $Matches[1]
    }
    $deviceClass = [string]$Device.Class
    $deviceStatus = [string]$Device.Status
    if ($deviceClass -notmatch '^[a-zA-Z0-9_ -]{0,40}$') {$deviceClass='unknown'}
    if ($deviceStatus -notmatch '^[a-zA-Z0-9_ -]{0,30}$') {$deviceStatus='unknown'}
    [pscustomobject]@{ kind=$kind; usb_id=$prefix; class=$deviceClass; status=$deviceStatus; com_port=$com; hardware_ids=$safeIds }
}

function Get-UsbInventory {
    try {
        $devs = @(Get-PnpDevice -PresentOnly -ErrorAction Stop)
        $rows = @(
            foreach ($d in $devs) {
                if ($null -eq (Get-CandidateIdentity ([string]$d.InstanceId))) { continue }
                $hardwareIds = @()
                try {
                    $prop = Get-PnpDeviceProperty -InstanceId $d.InstanceId -KeyName 'DEVPKEY_Device_HardwareIds' -ErrorAction Stop
                    $hardwareIds = @($prop.Data)
                } catch { }
                Format-Candidate $d $hardwareIds
            }
        )
        [pscustomobject]@{ captured_utc=[DateTime]::UtcNow.ToString('o'); query='Get-PnpDevice -PresentOnly'; ok=$true; candidates=$rows; error_code=$null }
    } catch {
        # No raw exception text (can contain private PC paths).
        [pscustomobject]@{ captured_utc=[DateTime]::UtcNow.ToString('o'); query='Get-PnpDevice -PresentOnly'; ok=$false; candidates=@(); error_code='PNP_QUERY_FAILED' }
    }
}

function Get-InventorySummary {
    param($Inventory)
    if (-not $Inventory.ok) { return 'QUERY_FAILED' }
    $rows = @($Inventory.candidates)
    if ($rows.Count -eq 0) { return 'NOT_DETECTED' }
    $main = @($rows | Where-Object {$_.kind -like 'Chromatic*'})
    if ($main.Count -eq 0) { return 'FPGA_LINK_CANDIDATE_ONLY' }
    if (@($rows | Where-Object {$_.status -ne 'OK'}).Count -gt 0) { return 'DETECTED_WITH_STATUS_WARNING' }
    return 'CHROMATIC_ENUMERATED'
}

function Get-Comparison {
    param($Before,$After)
    if (-not $Before.ok -or -not $After.ok) { return 'QUERY_FAILED' }
    if (@($Before.candidates).Count -ne 0) { return 'BASELINE_NOT_EMPTY' }
    if ((Get-InventorySummary $After) -eq 'CHROMATIC_ENUMERATED') { return 'RECONNECT_CORRELATED' }
    return 'RECONNECT_NOT_CONFIRMED'
}

function Get-ToolPreflight {
    # Only resolve executable path on PC; never execute it or report the full path.
    $cmd = Get-Command -Name 'openFPGALoader.exe' -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
    $found = $null -ne $cmd
    $version = $null
    if ($found) {
        try {
            $version = [System.Diagnostics.FileVersionInfo]::GetVersionInfo($cmd.Source).FileVersion
            if ($version -notmatch '^[0-9A-Za-z. +_-]{1,64}$') {$version=$null}
        } catch {}
    }
    [pscustomobject]@{ fpga_loader_found_on_path=$found; file_version_metadata=$version; loader_executed=$false; fpga_communication_tested=$false }
}

function New-StageResult {
    param([string]$Id,[string]$Status,[string]$Detail)
    [pscustomobject]@{ id=$Id; name=$StageNames[$Id]; status=$Status; detail=$Detail }
}

function Get-StageResults {
    param($Inventory,$Preflight)
    $s = Get-InventorySummary $Inventory
    @(
        (New-StageResult 'CHR-USB01' $s 'Windows PnP enumeration only; does not prove working USB payload transport.')
        (New-StageResult 'CHR-USB02' 'PREFLIGHT_ONLY' 'Loader presence checked; direct FPGA communication not run.')
        (New-StageResult 'CHR-USB03' 'BLOCKED' 'Need qualified guarded FPGA image, exact recovery and separate physical approval; no load/reset.')
        (New-StageResult 'CHR-USB04' 'BLOCKED' 'Need qualified CHR-USB03 and fixed-map read path; no mapper or cart access.')
        (New-StageResult 'CHR-USB05' 'BLOCKED' 'Need proven Kaico SD-mode selection and integrity; no physical sector read.')
        (New-StageResult 'CHR-USB06' 'BLOCKED' 'Requires successful physical sector read; no cached list substituted.')
        (New-StageResult 'CHR-USB07' 'BLOCKED' 'Requires live directory and read qualification; no ROM extracted.')
        (New-StageResult 'CHR-USB08' 'BLOCKED' 'Requires separately authorised, qualified write and restoration path; no transfer.')
    )
}

function New-Report {
    param($Inventory,$Preflight,$Before,$Comparison)
    [ordered]@{
        schema='pixsel.chromatic.diagnostics/1'; tool=$ToolVersion
        synthetic_selftest='PASS (18 checks, synthetic input)'
        created_utc=[DateTime]::UtcNow.ToString('o')
        windows_version=[Environment]::OSVersion.Version.ToString()
        powershell_version=$PSVersionTable.PSVersion.ToString()
        firmware_reference_user_previously_reported=$ReferenceFirmware
        firmware_versions_read_live=$false
        inventory=$Inventory; disconnected_inventory=$Before; reconnect_result=$Comparison
        tool_preflight=$Preflight
        stages=@(Get-StageResults $Inventory $Preflight)
        physical_io=[ordered]@{ serial_opened=$false; jtag_opened=$false; fpga_loaded=$false; cartridge_commands=$false; sectors_read=0; sd_write=$false; save_write=$false }
    }
}

function Invoke-SelfTest {
    $count=0
    function Assert-True($Condition,[string]$Name) {
        if (-not $Condition) { throw ('SELFTEST FAILED: '+$Name) }
    }
    $d=[pscustomobject]@{ InstanceId='USB\VID_374E&PID_0101&MI_02\PRIVATE-SERIAL'; FriendlyName='USB Serial Device (COM5)'; Class='Ports'; Status='OK' }
    $row=Format-Candidate $d @('USB\VID_374E&PID_0101&REV_0200&MI_02','USB\VID_374E&PID_0101&MI_02','PRIVATE-SERIAL')
    Assert-True ($row.com_port -eq 'COM5') 'COM identification'; $count++
    Assert-True ($row.usb_id -eq 'VID_374E&PID_0101&MI_02') 'USB prefix'; $count++
    Assert-True (($row|ConvertTo-Json -Depth 5) -notmatch 'PRIVATE-SERIAL') 'privacy'; $count++
    Assert-True (@($row.hardware_ids).Count -eq 2) 'hardware ids'; $count++
    Assert-True ($null -eq (Get-CandidateIdentity 'BTHENUM\VID_374E&PID_0101')) 'ignore Bluetooth'; $count++
    Assert-True ($null -eq (Get-CandidateIdentity 'USB\VID_374E&PID_01010\BAD')) 'reject false PID prefix'; $count++
    Assert-True ((Get-CandidateIdentity 'usb\vid_374e&pid_0101&mi_00\X') -eq 'Chromatic video interface (MI_00)') 'camera'; $count++
    Assert-True ((Get-CandidateIdentity 'USB\VID_33AA&PID_0120\X') -eq 'GWU2X FPGA link candidate') 'FPGA'; $count++
    $empty=[pscustomobject]@{ok=$true;candidates=@()}
    $failed=[pscustomobject]@{ok=$false;candidates=@()}
    $present=[pscustomobject]@{ok=$true;candidates=@($row)}
    $link=[pscustomobject]@{ok=$true;candidates=@([pscustomobject]@{kind='GWU2X FPGA link candidate';status='OK'})}
    Assert-True ((Get-InventorySummary $empty) -eq 'NOT_DETECTED') 'absent'; $count++
    Assert-True ((Get-InventorySummary $failed) -eq 'QUERY_FAILED') 'failed query'; $count++
    Assert-True ((Get-InventorySummary $present) -eq 'CHROMATIC_ENUMERATED') 'present'; $count++
    Assert-True ((Get-InventorySummary $link) -eq 'FPGA_LINK_CANDIDATE_ONLY') 'link only'; $count++
    Assert-True ((Get-Comparison $empty $present) -eq 'RECONNECT_CORRELATED') 'reconnect'; $count++
    Assert-True ((Get-Comparison $present $present) -eq 'BASELINE_NOT_EMPTY') 'baseline gate'; $count++
    Assert-True ((Get-Comparison $failed $present) -eq 'QUERY_FAILED') 'comparison failed'; $count++
    $stages=@(Get-StageResults $present $null)
    Assert-True ($stages.Count -eq 8) 'all stages present'; $count++
    Assert-True (@($stages|Where-Object {$_.status -eq 'BLOCKED'}).Count -eq 6) 'locked hardware tests'; $count++
    $r=New-Report $present $null $empty 'RECONNECT_CORRELATED'
    Assert-True ($r.physical_io.sectors_read -eq 0 -and -not $r.physical_io.cartridge_commands) 'no false physical claims'; $count++
    Write-Output ('SELFTEST PASS '+$count+'/18 (synthetic input, no device calls)')
}

function Show-Report {
    param($Report)
    Write-Host ''
    foreach ($d in $Report.inventory.candidates) {
        Write-Host ('  '+$d.kind+' | '+$d.status+' | '+$d.usb_id+' '+$d.com_port) -ForegroundColor Cyan
    }
    if (@($Report.inventory.candidates).Count -eq 0) { Write-Host '  No matching USB entries returned.' -ForegroundColor Yellow }
    foreach ($s in $Report.stages) {
        $colour='Yellow'
        if ($s.status -eq 'CHROMATIC_ENUMERATED') {$colour='Green'}
        if ($s.status -eq 'QUERY_FAILED') {$colour='Red'}
        Write-Host ('  {0}  {1,-32} {2}' -f $s.id,$s.name,$s.status) -ForegroundColor $colour
    }
    if ($Report.reconnect_result) {Write-Host ('  Reconnect comparison: '+$Report.reconnect_result)}
}

function Save-Report {
    param($Report)
    $dir=Join-Path ([Environment]::GetFolderPath('LocalApplicationData')) 'PixselStudios\ChromaticDiagnostics'
    if ([string]::IsNullOrWhiteSpace([Environment]::GetFolderPath('LocalApplicationData'))) {throw 'No local report directory'}
    [void][IO.Directory]::CreateDirectory($dir)
    # A unique file; no replacement of existing reports. Host PC only.
    $file=Join-Path $dir ('CHR-USB-R01-'+[DateTime]::UtcNow.ToString('yyyyMMdd-HHmmss')+'-'+[Guid]::NewGuid().ToString('N').Substring(0,8)+'.json')
    $json=$Report|ConvertTo-Json -Depth 9
    [IO.File]::WriteAllText($file,$json,(New-Object System.Text.UTF8Encoding($false)))
    return $file
}

if ($SelfTest) { Invoke-SelfTest; return }
if ($InventoryOnly) {
    [void](Invoke-SelfTest)
    $inv=Get-UsbInventory
    New-Report $inv (Get-ToolPreflight) $null 'NOT_RUN' | ConvertTo-Json -Depth 9
    return
}
if ($env:OS -ne 'Windows_NT') { throw 'Windows PowerShell is required.' }

try { $Host.UI.RawUI.WindowTitle = 'Pixsel Studios | Chromatic Diagnostics R01' } catch {}
Invoke-SelfTest
Write-Host '============================================================' -ForegroundColor Cyan
Write-Host '  PIXSEL OS - CHROMATIC EDITION     USB DIAGNOSTICS R01' -ForegroundColor Cyan
Write-Host '============================================================' -ForegroundColor Cyan
Write-Host '  Safe PC inventory only. No serial commands or firmware changes.'
Write-Host '  Remove the Kaico only while the Chromatic is powered off.'
Write-Host '  For this initial test, leave the cartridge slot empty.'
Write-Host ''
Write-Host '  A  Run all currently available tests (default)'
Write-Host '  C  Compare disconnected / connected USB inventory'
Write-Host '  L  List all eight planned test stages'
Write-Host '  Q  Quit'
while ($true) {
    $choice=([string](Read-Host 'Choose A, C, L or Q')).Trim().ToUpperInvariant()
    if ($choice -eq 'Q') {break}
    if ($choice -eq 'L') {
        foreach ($key in $StageNames.Keys) {Write-Host ('  '+$key+'  '+$StageNames[$key])}
        continue
    }
    if ($choice -notin @('','A','C')) {Write-Host 'Choose A, C, L or Q.';continue}
    $before=$null; $comparison='NOT_RUN'
    if ($choice -eq 'C') {
        [void](Read-Host 'Unplug only the USB cable, wait for Windows, then press Enter')
        $before=Get-UsbInventory
        [void](Read-Host 'Connect the Chromatic with an empty slot, wait for Windows, then press Enter')
    } else {
        Write-Host 'Reading Windows Plug and Play inventory...'
    }
    $inventory=Get-UsbInventory
    if ($null -ne $before) {$comparison=Get-Comparison $before $inventory}
    $report=New-Report $inventory (Get-ToolPreflight) $before $comparison
    Show-Report $report
    try {
        $path=Save-Report $report
        Write-Host ('Report saved: '+$path) -ForegroundColor Green
        Write-Host 'Send the JSON report to Pixsel Studios in this chat.'
        # Only Explorer selection of the new PC report; no device commands.
        $open=([string](Read-Host 'Open report folder? Y/N')).Trim().ToUpperInvariant()
        if ($open -eq 'Y') { Start-Process -FilePath (Join-Path $env:WINDIR 'explorer.exe') -ArgumentList ('/select,"'+$path+'"') }
    } catch {
        Write-Host 'Could not save or open the local report. Results follow:' -ForegroundColor Red
        $report|ConvertTo-Json -Depth 9|Write-Host
    }
    Write-Host ''
}
