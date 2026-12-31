[CmdletBinding()]
param([switch]$SelfTest)
Set-StrictMode -Version 2
$ErrorActionPreference = 'Stop'
$exe = 'C:\msys64\ucrt64\bin\openFPGALoader.exe'
$archive = 'C:\msys64\var\cache\pacman\pkg\mingw-w64-ucrt-x86_64-openFPGALoader-1.2.0-1-any.pkg.tar.zst'
$exeHash = '8303ef37244ae860e07990c5daacc84311bf394715d03481b5367af258642e28'
$archiveHash = '25db574b01eb6efba40175538f3970200cf6f803df57f503d7cf44e3a3d55e5b'
$dangerPattern = '(?i)error|failed|unable|unknown|not found|warning|timeout|timed out'
function NowMs { [long][DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds() }
function Get-HashSafe([string]$Path) {
    try { (Get-FileHash -LiteralPath $Path -Algorithm SHA256 -ErrorAction Stop).Hash.ToLowerInvariant() } catch { '' }
}
function Test-Hashes { ((Get-HashSafe $exe) -ceq $exeHash -and (Get-HashSafe $archive) -ceq $archiveHash) }
function Test-ID([string]$Output,[int]$Code) {
    if ($Code -ne 0 -or $Output -match $dangerPattern) { return $false }
    $patterns = @('(?im)^\s*index\s+0:\s*$','(?im)^\s*idcode\s+0x0*1281b\s*$','(?im)^\s*manufacturer\s+Gowin\s*$','(?im)^\s*family\s+GW5A\s*$','(?im)^\s*model\s+GW5A-25\s*$','(?im)^\s*irlength\s+8\s*$')
    foreach ($pattern in $patterns) { if ([regex]::Matches($Output,$pattern).Count -ne 1) {return $false} }
    foreach ($field in @('index','idcode','manufacturer','family','model','irlength')) {
        if ([regex]::Matches($Output,('(?im)^\s*'+$field+'\b')).Count -ne 1) { return $false }
    }
    return $true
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
function Test-NoOtherLoader { return (@(Get-Process -Name openFPGALoader -ErrorAction SilentlyContinue).Count -eq 0) }
function New-LoaderStartInfo([ValidateSet('detect','reload')][string]$Mode) {
    $s=New-Object System.Diagnostics.ProcessStartInfo
    $s.FileName=$exe
    if ($Mode -ceq 'detect') { $s.Arguments='--detect --cable gwu2x' }
    elseif ($Mode -ceq 'reload') { $s.Arguments='--reset --cable gwu2x --verbose' }
    else { throw 'Invalid tool mode' }
    $s.WorkingDirectory=[IO.Path]::GetDirectoryName($exe)
    $s.UseShellExecute=$false; $s.CreateNoWindow=$true
    $s.RedirectStandardOutput=$true; $s.RedirectStandardError=$true
    $s.EnvironmentVariables['PATH']=($s.WorkingDirectory+';'+$env:WINDIR+'\System32;'+$env:WINDIR)
    return $s
}
function Invoke-BoundedProcess($s,[int]$TimeoutMs) {
    $r=[ordered]@{attempted=$true;started=$false;status='PROCESS_ERROR';exit_code=$null;
        termination_confirmed=$false;stdout_length=0;stderr_length=0;id_match=$false;error_text_detected=$false;
        dispatch_ms=(NowMs);finished_ms=$null}
    $p=New-Object System.Diagnostics.Process
    try {
        $p.StartInfo=$s
        if (-not $p.Start()) { $r.termination_confirmed=$true; return $r }
        $r.started=$true
        $o=$p.StandardOutput.ReadToEndAsync(); $e=$p.StandardError.ReadToEndAsync()
        if (-not $p.WaitForExit($TimeoutMs)) {
            $r.status='TIMEOUT'
            try { $p.Kill(); $r.termination_confirmed=$p.WaitForExit(2000) } catch {}
            return $r
        }
        $r.termination_confirmed=$true
        if (-not $o.Wait(2000) -or -not $e.Wait(2000)) { return $r }
        $r.exit_code=$p.ExitCode
        $r.stdout_length=$o.Result.Length; $r.stderr_length=$e.Result.Length
        $output=$o.Result+"`n"+$e.Result
        $r.error_text_detected=($output -match $dangerPattern)
        $r.id_match=(Test-ID $output $r.exit_code)
        Write-Host $o.Result; Write-Host $e.Result
        if ($r.exit_code -eq 0 -and -not $r.error_text_detected -and $r.stderr_length -eq 0 -and $r.id_match) { $r.status='TOOL_RESULT_CONSISTENT' }
        else { $r.status='TOOL_RESULT_UNEXPECTED' }
        return $r
    } catch {
        if ($r.started) {
            try { if (-not $p.HasExited) { $p.Kill() }; $r.termination_confirmed=$p.WaitForExit(2000) } catch {}
        } else { $r.termination_confirmed=$true }
        return $r
    } finally { $r.finished_ms=(NowMs); $p.Dispose() }
}
function Test-ToolResult($r) {
    return ($r.status -ceq 'TOOL_RESULT_CONSISTENT' -and $r.started -eq $true -and
        $r.termination_confirmed -eq $true -and $r.exit_code -eq 0 -and
        $r.stderr_length -eq 0 -and $r.id_match -eq $true -and $r.error_text_detected -eq $false)
}
# Monitoring collects only matching PnP counts/identity equality, not raw instance IDs.
# A missed interval cannot be treated as proof of no reload.
function Start-StockMonitor($state) {
    Start-Job -ArgumentList @($state.Composite[0].Id,$state.Links[0].Id) -ScriptBlock {
        param([string]$StockId,[string]$LinkId)
        $ErrorActionPreference='Stop'
        $sw=[Diagnostics.Stopwatch]::StartNew()
        while ($sw.ElapsedMilliseconds -lt 35000) {
            $begin=[long][DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds()
            try {
                $all=@(Get-PnpDevice -PresentOnly -ErrorAction Stop)
                $c=@($all | Where-Object { $_.InstanceId -match '^USB\\VID_374E&PID_0101\\' })
                $l=@($all | Where-Object { $_.InstanceId -match '^USB\\VID_33AA&PID_0120(?:[&\\]|$)' })
                [pscustomobject]@{begin_ms=$begin;end_ms=[long][DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds();
                    query_ok=$true;stock_count=$c.Count;link_count=$l.Count;
                    stock_match=($c.Count -eq 1 -and $c[0].InstanceId -ceq $StockId -and $c[0].Status -ceq 'OK');
                    link_match=($l.Count -eq 1 -and $l[0].InstanceId -ceq $LinkId -and $l[0].Status -ceq 'OK')}
            } catch {
                [pscustomobject]@{begin_ms=$begin;end_ms=[long][DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds();
                    query_ok=$false;stock_count=-1;link_count=-1;stock_match=$false;link_match=$false}
                break
            }
            Start-Sleep -Milliseconds 250
        }
    }
}
function Get-MonitorSummary($samples,[long]$Dispatch,[long]$End) {
    $pre=$false; $seenAbsent=$false; $seenReturn=$false; $bad=$false; $postCount=0
    if ($End -lt $Dispatch) { $bad=$true }
    $last=[long]0
    foreach ($m in @($samples)) {
        if ($m.begin_ms -lt $last -or $m.end_ms -lt $m.begin_ms) { $bad=$true }
        $last=[long]$m.begin_ms
        if (-not $m.query_ok) { $bad=$true; continue }
        if ($m.end_ms -le $Dispatch -and $m.stock_match -and $m.link_match) { $pre=$true }
        if ($m.begin_ms -lt $Dispatch -or $m.end_ms -gt $End) { continue }
        $postCount++
        if (-not $m.link_match -or $m.link_count -ne 1 -or $m.stock_count -lt 0 -or $m.stock_count -gt 1 -or ($m.stock_count -eq 1 -and -not $m.stock_match)) { $bad=$true }
        if ($m.stock_count -eq 0 -and $m.link_match) { $seenAbsent=$true }
        if ($seenAbsent -and $m.stock_match -and $m.link_match) { $seenReturn=$true }
    }
    [ordered]@{pre_sample_confirmed=$pre;post_samples=$postCount;stock_absence_observed=$seenAbsent;
        stock_return_observed=$seenReturn;unexpected_or_bad_sample=$bad;
        transition_observed=($pre -and $seenAbsent -and $seenReturn -and -not $bad)}
}
function Get-RehearsalStatus($r) {
    if (-not $r.reload_attempted) {return 'BLOCKED_BEFORE_RELOAD'}
    if (-not (Test-ToolResult $r.reload)) {return 'HOLD_TOOL_RESULT'}
    if (-not $r.connected_stock_normal -or $r.connected_fpga -cne '18.14' -or -not $r.same_inventory_after -or
        -not $r.power_usb_unchanged -or $r.anomaly -ne 'NO') {return 'HOLD_STOCK_CHECK'}
    if (-not $r.monitor.pre_sample_confirmed -or $r.monitor.unexpected_or_bad_sample) {return 'HOLD_MONITOR'}
    if (-not $r.monitor.transition_observed -and $r.visible_restart -cne 'YES') {return 'INCONCLUSIVE_NO_RESTART_OBSERVED'}
    if (-not $r.final_stock_normal -or $r.final_fpga -cne '18.14' -or -not $r.final_usb_absent) {return 'HOLD_FINAL_BOOT'}
    return 'STOCK_RESTART_AND_BOOT_OBSERVED'
}
function Save-Report($r,[string]$Path) {
    $json=$r|ConvertTo-Json -Depth 10
    # A separate temp file followed by replace protects the previous valid receipt.
    $tmp=$Path+'.tmp'
    [IO.File]::WriteAllText($tmp,$json,(New-Object System.Text.UTF8Encoding($false)))
    if ([IO.File]::Exists($Path)) {
        $backup=$Path+'.previous'
        if ([IO.File]::Exists($backup)) { [IO.File]::Delete($backup) }
        [IO.File]::Replace($tmp,$Path,$backup)
        [IO.File]::Delete($backup)
    }
    else { [IO.File]::Move($tmp,$Path) }
}
function Read-StockVersion([string]$Prompt) {
    $a=Read-Host $Prompt
    if ($a -ceq '18.14') {return '18.14'}
    if ([string]::IsNullOrWhiteSpace($a)) {return 'UNAVAILABLE'}
    return 'OTHER_VERSION'
}
function Reserve-Attempt([string]$Lock,[string]$Receipt) {
    $stream=$null
    try {
        $stream=[IO.File]::Open($Lock,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None)
        $bytes=[Text.Encoding]::UTF8.GetBytes([IO.Path]::GetFileName($Receipt))
        $stream.Write($bytes,0,$bytes.Length); $stream.Flush()
        return $true
    } catch { return $false } finally { if ($null -ne $stream) { $stream.Dispose() } }
}
function Copy-Ordered($x) {
    $copy=[ordered]@{}
    foreach ($key in $x.Keys) { $copy[$key]=$x[$key] }
    return $copy
}
function Invoke-SelfTests {
    $good="index 0:`n idcode 0x1281b`n manufacturer Gowin`n family GW5A`n model GW5A-25`n irlength 8"
    $link=[pscustomobject]@{Status='OK';Service='WinUSB';Id='fake-link'}
    $stock=[pscustomobject]@{Status='OK';Id='fake-stock'}
    $empty=[pscustomobject]@{Links=@();Composite=@()}
    $state=[pscustomobject]@{Links=@($link);Composite=@($stock)}
    $wrong=[pscustomobject]@{Links=@($link);Composite=@([pscustomobject]@{Status='OK';Id='different'})}
    $dup=[pscustomobject]@{Links=@($link,$link);Composite=@($stock)}
    $badService=[pscustomobject]@{Links=@([pscustomobject]@{Status='OK';Service='other';Id='fake-link'});Composite=@($stock)}
    $goodTool=[ordered]@{status='TOOL_RESULT_CONSISTENT';started=$true;termination_confirmed=$true;exit_code=0;stderr_length=0;id_match=$true;error_text_detected=$false}
    $badTool=(Copy-Ordered $goodTool);$badTool.status='TIMEOUT'
    $m1=[pscustomobject]@{begin_ms=100;end_ms=120;query_ok=$true;stock_count=1;link_count=1;stock_match=$true;link_match=$true}
    $m2=[pscustomobject]@{begin_ms=210;end_ms=220;query_ok=$true;stock_count=0;link_count=1;stock_match=$false;link_match=$true}
    $m3=[pscustomobject]@{begin_ms=230;end_ms=240;query_ok=$true;stock_count=1;link_count=1;stock_match=$true;link_match=$true}
    $m4=[pscustomobject]@{begin_ms=245;end_ms=250;query_ok=$true;stock_count=0;link_count=0;stock_match=$false;link_match=$false}
    $mon=Get-MonitorSummary @($m1,$m2,$m3) 200 300
    $nomon=Get-MonitorSummary @($m1,$m3) 200 300
    $badmon=Get-MonitorSummary @($m1,$m2,$m3,$m4) 200 300
    $r=[ordered]@{reload_attempted=$true;reload=$goodTool;connected_stock_normal=$true;connected_fpga='18.14';same_inventory_after=$true;
        power_usb_unchanged=$true;anomaly='NO';monitor=$mon;visible_restart='NO';final_stock_normal=$true;final_fpga='18.14';final_usb_absent=$true}
    $tests=@(
        (Test-ID $good 0),(-not (Test-ID $good 1)),(-not (Test-ID ($good+"`n"+$good) 0)),
        (-not (Test-ID ($good -replace '1281b','1281a') 0)),(-not (Test-ID ($good+"`nindex 1:") 0)),
        (-not (Test-ID ($good+"`nError") 0)),(-not (Test-ID ($good+"`nwarning") 0)),
        (Test-Connected $state),(-not (Test-Connected $dup)),(-not (Test-Connected $badService)),
        (Test-SameState $state $state),(-not (Test-SameState $state $wrong)),(-not (Test-Connected $empty)),
        (Test-Disconnected $empty),(-not (Test-Disconnected $state)),(Test-ToolResult $goodTool),(-not (Test-ToolResult $badTool)),
        ((New-LoaderStartInfo detect).Arguments -ceq '--detect --cable gwu2x'),
        ((New-LoaderStartInfo reload).Arguments -ceq '--reset --cable gwu2x --verbose'),
        ($mon.transition_observed),(-not $nomon.transition_observed),($badmon.unexpected_or_bad_sample),
        (-not (Get-MonitorSummary @($m2,$m3) 200 300).transition_observed),
        (-not (Get-MonitorSummary @($m1,$m2) 200 300).transition_observed),
        ((Get-RehearsalStatus $r) -ceq 'STOCK_RESTART_AND_BOOT_OBSERVED')
    )
    $cases=@(
        @('reload_attempted',$false,'BLOCKED_BEFORE_RELOAD'),@('reload',$badTool,'HOLD_TOOL_RESULT'),
        @('connected_fpga','18.15','HOLD_STOCK_CHECK'),@('same_inventory_after',$false,'HOLD_STOCK_CHECK'),
        @('power_usb_unchanged',$false,'HOLD_STOCK_CHECK'),@('anomaly','YES','HOLD_STOCK_CHECK'),
        @('monitor',$badmon,'HOLD_MONITOR'),@('monitor',$nomon,'INCONCLUSIVE_NO_RESTART_OBSERVED'),
        @('final_stock_normal',$false,'HOLD_FINAL_BOOT'),@('final_fpga','18.15','HOLD_FINAL_BOOT'),
        @('final_usb_absent',$false,'HOLD_FINAL_BOOT')
    )
    foreach ($case in $cases) {
        $d=(Copy-Ordered $r);$d[$case[0]]=$case[1]
        $tests+=((Get-RehearsalStatus $d) -ceq $case[2])
    }
    $v=(Copy-Ordered $r);$v.monitor=$nomon;$v.visible_restart='YES'
    $tests+=((Get-RehearsalStatus $v) -ceq 'STOCK_RESTART_AND_BOOT_OBSERVED')
    # Exercise filesystem one-shot guard and report replacement on disposable temp path only.
    $temp=Join-Path ([IO.Path]::GetTempPath()) ('chromatic-r75b-test-'+[Guid]::NewGuid().ToString('N'))
    [void][IO.Directory]::CreateDirectory($temp)
    try {
        $lock=Join-Path $temp 'attempt.lock';$report=Join-Path $temp 'report.json'
        $tests+=(Reserve-Attempt $lock $report);$tests+=(-not (Reserve-Attempt $lock $report))
        Save-Report ([ordered]@{value=1}) $report
        Save-Report ([ordered]@{value=2}) $report
        $tests+=(((Get-Content -LiteralPath $report -Raw)|ConvertFrom-Json).value -eq 2)
    } finally { Remove-Item -LiteralPath $temp -Recurse -Force }
    # No device or programmer subprocesses in SelfTest.
    for ($i=0;$i -lt $tests.Count;$i++) {if (-not $tests[$i]) {throw "SELFTEST FAILED case $i"}}
    Write-Host "CHR-R75B SELFTEST PASS $($tests.Count)/$($tests.Count) (synthetic, zero device calls)"
}
if ($SelfTest) { Invoke-SelfTests; return }
Invoke-SelfTests

$dir=Join-Path ([Environment]::GetFolderPath('LocalApplicationData')) 'PixselStudios\ChromaticDiagnostics'
[void][IO.Directory]::CreateDirectory($dir)
$path=Join-Path $dir ('CHR-R75B-'+[DateTime]::UtcNow.ToString('yyyyMMdd-HHmmss')+'-'+[Guid]::NewGuid().ToString('N').Substring(0,8)+'.json')
$lock=Join-Path $dir 'CHR-R75B-one-shot.lock'
$r=[ordered]@{schema='pixsel.chromatic.stock-reload/1';tool='CHR-R75B';created_utc=[DateTime]::UtcNow.ToString('o');
    status='BLOCKED_BEFORE_RELOAD';stage='initial';exe_sha256=(Get-HashSafe $exe);archive_sha256=(Get-HashSafe $archive);
    baseline_fpga=$null;baseline_usb_absent=$false;owner_setup_confirmed=$false;consent=$false;attempt_reserved=$false;
    inventory_before=$null;scan=$null;monitor=$null;reload_attempted=$false;reload=$null;
    inventory_after=$null;same_inventory_after=$false;visible_restart='UNKNOWN';connected_stock_normal=$false;
    connected_fpga=$null;power_usb_unchanged=$false;anomaly='UNKNOWN';final_stock_normal=$false;final_fpga=$null;final_usb_absent=$false;
    firmware_file_supplied=$false;flash_write_requested=$false;flash_erase_requested=$false;cart_commands=$false;sd_sectors_read=0;
    custom_candidate_authorized=$false;blocked_stages=@('CHR-USB03','CHR-USB04','CHR-USB05','CHR-USB06','CHR-USB07','CHR-USB08')}
$job=$null
try {
    Write-Host 'CHR-R75B - STOCK CONFIGURATION RELOAD ONLY (ONE ATTEMPT)'
    Write-Host 'This is an active FPGA restart; not a passive scan. No bitstream file, flash write or erase requested.'
    Write-Host 'Never run the official updater or another programmer during this test.'
    Save-Report $r $path
    if ([IO.File]::Exists($lock)) {throw 'One-shot marker already exists; do not retry.'}
    if (-not (Test-Hashes)) {throw 'Pinned loader or package hash mismatch; do not install or change anything.'}
    $r.stage='unplugged_baseline'
    Write-Host 'Unplug USB, power off before removing cartridge. Use official rechargeable pack in normal condition.'
    Write-Host 'Power on normally with slot empty, USB unplugged, confirm normal stock operation.'
    $r.baseline_fpga=Read-StockVersion 'Enter stock FPGA version (18.14 expected; ENTER if unavailable)'
    $r.owner_setup_confirmed=((Read-Host 'Normal stock boot, empty slot, official healthy pack, all other FPGA tools closed? Type YES') -ceq 'YES')
    $r.baseline_usb_absent=(Test-Disconnected (Get-DeviceState))
    Save-Report $r $path
    if ($r.baseline_fpga -cne '18.14' -or -not $r.owner_setup_confirmed -or -not $r.baseline_usb_absent) {throw 'Baseline not confirmed.'}
    $r.stage='connected_gate'
    Write-Host 'Switch OFF, connect USB to PC, switch ON. Keep slot empty.'
    Write-Host 'Keep cable and power unchanged until told. Watch the Chromatic during the restart.'
    Write-Host 'If anything abnormal, stop; do not retry or use updater.'
    $r.consent=((Read-Host 'Type STOCK RELOAD ONLY to approve one detection preflight and one reload') -ceq 'STOCK RELOAD ONLY')
    if (-not $r.consent) {throw 'Consent not entered.'}
    $state=Get-DeviceState
    $r.inventory_before=Get-SanitizedState $state
    if (-not (Test-Connected $state) -or -not (Test-Hashes) -or -not (Test-NoOtherLoader)) {throw 'Connected gate failed.'}
    $r.attempt_reserved=Reserve-Attempt $lock $path
    if (-not $r.attempt_reserved) {throw 'One-shot reservation failed; no calls permitted.'}
    $r.stage='one_id_preflight';Save-Report $r $path
    if (-not (Test-SameState $state (Get-DeviceState)) -or -not (Test-Hashes) -or -not (Test-NoOtherLoader)) {throw 'Preflight gate changed.'}
    $r.scan=Invoke-BoundedProcess (New-LoaderStartInfo detect) 20000
    Save-Report $r $path
    if (-not (Test-ToolResult $r.scan)) {throw 'Detection preflight failed. No reload.'}
    $r.stage='monitor_arm';Save-Report $r $path
    $job=Start-StockMonitor $state
    $ready=$false;$arm=[Diagnostics.Stopwatch]::StartNew()
    while ($arm.ElapsedMilliseconds -lt 12000) {
        $pre=@(Receive-Job -Job $job -Keep -ErrorAction Stop)
        if ($pre.Count -gt 0) {
            $last=$pre[-1]
            if ($last.query_ok -and $last.stock_match -and $last.link_match) {$ready=$true;break}
            throw 'Monitor initial sample did not match.'
        }
        if ($job.State -ne 'Running' -and $job.State -ne 'NotStarted') {break}
        Start-Sleep -Milliseconds 150
    }
    if (-not $ready) {throw 'Monitor not ready. No reload.'}
    # Last gate: exact same Windows instance IDs, hashes, no competing loader.
    if (-not (Test-SameState $state (Get-DeviceState)) -or -not (Test-Hashes) -or -not (Test-NoOtherLoader)) {throw 'Final reload gate changed.'}
    if ($job.State -ne 'Running') {throw 'Monitor ended before dispatch.'}
    Write-Host 'WATCH THE CHROMATIC NOW. Requesting one stock reload; keep USB and power unchanged.'
    $r.stage='reload_dispatch';$r.reload_attempted=$true;Save-Report $r $path
    $r.reload=Invoke-BoundedProcess (New-LoaderStartInfo reload) 20000
    Save-Report $r $path
    if (-not (Test-ToolResult $r.reload)) {throw 'Reload tool result was not consistent; stop, no retry.'}
    Write-Host 'Waiting for USB monitoring window. Do not unplug or switch off yet.'
    $null=Wait-Job -Job $job -Timeout 40
    if ($job.State -ne 'Completed') {throw 'Monitor did not complete; result inconclusive.'}
    $sampleEnd=NowMs
    $samples=@(Receive-Job -Job $job -ErrorAction Stop)
    $r.monitor=Get-MonitorSummary $samples $r.reload.dispatch_ms $sampleEnd
    $r.stage='connected_observations'
    $after=Get-DeviceState
    $r.inventory_after=Get-SanitizedState $after
    $r.same_inventory_after=Test-SameState $state $after
    if (-not $r.same_inventory_after) {throw 'Expected stock USB inventory did not return.'}
    if ($r.monitor.unexpected_or_bad_sample -or -not $r.monitor.pre_sample_confirmed) {throw 'Monitoring anomaly or missing baseline.'}
    $r.visible_restart=Read-Host 'Did the Chromatic screen visibly restart and return WITHOUT touching cable or power? YES / NO / UNKNOWN'
    if ($r.visible_restart -cnotin @('YES','NO','UNKNOWN')) {$r.visible_restart='UNKNOWN'}
    $r.power_usb_unchanged=((Read-Host 'Was USB connected and power switch unchanged throughout reload and monitoring? Type YES') -ceq 'YES')
    $r.anomaly='UNKNOWN'
    $anomalyAnswer=Read-Host 'Any unexpected behaviour, abnormal heat, or issue? Type NO only if none'
    if ($anomalyAnswer -ceq 'NO') {$r.anomaly='NO'} elseif ($anomalyAnswer -ceq 'YES') {$r.anomaly='YES'}
    if ($r.anomaly -cne 'NO') {throw 'Owner did not confirm no anomalies.'}
    $r.connected_stock_normal=((Read-Host 'Is stock operation normal RIGHT NOW, before any power-cycle? Type YES') -ceq 'YES')
    $r.connected_fpga=Read-StockVersion 'Enter stock FPGA version RIGHT NOW (18.14 expected; ENTER if unavailable)'
    Save-Report $r $path
    if (-not $r.connected_stock_normal -or $r.connected_fpga -cne '18.14' -or -not $r.power_usb_unchanged) {throw 'Post-reload stock condition not confirmed; no retries.'}
    $r.stage='final_unplugged_boot'
    Write-Host 'Now switch OFF, disconnect USB, switch ON normally with empty slot.'
    $r.final_stock_normal=((Read-Host 'Normal stock boot after unplugged switch cycle? Type YES') -ceq 'YES')
    $r.final_fpga=Read-StockVersion 'Enter stock FPGA version again (18.14 expected; ENTER if unavailable)'
    $r.final_usb_absent=Test-Disconnected (Get-DeviceState)
    $r.status=Get-RehearsalStatus $r
    $r.stage='complete'
} catch {
    Write-Host ('STOP: '+$_.Exception.Message) -ForegroundColor Yellow
    $r.status='HOLD'
    # Preserve the first failing stage. Never retry and do not issue a recovery command.
    if ($r.reload_attempted -and $null -ne $r.reload -and -not $r.reload.termination_confirmed) {
        Write-Host 'Loader termination not confirmed. Do not run more tools. Report this result.' -ForegroundColor Yellow
    } else {
        Write-Host 'No further tool calls. If safe, switch OFF and unplug normally; if any fault, stop and report.' -ForegroundColor Yellow
    }
} finally {
    if ($null -ne $job) {
        if ($job.State -eq 'Running' -or $job.State -eq 'NotStarted') {Stop-Job -Job $job -ErrorAction SilentlyContinue}
        Remove-Job -Job $job -Force -ErrorAction SilentlyContinue
    }
    Save-Report $r $path
    Write-Host ('Result: '+$r.status)
    Write-Host ('Report: '+$path)
    Write-Host 'USB03-08 remain locked. No custom firmware or further attempt authorized.'
}
