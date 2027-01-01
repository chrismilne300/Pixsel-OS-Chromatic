# PS-TEST-01 - CHR-R96 FPGA build-only evidence collector (Windows PowerShell 5.1+).
# Collects selected reports/logs, not firmware, source, ROMs, saves or personal folders.
# Nothing is uploaded. Run after the local build has finished. Originals are read only.
[CmdletBinding()]
param(
    [string]$SessionPath,
    [switch]$NoExplorer
)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version 2.0

function Assert-NotReparsePoint {
    param([System.IO.FileSystemInfo]$Item)
    if (($Item.Attributes -band [System.IO.FileAttributes]::ReparsePoint) -ne 0) {
        throw "Unexpected reparse point: $($Item.Name). No archive created."
    }
}

function Get-PlainItem {
    # Walk each relative path component. Do not follow a junction/symlink inside the session.
    param([System.IO.DirectoryInfo]$Root, [string]$RelativePath)
    $current = $Root
    foreach ($part in ($RelativePath -split '/')) {
        $candidate = Join-Path $current.FullName $part
        try {
            $current = Get-Item -LiteralPath $candidate -Force -ErrorAction Stop
        } catch [System.Management.Automation.ItemNotFoundException] {
            return $null
        }
        Assert-NotReparsePoint $current
    }
    return $current
}

$partial = $null
$archive = $null
$createdPartial = $false
try {
    if (-not $SessionPath) {
        if (-not $env:LOCALAPPDATA) { throw 'LOCALAPPDATA is not defined.' }
        $builds = Join-Path $env:LOCALAPPDATA 'PixselStudios\ChromaticBuilds'
        $session = Get-ChildItem -LiteralPath $builds -Directory -Force |
            Where-Object { $_.Name -like 'CHR-R96-fpga-*' } |
            Sort-Object -Property LastWriteTimeUtc -Descending |
            Select-Object -First 1
        if ($null -eq $session) { throw 'No CHR-R96-fpga-* session folder found.' }
    } else {
        $session = Get-Item -LiteralPath $SessionPath -Force
    }
    if (-not $session.PSIsContainer -or $session.Name -notlike 'CHR-R96-fpga-*') {
        throw 'Select a CHR-R96-fpga-* build session folder, not its source folder.'
    }
    Assert-NotReparsePoint $session
    $root = $session.FullName
    Write-Host "Session: $root"

    $files = New-Object 'System.Collections.Generic.List[System.IO.FileInfo]'
    $missing = New-Object 'System.Collections.Generic.List[string]'
    # Exact root-level evidence only. Configuration receipts are optional.
    $report = Get-PlainItem $session 'R96-build-report.json'
    if ($null -eq $report) {
        $missing.Add('R96-build-report.json')
    } elseif ($report -isnot [System.IO.FileInfo]) {
        throw 'R96-build-report.json is not a regular file.'
    } else {
        $files.Add($report)
        try {
            $receipt = Get-Content -LiteralPath $report.FullName -Raw | ConvertFrom-Json
            if ($receipt.PSObject.Properties['status'] -and $receipt.status -eq 'STARTED') {
                Write-Warning 'Build receipt still says STARTED. This evidence may be incomplete; collect after build completion if possible.'
            }
        } catch {
            Write-Warning 'Could not parse build report; it will still be included for review.'
        }
    }
    foreach ($name in @('R96-config-change.json', 'R96-config-receipt.json')) {
        $item = Get-PlainItem $session $name
        if ($null -ne $item) {
            if ($item -isnot [System.IO.FileInfo]) { throw "$name is not a regular file." }
            $files.Add($item)
        }
    }

    # Exact known log names; no recursive walk of arbitrary source trees.
    $logs = Get-PlainItem $session 'logs'
    if ($null -eq $logs) {
        $missing.Add('logs/')
    } else {
        if ($logs -isnot [System.IO.DirectoryInfo]) { throw 'logs is not a directory.' }
        $logNames = @('git-init.log', 'git-line-endings.log', 'git-fetch.log',
            'git-checkout.log', 'git-head.log', 'git-tree.log', 'git-mister.log',
            'git-clean.log', 'gowin.log', 'gowin-stdout.log', 'gowin-stderr.log',
            'gowin-options.log', 'gowin-preflight.log', 'gowin-help.log')
        foreach ($name in $logNames) {
            $item = Get-PlainItem $session ('logs/' + $name)
            if ($null -ne $item) {
                if ($item -isnot [System.IO.FileInfo]) { throw "logs/$name is not a regular file." }
                $files.Add($item)
            }
        }
        if (-not ($files | Where-Object { $_.Name -eq 'gowin.log' })) { $missing.Add('logs/gowin.log') }
    }

    $reportFolders = @('source/fpga/esp32t/impl/pnr', 'source/fpga/esp32t/impl/gwsynthesis')
    $reportExtensions = @('.log', '.txt', '.html', '.htm', '.rpt', '.tr', '.twr', '.json', '.csv', '.xml', '.pin')
    foreach ($folder in $reportFolders) {
        $dir = Get-PlainItem $session $folder
        if ($null -eq $dir) {
            $missing.Add($folder + '/')
            continue
        }
        if ($dir -isnot [System.IO.DirectoryInfo]) { throw "$folder is not a directory." }
        $reportFiles = @(Get-ChildItem -LiteralPath $dir.FullName -File -Force |
            Where-Object { ($_.Name -like 'evt1_x2.*' -or $_.Name -like 'evt1_x2_*') -and $_.Extension -in $reportExtensions })
        if ($reportFiles.Count -eq 0) { $missing.Add($folder + '/[reports]') }
        foreach ($item in $reportFiles) {
            Assert-NotReparsePoint $item
            $files.Add($item)
        }
    }
    if ($files.Count -eq 0) { throw 'No R96 evidence files found.' }
    foreach ($name in $missing) { Write-Warning "Missing evidence (possibly a failed early build): $name" }

    $desktop = [Environment]::GetFolderPath('Desktop')
    if (-not $desktop -or -not [IO.Directory]::Exists($desktop)) { throw 'Desktop folder unavailable.' }
    $stamp = Get-Date -Format 'yyyyMMdd-HHmmss-fff'
    $suffix = [Guid]::NewGuid().ToString('N').Substring(0, 8)
    $zip = Join-Path $desktop "Pixsel_Chromatic_R96_Evidence_${stamp}_${suffix}.zip"
    $partial = "$zip.partial"
    Add-Type -AssemblyName System.IO.Compression
    Add-Type -AssemblyName System.IO.Compression.FileSystem

    $index = New-Object 'System.Collections.Generic.List[object]'
    $archive = [IO.Compression.ZipFile]::Open($partial, [IO.Compression.ZipArchiveMode]::Create)
    $createdPartial = $true
    try {
        foreach ($file in $files) {
            $relative = $file.FullName.Substring($root.Length + 1).Replace('\', '/')
            [void][IO.Compression.ZipFileExtensions]::CreateEntryFromFile($archive, $file.FullName, $relative)
            $index.Add([ordered]@{ path = $relative; bytes = $file.Length })
        }
        $metadata = [ordered]@{
            rule = 'PS-TEST-01'
            checkpoint = 'CHR-R96'
            session = $session.Name
            collected_utc = [DateTime]::UtcNow.ToString('o')
            missing_expected = @($missing.ToArray())
            original_files = @($index.ToArray())
            firmware_included = $false
        }
        $entry = $archive.CreateEntry('R96-evidence-index.json')
        $writer = [IO.StreamWriter]::new($entry.Open())
        try { $writer.Write(($metadata | ConvertTo-Json -Depth 5)) } finally { $writer.Dispose() }
    } finally {
        $archive.Dispose()
        $archive = $null
    }
    [IO.File]::Move($partial, $zip)
    $createdPartial = $false
    Write-Host "`nSUCCESS - Evidence ZIP created ($($files.Count) original files plus index)" -ForegroundColor Green
    Write-Host $zip
    Write-Host 'Review the local evidence and upload this single ZIP manually. No firmware is included.'
    if (-not $NoExplorer) {
        try { Start-Process explorer.exe -ArgumentList ('/select,"' + $zip + '"') }
        catch { Write-Warning 'Could not open File Explorer; the ZIP is on your Desktop.' }
    }
} catch {
    if ($null -ne $archive) { $archive.Dispose() }
    if ($createdPartial -and $partial -and [IO.File]::Exists($partial)) {
        [IO.File]::Delete($partial)
    }
    Write-Host "`nSTOP - $($_.Exception.Message)" -ForegroundColor Red
    Write-Host 'If access was denied, reopen PowerShell as administrator using the SAME Windows account as the build and retry.'
    Write-Host 'Do not take ownership, change permissions, reconnect hardware or rerun the build solely to collect evidence.'
    exit 1
}
