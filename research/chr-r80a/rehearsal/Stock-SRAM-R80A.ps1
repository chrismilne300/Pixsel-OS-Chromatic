[CmdletBinding()]
param([switch]$SelfTest)
Set-StrictMode -Version 2
$ErrorActionPreference='Stop'
$exe='C:\Gowin\Gowin_V1.9.12.04_x64\Programmer\bin\programmer_cli.exe'
$exeHash='ca28fe178b04fd99780267787f61b0e0ec3729d579fe237ff454c1a0353e8ef6'
$stockName='V18_14_14d4d7ba30da12477dd8f0af739b6e5ef7653805.fs'
$stockHash='3e37ee1f3b3aa8bce2075f6e8217053023114ce21c46492c65269577f0277fde'
# Only the documented read-code and volatile stock SRAM operations are available.
# NEVER accept external mode, cable, target, or bitstream parameters.
$expectedUser='1337D00D'
$requiredBits=[uint32]0x60006000
# bits 0..5, 7..9, 11, 19..21, 25..27, 31: hold on error, erase,
# edit, SPI program, bypass, ECC/CRC, sync retry or decompression failure.
$blockedBits=[uint32]2147483648
foreach ($b in @(0,1,2,3,4,5,7,8,9,11,19,20,21,25,26,27)) {$blockedBits=$blockedBits -bor ([uint32]1 -shl $b)}
function Test-Status([string]$Hex) {
    if ($Hex -notmatch '^[0-9a-fA-F]{8}$') {return $false}
    $n=[Convert]::ToUInt32($Hex,16)
    return (($n -band $requiredBits) -eq $requiredBits -and ($n -band $blockedBits) -eq 0)
}
function Get-HashSafe([string]$Path) {
    try { (Get-FileHash -LiteralPath $Path -Algorithm SHA256 -ErrorAction Stop).Hash.ToLowerInvariant() } catch { '' }
}
function Test-StockFile([string]$Path) {
    try {return ((Get-Item -LiteralPath $Path -ErrorAction Stop).Length -eq 7465794 -and (Get-HashSafe $Path) -ceq $stockHash)} catch {return $false}
}
function Get-DeviceState {
    $links=@(); $main=@()
    foreach ($d in @(Get-PnpDevice -PresentOnly -ErrorAction Stop)) {
        if ($d.InstanceId -match '^USB\\VID_33AA&PID_0120(?:[&\\]|$)') {
            $service=''
            try { $service=[string](Get-PnpDeviceProperty -InstanceId $d.InstanceId -KeyName 'DEVPKEY_Device_Service' -ErrorAction Stop).Data } catch {}
            $links += [pscustomobject]@{Status=[string]$d.Status;Service=$service;Id=[string]$d.InstanceId}
        }
        if ($d.InstanceId -match '^USB\\VID_374E&PID_0101\\') {
            $main += [pscustomobject]@{Status=[string]$d.Status;Id=[string]$d.InstanceId}
        }
    }
    [pscustomobject]@{Links=$links;Composite=$main}
}
function Get-SanitizedState($s) {
    [ordered]@{
        links=@($s.Links | ForEach-Object { [ordered]@{status=$_.Status;winusb=($_.Service -ceq 'WinUSB')} })
        composite=@($s.Composite | ForEach-Object { [ordered]@{status=$_.Status} })
    }
}
function Test-Connected($s) {
    return (@($s.Links).Count -eq 1 -and @($s.Composite).Count -eq 1 -and
        $s.Links[0].Status -ceq 'OK' -and $s.Links[0].Service -ceq 'WinUSB' -and
        $s.Composite[0].Status -ceq 'OK' -and $s.Links[0].Id -ne '' -and $s.Composite[0].Id -ne '')
}
function Test-SameState($a,$b) {
    return ((Test-Connected $a) -and (Test-Connected $b) -and
        $a.Links[0].Id -ceq $b.Links[0].Id -and $a.Composite[0].Id -ceq $b.Composite[0].Id)
}
function Test-Disconnected($s) { return (@($s.Links).Count -eq 0 -and @($s.Composite).Count -eq 0) }
function Reserve-Attempt([string]$Lock,[string]$Receipt) {
    $stream=$null
    try {
        $stream=[IO.File]::Open($Lock,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None)
        $bytes=[Text.Encoding]::UTF8.GetBytes([IO.Path]::GetFileName($Receipt))
        $stream.Write($bytes,0,$bytes.Length); $stream.Flush()
        return $true
    } catch { return $false } finally { if ($null -ne $stream) { $stream.Dispose() } }
}
function Test-NoOtherProgrammer {
    return (@(Get-Process -Name programmer,programmer_cli,openFPGALoader -ErrorAction SilentlyContinue).Count -eq 0)
}
function New-Args([ValidateSet('scan','codes','stock')][string]$Mode,[string]$StockPath) {
    $common='--cable-index 0 --frequency 2.5MHz'
    if ($Mode -ceq 'scan') {return ('--scan '+$common)}
    $target='--device GW5A-25A --chain_index 0 --chain_size 1 --chain_ir 8 '+$common
    if ($Mode -ceq 'codes') {return ($target+' --operation_index 0')}
    if ([string]::IsNullOrWhiteSpace($StockPath) -or $StockPath.Contains('"') -or -not [IO.Path]::IsPathRooted($StockPath) -or [IO.Path]::GetFileName($StockPath) -cne $stockName) {throw 'Not the exact stock file path'}
    return ($target+' --operation_index 2 --fsFile "'+$StockPath+'"')
}
function One-Match([string]$Output,[string]$Pattern) {
    $m=[regex]::Matches($Output,$Pattern)
    if ($m.Count -eq 1) {return $m[0].Groups[1].Value}
    return ''
}
function Parse-Output([string]$Mode,[string]$Output) {
    # Documented Gowin SUG502E CLI formatting; ambiguity is a HOLD.
    $r=[ordered]@{valid=$false;cable='';id='';usercode='';status_hex='';reason='unrecognized output'}
    if ($Output -match '(?im)\b(error|failed|failure|unable|unknown|warning|timeout|timed out|not found|fatal|aborted)\b|\b(?:embFlash|exFlash|sFlash|OTP)\b') {$r.reason='error or unexpected operation text';return $r}
    # Actual R80 device reports the GWU2X documented default 1.33 MHz even
    # when the CLI accepts the request 2.5MHz. Pin the observed cable endpoint
    # and clock, permitting only horizontal separator whitespace.
    $r.cable=One-Match $Output '(?im)^[ \t]*Target Cable:[ \t]*(Gowin USB Cable\(GWU2X\)/0/None/null)@1\.33[ \t]*MHz[ \t]*\r?$'
    if ($r.cable -ne '') {$r.cable=$r.cable+'@1.33 MHz'}
    if ($r.cable -eq '' -or [regex]::Matches($Output,'(?im)^\s*Target Cable:').Count -ne 1) {$r.reason='cable not unambiguous GWU2X';return $r}
    if ($Mode -ceq 'scan') {
        $r.id=One-Match $Output '(?im)^\s*ID:\s*0x(0*1281b)\s*$'
        if ($r.id -eq '' -or [regex]::Matches($Output,'(?im)^\s*ID:').Count -ne 1 -or
            [regex]::Matches($Output,'(?im)^\s*Device Info:').Count -ne 1 -or
            [regex]::Matches($Output,'(?im)^\s*1 device\(s\) found!\s*$').Count -ne 1 -or
            [regex]::Matches($Output,'(?im)^\s*\d+ device\(s\) found!').Count -ne 1) {$r.reason='exact single FPGA not identified';return $r}
        $r.valid=$true;$r.reason='single expected FPGA';return $r
    }
    $r.id=One-Match $Output '(?im)^\s*Target Device:\s*GW5A-25A\s*\(0x(0*1281b)\)\s*$'
    if ($r.id -eq '' -or [regex]::Matches($Output,'(?im)^\s*Target Device:').Count -ne 1) {$r.reason='expected device missing';return $r}
    $op=One-Match $Output '(?im)^\s*Operation\s+"([^"]+)"\s+for device#1\.\.\.\s*$'
    $expected='Read Device Codes';if ($Mode -ceq 'stock') {$expected='SRAM Program'}
    if ($op -cne $expected -or [regex]::Matches($Output,'(?im)^\s*Operation\s+').Count -ne 1) {$r.reason='wrong or ambiguous operation';return $r}
    $r.usercode=One-Match $Output '(?im)^\s*User Code is:\s*0x([0-9a-f]{8})\s*$'
    $r.status_hex=One-Match $Output '(?im)^\s*Status Code is:\s*0x([0-9a-f]{8})\s*$'
    if ($r.usercode -ine $expectedUser -or [regex]::Matches($Output,'(?im)^\s*User Code is:').Count -ne 1 -or
        [regex]::Matches($Output,'(?im)^\s*Status Code is:').Count -ne 1 -or -not (Test-Status $r.status_hex)) {$r.reason='stock UserCode or status not qualified';return $r}
    # Accept no different explicit ID Code line if the version emits one.
    $idLines=[regex]::Matches($Output,'(?im)^\s*(?:Device )?ID Code is:\s*([^\r\n]+)')
    if ($idLines.Count -gt 1 -or ($idLines.Count -eq 1 -and $idLines[0].Groups[1].Value.Trim() -notmatch '^0x0*1281b$')) {$r.reason='conflicting ID code';return $r}
    if ([regex]::Matches($Output,'(?im)^\s*Finished\.\s*$').Count -ne 1) {$r.reason='missing completion';return $r}
    if ($Mode -ceq 'stock' -and $Output -notmatch '(?im)^\s*Programming[^\r\n]*\b100%\s*$') {$r.reason='missing SRAM 100 percent progress';return $r}
    $r.valid=$true;$r.reason='expected code, status and completion';return $r
}
function New-ProcessInfo([string]$Mode,[string]$StockPath,[string]$Dir) {
    $p=New-Object Diagnostics.ProcessStartInfo
    $p.FileName=$exe;$p.Arguments=New-Args $Mode $StockPath
    $p.WorkingDirectory=$Dir;$p.UseShellExecute=$false;$p.CreateNoWindow=$true
    $p.RedirectStandardOutput=$true;$p.RedirectStandardError=$true
    $p.EnvironmentVariables['PATH']=([IO.Path]::GetDirectoryName($exe)+';'+$env:WINDIR+'\System32;'+$env:WINDIR)
    return $p
}
function Write-Report {
    $report | ConvertTo-Json -Depth 10 | Set-Content -LiteralPath (Join-Path $work 'CHR-R80A-report.json') -Encoding UTF8
}
function Invoke-Stage([ValidateSet('scan','codes','stock')][string]$Mode,[string]$Tag,[string]$StockPath,[int]$TimeoutMs) {
    # Rehash immediately before EVERY process, and recheck the stock file before the single dispatch.
    if ((Get-HashSafe $exe) -cne $exeHash -or -not (Test-NoOtherProgrammer)) {throw 'CLI hash or competing programmer check failed'}
    if ($Mode -ceq 'stock' -and (-not $report.stock_attempt_reserved -or -not (Test-StockFile $StockPath))) {throw 'Stock dispatch gate closed'}
    $dir=Join-Path $work $Tag;[void][IO.Directory]::CreateDirectory($dir)
    $r=[ordered]@{mode=$Mode;started=$false;terminated=$false;timed_out=$false;exit_code=$null;stdout_length=0;stderr_length=0;stdout_captured=$false;stderr_captured=$false;parsed=$null}
    $report.stages[$Tag]=$r
    $p=New-Object Diagnostics.Process
    $o=$null;$e=$null
    try {
        $p.StartInfo=New-ProcessInfo $Mode $StockPath $dir
        Write-Report
        if (-not $p.Start()) {$r.terminated=$true;throw 'CLI did not start'}
        $r.started=$true
        $o=$p.StandardOutput.ReadToEndAsync();$e=$p.StandardError.ReadToEndAsync()
        if (-not $p.WaitForExit($TimeoutMs)) {
            $r.timed_out=$true
            try {$p.Kill();$r.terminated=$p.WaitForExit(5000)} catch {}
            throw 'Programmer timeout; no retry'
        }
        $r.terminated=$true;$r.exit_code=$p.ExitCode
    } finally {
        if ($r.started -and -not $r.terminated) {try {if (-not $p.HasExited) {$p.Kill()};$r.terminated=$p.WaitForExit(5000)} catch {}}
        if ($null -ne $o -and $o.Wait(3000)) {
            [IO.File]::WriteAllText((Join-Path $dir 'stdout.txt'),$o.Result);$r.stdout_length=$o.Result.Length;$r.stdout_captured=$true
            $r.parsed=Parse-Output $Mode $o.Result
            Write-Host $o.Result
        }
        if ($null -ne $e -and $e.Wait(3000)) {
            [IO.File]::WriteAllText((Join-Path $dir 'stderr.txt'),$e.Result);$r.stderr_length=$e.Result.Length;$r.stderr_captured=$true
            if ($e.Result.Length -ne 0) {Write-Host $e.Result}
        }
        $p.Dispose();Write-Report
    }
    if (-not $r.started -or -not $r.terminated -or $r.timed_out -or $r.exit_code -ne 0 -or $r.stderr_length -ne 0 -or -not $r.stdout_captured -or -not $r.stderr_captured -or $null -eq $r.parsed -or -not $r.parsed.valid -or $null -eq $e -or -not $e.IsCompleted) {throw ('HOLD: '+$Tag+' did not give a qualified result')}
    return $r.parsed
}
function Assert-SameCable($a,$b) {if ($a.cable -cne $b.cable) {throw 'Vendor cable identifier changed'}}
function Assert-SameUnit($baseline) {if (-not (Test-SameState $baseline (Get-DeviceState))) {throw 'Windows device inventory changed'}}
function Invoke-SelfTest {
    $cable='Target Cable: Gowin USB Cable(GWU2X)/0/None/null@1.33 MHz'
    $scan=" Scanning!`r`n $cable`r`nDevice Info:`r`n `tFamily: GW5AR  `r`n`tName: GW5A-25A GW5A-25B GW5AS-25A GW5AS-25B GW5AR-25A GW5AR-25B  (One of them)  `r`n`tID: 0x0001281B  `r`n 1 device(s) found!`r`n Cost 0.1 second(s)`r`n  `r`n"
    $codes="$cable`nTarget Device: GW5A-25A(0x0001281B)`nOperation `"Read Device Codes`" for device#1...`nID Code is: 0x0001281B`nUser Code is: 0x1337D00D`nStatus Code is: 0x60006000`nFinished."
    $program=($codes -replace 'Read Device Codes','SRAM Program' -replace 'ID Code is: 0x0001281B','Programming...: [################] 100%')
    $tests=@(
        (Parse-Output scan $scan).valid,(Parse-Output codes $codes).valid,(Parse-Output stock $program).valid,
        (-not (Parse-Output scan ($scan -replace '1 device','2 device')).valid),
        (-not (Parse-Output scan ($scan+"`nID: 0x0001281B")).valid),
        (-not (Parse-Output scan ($scan -replace '1281B','1281A')).valid),
        (-not (Parse-Output scan ($scan -replace 'GWU2X','WINUSB')).valid),
        ((Parse-Output scan ($scan -replace '1\.33 MHz','1.33MHz')).valid),
        ((Parse-Output scan ($scan -replace '1\.33 MHz','1.33MHz')).cable -ceq (Parse-Output scan $scan).cable),
        (-not (Parse-Output scan ($scan -replace '1\.33 MHz','2.5MHz')).valid),
        (-not (Parse-Output scan ($scan -replace '1\.33 MHz','15MHz')).valid),
        (-not (Parse-Output scan ($scan -replace '/0/None/null','/1/None/null')).valid),
        (-not (Parse-Output scan ($scan -replace '/0/None/null','/0/123/null')).valid),
        (-not (Parse-Output scan ($scan+"`n"+$cable)).valid),
        (-not (Parse-Output codes ($codes -replace '1\.33 MHz','2.5MHz')).valid),
        (-not (Parse-Output stock ($program -replace '/0/None/null','/1/None/null')).valid),
        (-not (Parse-Output codes ($codes -replace '1337D00D','50585276')).valid),
        (-not (Parse-Output codes ($codes -replace '60006000','60006001')).valid),
        (-not (Parse-Output codes ($codes -replace '60006000','60002000')).valid),
        (-not (Parse-Output codes ($codes -replace 'ID Code is: 0x0001281B','ID Code is: 0x0001281A')).valid),
        (-not (Parse-Output codes ($codes+"`nUser Code is: 0x1337D00D")).valid),
        (-not (Parse-Output codes ($codes -replace 'Finished\.','')).valid),
        (-not (Parse-Output stock ($program -replace '100%','99%')).valid),
        (-not (Parse-Output stock ($program -replace 'SRAM Program','exFlash Program')).valid),
        (-not (Parse-Output stock ($program+"`nError: failed")).valid),
        (-not (Parse-Output codes ($codes+"`nTarget Device: GW5A-25A(0x0001281B)")).valid),
        ((New-Args scan '') -ceq '--scan --cable-index 0 --frequency 2.5MHz'),
        ((New-Args codes '') -ceq '--device GW5A-25A --chain_index 0 --chain_size 1 --chain_ir 8 --cable-index 0 --frequency 2.5MHz --operation_index 0'),
        ((New-Args stock ('C:\test dir\'+$stockName)) -ceq ('--device GW5A-25A --chain_index 0 --chain_size 1 --chain_ir 8 --cable-index 0 --frequency 2.5MHz --operation_index 2 --fsFile "C:\test dir\'+$stockName+'"'))
    )
    foreach ($b in @(0,1,2,3,4,5,7,8,9,11,19,20,21,25,26,27,31)) {
        $tests+=(-not (Test-Status ('{0:X8}' -f ($requiredBits -bor ([uint32]1 -shl $b)))))
    }
    foreach ($b in @(13,14,29,30)) {$tests+=(-not (Test-Status ('{0:X8}' -f ($requiredBits -bxor ([uint32]1 -shl $b)))))}
    $wrong=$false;try {$null=New-Args stock 'C:\test\evt1_x2.fs'} catch {$wrong=$true};$tests+=$wrong
    $badMode=$false;try {$null=New-Args 'flash' ''} catch {$badMode=$true};$tests+=$badMode
    $temp=Join-Path ([IO.Path]::GetTempPath()) ('R80A-lock-fixture-'+[guid]::NewGuid().ToString('N'))
    try {$tests+=(Reserve-Attempt $temp 'first.json');$tests+=(-not (Reserve-Attempt $temp 'second.json'))} finally {if (Test-Path -LiteralPath $temp) {Remove-Item -LiteralPath $temp -Force}}
    if (@($tests | Where-Object {-not $_}).Count -ne 0) {throw ('R80A selftest failure at indices: '+((0..($tests.Count-1) | Where-Object {-not $tests[$_]}) -join ','))}
    Write-Host ('R80A offline self-test PASS '+$tests.Count+'/'+$tests.Count+'; actual-format scan fixture and synthetic operation output; no programmer/device calls.')
}
if ($SelfTest) {Invoke-SelfTest;return}

$base=Join-Path $env:LOCALAPPDATA 'PixselStudios\ChromaticDiagnostics'
[void][IO.Directory]::CreateDirectory($base)
$stamp=[DateTime]::UtcNow.ToString('yyyyMMdd-HHmmss')+'-'+[guid]::NewGuid().ToString('N').Substring(0,8)
$work=Join-Path $base ('R80A-'+$stamp);[void][IO.Directory]::CreateDirectory($work)
$lock=Join-Path $base 'CHR-R80-stock-sram-one-shot.lock'
$report=[ordered]@{checkpoint='CHR-R80A';requested_jtag_mhz='2.5';expected_reported_jtag_mhz='1.33';created_utc=[DateTime]::UtcNow.ToString('o');status='BLOCKED';phase='offline';cli_sha256=$exeHash;stock_sha256=$stockHash;stock_hash_verified=$false;stock_attempt_reserved=$false;custom_firmware_requested=$false;flash_operation_requested=$false;stages=[ordered]@{};baseline_normal=$false;baseline_fpga='';same_unit_after=$false;visible_restart=$false;post_fpga='';final_fpga='';final_usb_absent=$false;error=''}
$stockPath=''
try {
    Write-Host 'CHR-R80A - OFFICIAL STOCK SRAM ONLY'
    Write-Host 'No custom firmware, flash/OTP operation, cart or SD access. Temporary programming has risk; stop on abnormal behavior.'
    Write-Host 'Unplug USB, switch OFF, remove cartridge. Use charged official battery pack. Disconnect other FPGA programmers.'
    if ((Read-Host 'Type DISCONNECTED STOCK PREP to begin') -cne 'DISCONNECTED STOCK PREP') {throw 'Cancelled'}
    if (-not (Test-Disconnected (Get-DeviceState))) {throw 'Chromatic still connected'}
    if (Test-Path -LiteralPath $lock) {throw 'One-shot lock already exists; no retry'}
    if ((Get-HashSafe $exe) -cne $exeHash -or -not (Test-NoOtherProgrammer)) {throw 'Exact CLI missing/changed or another programmer is active'}
    $src=Join-Path (Join-Path $env:USERPROFILE 'Downloads') $stockName
    if (-not (Test-StockFile $src)) {throw 'Exact official v18.14 .fs missing or changed in Downloads'}
    $stageDir=Join-Path $work 'stock-local-only';[void][IO.Directory]::CreateDirectory($stageDir)
    $stockPath=Join-Path $stageDir $stockName
    [IO.File]::Copy($src,$stockPath,$false)
    if (-not (Test-StockFile $stockPath)) {throw 'Stock copy failed verification'}
    $report.stock_hash_verified=$true
    Write-Host 'Switch ON normally without USB. Confirm the empty-slot screen is normal, with no abnormal heat/smell or battery warning.'
    if ((Read-Host 'Type NORMAL if normal') -cne 'NORMAL') {throw 'Baseline not normal'}
    $report.baseline_normal=$true
    if ((Read-Host 'Enter visible FPGA version') -cne '18.14') {throw 'Stock 18.14 not confirmed'}
    $report.baseline_fpga='18.14'
    Write-Host 'Switch OFF. Connect USB directly to this PC, then switch ON. Leave cable and battery alone during each operation.'
    if ((Read-Host 'Type CONNECTED STOCK to perform vendor preflight reads') -cne 'CONNECTED STOCK') {throw 'Cancelled before preflight'}
    $report.phase='preflight'
    $unit=Get-DeviceState
    if (-not (Test-Connected $unit)) {throw 'Expected single Chromatic WinUSB and stock composite not present'}
    $scan=Invoke-Stage scan '01-scan' '' 30000
    Assert-SameUnit $unit
    $pre=Invoke-Stage codes '02-pre-codes' '' 30000
    Assert-SameCable $scan $pre
    Assert-SameUnit $unit
    $report.phase='preflight_pass'
    Write-Report
    Write-Host 'Preflight passed: exact target, stock UserCode, documented healthy status.'
    Write-Host 'Next is ONE official stock image load into volatile SRAM. There is no flash programming command.'
    if ((Read-Host 'If screen/power are normal and you approve, type STOCK SRAM ONLY') -cne 'STOCK SRAM ONLY') {throw 'Cancelled before stock load'}
    Assert-SameUnit $unit
    if (-not (Test-StockFile $stockPath) -or (Get-HashSafe $exe) -cne $exeHash -or -not (Test-NoOtherProgrammer)) {throw 'Final stock / CLI / competing-tool check failed'}
    if (-not (Reserve-Attempt $lock ('R80A-'+$stamp+'.json'))) {throw 'One-shot lock already reserved'}
    $report.stock_attempt_reserved=$true;$report.phase='stock_sram';Write-Report
    Write-Host 'Stock SRAM load in progress. Do not disconnect USB or power. Allow up to 180 seconds.'
    $load=Invoke-Stage stock '03-stock-sram' $stockPath 180000
    Assert-SameCable $pre $load
    Start-Sleep -Seconds 8
    $report.phase='post_check'
    Assert-SameUnit $unit
    $post=Invoke-Stage codes '04-post-codes' '' 30000
    Assert-SameCable $pre $post
    Assert-SameUnit $unit
    $report.same_unit_after=$true
    if ((Read-Host 'Did you see a restart, with normal empty-slot screen and unchanged power/cable? Type YES only if observed') -cne 'YES') {throw 'Visible restart / normal behavior not confirmed'}
    $report.visible_restart=$true
    if ((Read-Host 'Enter current visible FPGA version') -cne '18.14') {throw 'Post-SRAM stock version not confirmed'}
    $report.post_fpga='18.14'
    $report.phase='final_boot'
    Write-Host 'All programmer calls have stopped. Switch OFF, unplug USB, then switch ON normally on the battery.'
    if ((Read-Host 'Type NORMAL if the disconnected stock screen is normal with no anomalies') -cne 'NORMAL') {throw 'Final normal boot not confirmed'}
    if ((Read-Host 'Enter final visible FPGA version') -cne '18.14') {throw 'Final stock version not confirmed'}
    $report.final_fpga='18.14';$report.final_usb_absent=Test-Disconnected (Get-DeviceState)
    if (-not $report.final_usb_absent) {throw 'USB still present'}
    $report.phase='complete';$report.status='STOCK_SRAM_REHEARSAL_OBSERVED'
} catch {
    $report.error=$_.Exception.Message
    if ($report.stock_attempt_reserved) {$report.status='HOLD_AFTER_RESERVATION'} else {$report.status='HOLD_BEFORE_STOCK_LOAD'}
    Write-Warning ('Stopped: '+$report.error+'; no automatic retry.')
} finally {
    Write-Report
    $active=@($report.stages.Values | Where-Object {$_.started -and -not $_.terminated})
    if ($active.Count -gt 0 -or -not (Test-NoOtherProgrammer)) {
        Write-Warning 'Programmer termination not confirmed. Do not start another operation or unplug during an active transfer. Seek assistance.'
    } else {
        Write-Host 'Programmer stopped. Switch the Chromatic OFF and disconnect USB. Leave it disconnected for review.'
    }
    # Include only known report/log artifacts, never the copied .fs or any binary output.
    $evidence=Join-Path $work 'evidence';[void][IO.Directory]::CreateDirectory($evidence)
    Copy-Item -LiteralPath (Join-Path $work 'CHR-R80A-report.json') -Destination $evidence
    foreach ($tag in @('01-scan','02-pre-codes','03-stock-sram','04-post-codes')) {
        foreach ($name in @('stdout.txt','stderr.txt','output.txt')) {
            $f=Join-Path (Join-Path $work $tag) $name
            if (Test-Path -LiteralPath $f -PathType Leaf) {Copy-Item -LiteralPath $f -Destination (Join-Path $evidence ($tag+'-'+$name))}
        }
    }
    if ($report.stock_attempt_reserved -and (Test-Path -LiteralPath $lock)) {Copy-Item -LiteralPath $lock -Destination $evidence}
    $zip=Join-Path ([Environment]::GetFolderPath('Desktop')) ('CHR-R80A-Stock-SRAM-'+$stamp+'.zip')
    Compress-Archive -LiteralPath @(Get-ChildItem -LiteralPath $evidence -File | ForEach-Object {$_.FullName}) -DestinationPath $zip
    Write-Host ('Created: '+$zip)
    Write-Host 'Upload this ONE ZIP for review. It may contain vendor cable identifiers; share privately. No custom firmware is authorized.'
}
