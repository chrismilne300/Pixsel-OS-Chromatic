[CmdletBinding()]
param(
    [switch]$SelfTest,
    [string]$CompatFixtureDirectory,
    [string]$DiagnosticFixtureDirectory,
    [string]$SdcFixtureFile,
    [string]$StockRecoveryPath = (Join-Path $env:USERPROFILE 'Downloads\V18_14_14d4d7ba30da12477dd8f0af739b6e5ef7653805.fs'),
    [string]$CompilerPath = 'C:\Gowin\Gowin_V1.9.12.04_x64\IDE\bin\gw_sh.exe'
)
Set-StrictMode -Version 2
$ErrorActionPreference = 'Stop'
# No hardware discovery, programming or device calls. Identity-only source COMPILATION ONLY.
# R09/CHR-R77: build verified reference plus five exact audited HDL replacements and one pinned project USERCODE delta; never load.
$manifestPath = Join-Path $PSScriptRoot 'Build-Manifest-R04.json'
$expectedManifest = '47cff51e3448d5349a10b49faf3507b0827e75411a654d8c94617b34ff1e89bd'
function Get-BlobSha1([string]$Path) {
    $data = [IO.File]::ReadAllBytes($Path)
    $header = [Text.Encoding]::ASCII.GetBytes(('blob ' + $data.Length + [char]0))
    $combined = New-Object byte[] ($header.Length + $data.Length)
    [Array]::Copy($header, 0, $combined, 0, $header.Length)
    [Array]::Copy($data, 0, $combined, $header.Length, $data.Length)
    $sha = [Security.Cryptography.SHA1]::Create()
    try { return ([BitConverter]::ToString($sha.ComputeHash($combined))).Replace('-','').ToLowerInvariant() }
    finally { $sha.Dispose() }
}
function Get-ToolManifest {
    if ((Get-FileHash -LiteralPath $manifestPath -Algorithm SHA256).Hash.ToLowerInvariant() -cne $expectedManifest) {
        throw 'Manifest SHA256 mismatch.'
    }
    $m = Get-Content -LiteralPath $manifestPath -Raw | ConvertFrom-Json
    if ($m.schema -cne 'pixsel.chromatic.build-source/1' -or
        $m.part -cne 'GW5A-EV25UG256CC1/I0' -or $m.revision -cne 'A' -or
        $m.targets.stock.commit -cne 'a01aa375147943cbcd4a41f41585220d55e0c28a' -or
        $m.targets.fork_reference.commit -cne 'dced03649d4f5accd95847531180d1219d0ba937' -or
        @($m.targets.fork_reference.inputs).Count -ne 92 -or
        $m.targets.stock.enabled_count -ne 84 -or @($m.targets.stock.inputs).Count -ne 89 -or
        $m.targets.fork_reference.enabled_count -ne 87 -or
        $m.submodule.commit -cne '44f43d5797cf6e67480c156b47974d6f1ca9ce4a') { throw 'Unexpected manifest identity.' }
    return $m
}
function Assert-PinnedFile([string]$Root, $Entry) {
    # All paths originate from the SHA256-pinned static manifest.
    $p = [string]$Entry.path
    if ($p -notmatch '^[A-Za-z0-9_./+ -]+$' -or $p -match '(^|/)\.\.(/|$)' -or [IO.Path]::IsPathRooted($p)) {
        throw 'Unsafe manifest path.'
    }
    $f = Get-Item -LiteralPath (Join-Path $Root $p) -ErrorAction Stop
    if ($f.PSIsContainer -or ($f.Attributes -band [IO.FileAttributes]::ReparsePoint) -or
        $f.Length -ne [long]$Entry.size -or (Get-BlobSha1 $f.FullName) -cne $Entry.sha1) {
        throw ('Source pin mismatch: ' + $p)
    }
}
function Get-CompatText([string]$Text,[bool]$ReportingEnabled) {
    if ($ReportingEnabled) {throw 'Plain-text timing report enabled; refusing compatibility omission.'}
    $line = "    Generate_Plain_Text_Timing_Report gen_text_timing_rpt`n"
    if ([regex]::Matches($Text,[regex]::Escape($line)).Count -ne 1) {
        throw 'Expected exactly one reporting-option entry.'
    }
    return $Text.Replace($line,'')
}
function Assert-DisabledTimingReport([string]$ConfigText) {
    # Deliberately not ConvertFrom-Json: Windows PS 5.1 rejects the upstream
    # Show_All_Warnings/show_all_warnings case-distinct keys. This helper
    # is used only for the exact SHA256-pinned process config.
    $key = '(?m)^[\t ]*"Generate_Plain_Text_Timing_Report"[\t ]*:'
    $disabled = '(?m)^[\t ]*"Generate_Plain_Text_Timing_Report"[\t ]*:[\t ]*false[\t ]*,[\t ]*\r?$'
    if ([regex]::Matches($ConfigText,$key).Count -ne 1 -or
        [regex]::Matches($ConfigText,$disabled).Count -ne 1) {
        throw 'Expected one explicitly disabled case-sensitive plain-text timing report key.'
    }
}
function Apply-CompatOption([string]$ProjectDir) {
    $path=Join-Path $ProjectDir 'build_options.tcl'
    $configPath=Join-Path $ProjectDir 'impl/evt1_x2_process_config.json'
    $before=(Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($before -cne 'c877c984c2954c513c47e1a559824510a4b25dee1f6c41949039fb20224cb547') {
        throw 'Original build-options SHA256 mismatch.'
    }
    $configSha=(Get-FileHash -LiteralPath $configPath -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($configSha -cne '5fa33fabe888d640fc64a073d006661e8476791148914148fab9cbf28c127406') {
        throw 'Original process-config SHA256 mismatch.'
    }
    Assert-DisabledTimingReport ([IO.File]::ReadAllText($configPath))
    $new=Get-CompatText ([IO.File]::ReadAllText($path)) $false
    [IO.File]::WriteAllText($path,$new,(New-Object System.Text.UTF8Encoding($false)))
    $after=(Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($after -cne 'fd56d408cfe297421954de6ebda4b192c0939d85af09c432d95294f0a3df8a43') {throw 'Patched build-options SHA256 mismatch.'}
    return [ordered]@{option='gen_text_timing_rpt';requested_value=0;change='omit explicitly disabled unsupported formatting option';original_sha256=$before;patched_sha256=$after;process_config_sha256=$configSha}
}
function Run-Captured([string]$Exe, [string[]]$Arguments, [string]$WorkingDir, [string]$LogStem) {
    # All argument tokens are static and contain no spaces or shell metacharacters.
    foreach ($a in $Arguments) {
        if ($a -notmatch '^[A-Za-z0-9_./:=+@-]+$') {throw 'Unexpected process argument.'}
    }
    $stdout = $LogStem + '.stdout.log'
    $stderr = $LogStem + '.stderr.log'
    $process = Start-Process -FilePath $Exe -ArgumentList $Arguments -WorkingDirectory $WorkingDir `
        -NoNewWindow -RedirectStandardOutput $stdout -RedirectStandardError $stderr -PassThru -Wait
    return [int]$process.ExitCode
}
function Invoke-GitChecked([string[]]$Arguments, [string]$Directory, [string]$Label) {
    $stem = Join-Path $runDir $Label
    $rc = Run-Captured $git $Arguments $Directory $stem
    if ($rc -ne 0) { throw ('Git command failed: ' + $Label + ' exit ' + $rc) }
    return (Get-Content -LiteralPath ($stem + '.stdout.log') -Raw)
}
function Assert-GitCheckout([string]$Directory,[string]$Expected,[string]$Prefix) {
    $actual = [string](Invoke-GitChecked @('rev-parse','HEAD') $Directory ($Prefix+'-head'))
    if ($actual.Trim() -cne $Expected) {throw ('Unexpected commit: ' + $Prefix)}
    $status = [string](Invoke-GitChecked @('status','--porcelain','--untracked-files=all','--ignore-submodules=none') $Directory ($Prefix+'-status'))
    if (-not [string]::IsNullOrWhiteSpace($status)) {throw ('Checkout not clean: ' + $Prefix)}
}
$deltaManifestPath=Join-Path $PSScriptRoot 'Diagnostic-Delta-R09.json'
$expectedDeltaManifest='b54d0c97df75dba2d65035e3fc5adef86f658ce746a93415fc4972fae43fbe71'
function Get-IdentityManifest {
    if ((Get-FileHash -LiteralPath $deltaManifestPath -Algorithm SHA256).Hash.ToLowerInvariant() -cne $expectedDeltaManifest) {throw 'Identity manifest SHA256 mismatch.'}
    $d=Get-Content -LiteralPath $deltaManifestPath -Raw | ConvertFrom-Json
    if ($d.schema -cne 'pixsel.chromatic.identity-source-delta/1' -or $d.checkpoint -cne 'CHR-R76' -or $d.identity -cne 'PIXSEL-R76-ID' -or $d.source_commit -cne 'dced03649d4f5accd95847531180d1219d0ba937' -or @($d.source_deltas).Count -ne 6) {throw 'Identity manifest mismatch.'}
    return $d
}
function Assert-ExactIdentityFile([string]$Path,[long]$Size,[string]$Sha256,[string]$Blob) {
    $f=Get-Item -LiteralPath $Path -ErrorAction Stop
    if ($f.PSIsContainer -or ($f.Attributes -band [IO.FileAttributes]::ReparsePoint) -or $f.Length -ne $Size -or
         (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant() -cne $Sha256 -or (Get-BlobSha1 $Path) -cne $Blob) {throw 'Identity source or payload byte pin mismatch.'}
}
function Apply-IdentityDelta([string]$Root,$Delta) {
    # All file names come from the SHA256-pinned manifest. Check ALL originals
    # and ALL replacement bytes before editing the fresh, disposable source tree.
    foreach($entry in $Delta.source_deltas) {
        $dest=Join-Path $Root $entry.path
        $payload=Join-Path $PSScriptRoot $entry.payload
        Assert-ExactIdentityFile $dest $entry.original_size $entry.original_sha256 $entry.original_git_blob
        Assert-ExactIdentityFile $payload $entry.patched_size $entry.patched_sha256 $entry.patched_git_blob
    }
    foreach($entry in $Delta.source_deltas) {
        $dest=Join-Path $Root $entry.path
        $payload=Join-Path $PSScriptRoot $entry.payload
        [IO.File]::WriteAllBytes($dest,[IO.File]::ReadAllBytes($payload))
        Assert-ExactIdentityFile $dest $entry.patched_size $entry.patched_sha256 $entry.patched_git_blob
    }
}

function Apply-IsolatedSdc([string]$Root) {
    # Only after the exact R67 isolation top is present. Native cartridge
    # read data is permanently tied to zero and the old capture registers
    # are removed by synthesis (R67 owner TA2003, original SDC lines 51-52).
    Assert-ExactIdentityFile (Join-Path $Root 'esp32t/src/top.v') 27907 '534ca84fe50a972b2ce0604129d868aaac1abdaf4a3690c8f9e74b22833c542d' 'faddcf83300c0726dd0acd3ea5a5c377b3bf1692'
    $path=Join-Path $Root 'esp32t/src/board/evt1_x2/evt1_x2.sdc'
    $before='de50cb7b21b92c311114652b35b96d636d1c59ff41c02dde9a189d66a6216f8a'
    $after='6ed9579d50452635cd4f19c023294e639fd08ce9cb0ccad55a5007403b35b384'
    Assert-ExactIdentityFile $path 5434 $before '66a8415cb6226958e4d9f22a5294b1090c0f7972'
    $setup='set_multicycle_path -setup -start -from [get_regs {u_emu_system_top/u_cart/CART_DIN_r1_*}] -to [get_regs {u_emu_system_top/u_gb/cpu/* u_emu_system_top/u_gb/cpu/u0/* u_emu_system_top/u_gb/cpu/u0/Regs/*}] 2'+"`n"
    $hold='set_multicycle_path -hold -start -from [get_regs {u_emu_system_top/u_cart/CART_DIN_r1_*}] -to [get_regs {u_emu_system_top/u_gb/cpu/* u_emu_system_top/u_gb/cpu/u0/* u_emu_system_top/u_gb/cpu/u0/Regs/*}] 1'+"`n"
    # Literal PowerShell LF, not a regular expression. No other text modified.
    $s=[IO.File]::ReadAllText($path)
    foreach($line in @($setup,$hold)) {
        if ([regex]::Matches($s,[regex]::Escape($line)).Count -ne 1) {throw 'Expected exactly one obsolete exception line.'}
    }
    $new=$s.Replace($setup,'').Replace($hold,'')
    $bytes=(New-Object System.Text.UTF8Encoding($false)).GetBytes($new)
    $sha=[Security.Cryptography.SHA256]::Create()
    try {$newSha=([BitConverter]::ToString($sha.ComputeHash($bytes))).Replace('-','').ToLowerInvariant()}
    finally {$sha.Dispose()}
    if ($newSha -cne $after -or $bytes.Length -ne 5025) {throw 'Exact two-line SDC delta mismatch; no write.'}
    [IO.File]::WriteAllBytes($path,$bytes)
    Assert-ExactIdentityFile $path 5025 $after '5c680f5e4d4588da09de56479ee6683016093302'
    return [ordered]@{path='esp32t/src/board/evt1_x2/evt1_x2.sdc';original_git_blob='66a8415cb6226958e4d9f22a5294b1090c0f7972';original_sha256=$before;patched_git_blob='5c680f5e4d4588da09de56479ee6683016093302';patched_sha256=$after;removed_original_lines=@(51,52);reason='obsolete cartridge-data multicycle exceptions; isolated CART_D_IN constant; R06 owner TA2003';other_constraints_unchanged=$true}
}

$m = Get-ToolManifest
$d = Get-IdentityManifest
if ($SelfTest) {
    $tmp = Join-Path ([IO.Path]::GetTempPath()) ('pixsel-r04-test-' + [Guid]::NewGuid().ToString('N'))
    [void][IO.Directory]::CreateDirectory($tmp)
    try {
        [IO.File]::WriteAllBytes((Join-Path $tmp 'sample'),[Text.Encoding]::ASCII.GetBytes("hello"))
        $fixture = [pscustomobject]@{path='sample';size=5;sha1='b6fc4c620b67d95f953a5c1c1230aaab5db5a1b0'}
        Assert-PinnedFile $tmp $fixture
        $bad = [pscustomobject]@{path='sample';size=5;sha1=('0'*40)}
        $rejected = $false
        try { Assert-PinnedFile $tmp $bad } catch {$rejected=$true}
        if (-not $rejected) {throw 'Changed hash accepted.'}
        $bad.path = '../sample'
        $rejected = $false
        try { Assert-PinnedFile $tmp $bad } catch {$rejected=$true}
        if (-not $rejected) {throw 'Traversal accepted.'}
        Write-Host 'R04 manifest and source-pin self-test PASS (3 checks; no compiler or hardware).'
        $line="    Generate_Plain_Text_Timing_Report gen_text_timing_rpt`n"
        $sample="before`n"+$line+"after`n"
        if ((Get-CompatText $sample $false) -cne "before`nafter`n") {throw 'Compatibility delta mismatch.'}
        foreach($case in @(
            [pscustomobject]@{text=$sample;enabled=$true},
            [pscustomobject]@{text='missing';enabled=$false},
            [pscustomobject]@{text=($line+$line);enabled=$false}
        )) {
            $rejected=$false
            try { [void](Get-CompatText $case.text $case.enabled) } catch {$rejected=$true}
            if (-not $rejected) {throw 'Invalid compatibility case accepted.'}
        }
        Write-Host 'R04A narrow compatibility self-test PASS 4/4 (synthetic; no compiler or hardware).' 
        $disabledLine='    "Generate_Plain_Text_Timing_Report": false,'
        $exact="{`n"+$disabledLine+"`n"+'    "Show_All_Warnings": false,'+"`n"+'    "show_all_warnings": false'+"`n}"
        Assert-DisabledTimingReport $exact
        foreach($badConfig in @(
            ($exact.Replace($disabledLine,'    "Generate_Plain_Text_Timing_Report": true,')),
            ($exact.Replace($disabledLine,'    "generate_plain_text_timing_report": false,')),
            ($exact.Replace($disabledLine,($disabledLine+"`n"+$disabledLine))),
            ($exact.Replace($disabledLine,'    "Generate_Plain_Text_Timing_Report": "false",'))
        )) {
            $rejected=$false
            try { Assert-DisabledTimingReport $badConfig } catch {$rejected=$true}
            if (-not $rejected) {throw 'Invalid process config accepted.'}
        }
        Write-Host 'R04B case-distinct JSON regression PASS 5/5 (synthetic; no compiler or hardware).'
        if ($CompatFixtureDirectory) {
            $fixtureDir=Join-Path $tmp 'actual-pins'
            [void][IO.Directory]::CreateDirectory((Join-Path $fixtureDir 'impl'))
            Copy-Item -LiteralPath (Join-Path $CompatFixtureDirectory 'build_options.tcl') -Destination $fixtureDir
            Copy-Item -LiteralPath (Join-Path $CompatFixtureDirectory 'impl/evt1_x2_process_config.json') -Destination (Join-Path $fixtureDir 'impl')
            $delta=Apply-CompatOption $fixtureDir
            if ($delta.patched_sha256 -cne 'fd56d408cfe297421954de6ebda4b192c0939d85af09c432d95294f0a3df8a43') {throw 'Production compatibility path failed.'}
            Write-Host 'R04B actual pinned process-config and Tcl patch PASS 1/1 (no compiler or hardware).'
        }
        if ($DiagnosticFixtureDirectory) {
            $patchRoot=Join-Path $tmp 'source'
            foreach($e in $d.source_deltas) {
                $dest=Join-Path $patchRoot $e.path
                [void][IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($dest))
                Copy-Item -LiteralPath (Join-Path $DiagnosticFixtureDirectory $e.path) -Destination $dest
            }
            # Tamper the last original; ensure no earlier write is made.
            $last=$d.source_deltas[5]
            [IO.File]::AppendAllText((Join-Path $patchRoot $last.path),'tampered')
            $rejected=$false
            try {Apply-IdentityDelta $patchRoot $d} catch {$rejected=$true}
            if (-not $rejected) {throw 'Tampered original accepted.'}
            $first=$d.source_deltas[0]
            Assert-ExactIdentityFile (Join-Path $patchRoot $first.path) $first.original_size $first.original_sha256 $first.original_git_blob
            Copy-Item -LiteralPath (Join-Path $DiagnosticFixtureDirectory $last.path) -Destination (Join-Path $patchRoot $last.path) -Force
            Apply-IdentityDelta $patchRoot $d
            foreach($e in $d.source_deltas) {
                Assert-ExactIdentityFile (Join-Path $patchRoot $e.path) $e.patched_size $e.patched_sha256 $e.patched_git_blob
            }
            $rejected=$false
            try {Apply-IdentityDelta $patchRoot $d} catch {$rejected=$true}
            if (-not $rejected) {throw 'Double patch accepted.'}
            Write-Host 'R09 actual identity source delta PASS 8/8 (6 exact replacements, tamper rejection, double patch rejection; no compiler or hardware).'
            if ($SdcFixtureFile) {
                $sdc=Join-Path $patchRoot 'esp32t/src/board/evt1_x2/evt1_x2.sdc'
                [void][IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($sdc))
                Copy-Item -LiteralPath $SdcFixtureFile -Destination $sdc
                # The exception must remain in any stock or non-isolated source.
                Copy-Item -LiteralPath (Join-Path $DiagnosticFixtureDirectory $first.path) -Destination (Join-Path $patchRoot $first.path) -Force
                $rejected=$false
                try {[void](Apply-IsolatedSdc $patchRoot)} catch {$rejected=$true}
                if (-not $rejected) {throw 'Non-isolated source admitted SDC removal.'}
                Assert-ExactIdentityFile $sdc 5434 'de50cb7b21b92c311114652b35b96d636d1c59ff41c02dde9a189d66a6216f8a' '66a8415cb6226958e4d9f22a5294b1090c0f7972'
                Copy-Item -LiteralPath (Join-Path $PSScriptRoot $first.payload) -Destination (Join-Path $patchRoot $first.path) -Force
                [IO.File]::AppendAllText($sdc,'tampered')
                $rejected=$false
                try {[void](Apply-IsolatedSdc $patchRoot)} catch {$rejected=$true}
                if (-not $rejected) {throw 'Tampered SDC accepted.'}
                Copy-Item -LiteralPath $SdcFixtureFile -Destination $sdc -Force
                $sd=Apply-IsolatedSdc $patchRoot
                if ($sd.patched_sha256 -cne '6ed9579d50452635cd4f19c023294e639fd08ce9cb0ccad55a5007403b35b384') {throw 'Incorrect SDC delta.'}
                $rejected=$false
                try {[void](Apply-IsolatedSdc $patchRoot)} catch {$rejected=$true}
                if (-not $rejected) {throw 'Double SDC patch accepted.'}
                Write-Host 'R09 actual SDC exception removal PASS 4/4 (exact delta, stock rejection, tamper rejection, double-patch rejection; no compiler or hardware).'
            }
        }
    } finally { Remove-Item -LiteralPath $tmp -Recurse -Force }
    return
}
if ($CompatFixtureDirectory -or $DiagnosticFixtureDirectory -or $SdcFixtureFile) {throw 'Fixture directory allowed only during SelfTest.'}
Write-Host 'CHR-R77 / DIAGNOSTICS R09 - ISOLATED IDENTITY COMPILATION ONLY'
Write-Host 'Keep the Chromatic physically disconnected. This downloads pinned public source and invokes the compiler, NOT a programmer.'
Write-Host 'Research identity-only candidate. Timing, pin mapping, recovery and electrical behavior are unqualified. Do not load any generated file.'
if ((Read-Host 'Type DISCONNECTED BUILD R76 to proceed') -cne 'DISCONNECTED BUILD R76') { Write-Host 'Cancelled.'; return }
$runDir = Join-Path ([Environment]::GetFolderPath('LocalApplicationData')) ('PixselStudios\ChromaticDiagnostics\R09-' + [DateTime]::UtcNow.ToString('yyyyMMdd-HHmmss') + '-' + [Guid]::NewGuid().ToString('N').Substring(0,8))
[void][IO.Directory]::CreateDirectory($runDir)
$report = [ordered]@{
    schema='pixsel.chromatic.gowin-build/1';tool='CHR-R77';mode='R76_STOCK_PAD_RESET_HARDENED_COMPILE_ONLY';
    created_utc=[DateTime]::UtcNow.ToString('o'); target_part=$m.part; target_revision=$m.revision;
    source_commit=$m.targets.fork_reference.commit; submodule_commit=$m.submodule.commit;
    manifest_sha256=$expectedManifest; diagnostic_manifest_sha256=$expectedDeltaManifest; candidate_identity=$d.identity; diagnostic_source_delta=@(); isolated_sdc_delta=$null; status='BLOCKED'; stage='stock_recovery_asset'; stock_recovery_asset=$null;
    compiler_version=$null; compiler_file_version=$null; compiler_sha256=$null; compatibility_delta=$null; expected_usercode=$null; security_requested=$false; crc_requested=$false;
    source_verified=$false; pinned_inputs_verified=0; compilation_attempted=$false;
    compile_exit_code=$null; output_warning_lines=0; output_error_lines=0; artifacts=@();
    timing_reviewed=$false; pin_map_reviewed=$false; diagnostic_candidate_qualified=$false;
    firmware_loaded=$false; device_calls=0; cart_commands=$false; sd_sectors_read=0;
    blocked_stages=@('CHR-USB03','CHR-USB04','CHR-USB05','CHR-USB06','CHR-USB07','CHR-USB08')
}
$originalPrompt=$env:GIT_TERMINAL_PROMPT
try {
    $stockFile=Get-Item -LiteralPath $StockRecoveryPath -ErrorAction Stop
    if ($stockFile.PSIsContainer -or ($stockFile.Attributes -band [IO.FileAttributes]::ReparsePoint) -or $stockFile.Length -ne 7465794) {throw 'Official v18.14 recovery asset missing or wrong size.'}
    $stockSha=(Get-FileHash -LiteralPath $stockFile.FullName -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($stockSha -cne '3e37ee1f3b3aa8bce2075f6e8217053023114ce21c46492c65269577f0277fde') {throw 'Official v18.14 recovery asset SHA256 mismatch.'}
    $report.stock_recovery_asset=[ordered]@{name=$stockFile.Name;size_bytes=$stockFile.Length;sha256=$stockSha;release='v18.14';verification='LOCAL_FILE_MATCHES_RELEASE_METADATA_ONLY';installed_flash_equivalence=$false}
    Write-Host 'Official stock recovery file matches released size/SHA256; no device action.'
    $report.stage='compiler_inventory'
    $f = Get-Item -LiteralPath $CompilerPath
    if ($f.PSIsContainer -or $f.Name -ine 'gw_sh.exe') {throw 'Exact Gowin compiler executable required.'}
    if ($f.FullName -ine 'C:\Gowin\Gowin_V1.9.12.04_x64\IDE\bin\gw_sh.exe') {
        throw 'Only the owner-confirmed 1.9.12.04 path is admitted in R06.'
    }
    $report.compiler_version=[string]$f.VersionInfo.ProductVersion
    $report.compiler_file_version=[string]$f.VersionInfo.FileVersion
    $report.compiler_sha256=(Get-FileHash -LiteralPath $f.FullName -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($report.compiler_sha256 -cne '585c12968550a960d1021287742672ff9d6bbeaee5623f6811dfc1f907a4af41') {throw 'Compiler hash differs from the qualified R04B baseline; no compatibility patch.'}
    # Do not read license contents or claim license readiness before synthesis.
    $report.stage='git_inventory'
    $git=(Get-Command git.exe -CommandType Application -ErrorAction Stop | Select-Object -First 1).Source
    $env:GIT_TERMINAL_PROMPT='0'
    $report.stage='clone'
    Write-Host '1/5 Downloading pinned FlashGBX reference source (Internet needed).'
    [void](Invoke-GitChecked @('-c','core.autocrlf=false','clone','--no-checkout','--',$m.targets.fork_reference.url,'source') $runDir 'git-clone')
    $root=Join-Path $runDir 'source'
    [void](Invoke-GitChecked @('config','--local','core.autocrlf','false') $root 'git-autocrlf')
    [void](Invoke-GitChecked @('checkout','--detach',$m.targets.fork_reference.commit) $root 'git-checkout')
    Assert-PinnedFile $root $m.targets.fork_reference.inputs[0]
    $report.stage='submodule'
    Write-Host '2/5 Obtaining exact MiSTer submodule.'
    [void](Invoke-GitChecked @('-c','core.autocrlf=false','submodule','update','--init','--','esp32t/src/Gameboy_MiSTer') $root 'git-submodule')
    Assert-GitCheckout $root $m.targets.fork_reference.commit 'root'
    Assert-GitCheckout (Join-Path $root $m.submodule.path) $m.submodule.commit 'mister'
    $report.stage='source_pins'
    Write-Host '3/5 Verifying all 92 project/constraint/source inputs byte-for-byte.'
    foreach($entry in $m.targets.fork_reference.inputs) { Assert-PinnedFile $root $entry; $report.pinned_inputs_verified++ }
    $report.source_verified=$true
    $projectDir = Join-Path $root 'esp32t'
    $pnr = Join-Path $projectDir 'impl\pnr'
    foreach($name in @('evt1_x2.fs','evt1_x2.bin')) {
        if (Test-Path -LiteralPath (Join-Path $pnr $name)) {throw 'Pre-existing build artifact; refusing ambiguous output.'}
    }
    $report.stage='compatibility_delta'
    $report.compatibility_delta=Apply-CompatOption $projectDir
    Write-Host 'Applied exact disabled reporting-option compatibility delta.'
    $report.stage='identity_delta'
    Write-Host '4/5 Applying 5 exact HDL replacements and 1 project USERCODE delta (security and CRC unchanged).'
    Apply-IdentityDelta $root $d
    $report.diagnostic_source_delta=@($d.source_deltas)
    $cfg=[IO.File]::ReadAllText((Join-Path $root 'esp32t/impl/evt1_x2_process_config.json'))
    if ($cfg -cnotmatch '(?m)^    "SECURITY_BIT": true,$' -or
        $cfg -cnotmatch '(?m)^    "CRC_CHECK": true,$' -or
        $cfg -cnotmatch '(?m)^    "USERCODE": "50585276",$') {throw 'Unexpected configuration options.'}
    $report.expected_usercode='50585276';$report.security_requested=$true;$report.crc_requested=$true
    $report.stage='isolated_sdc_delta'
    $report.isolated_sdc_delta=Apply-IsolatedSdc $root
    Write-Host 'Removed exactly two obsolete cartridge-input multicycle exceptions; all other timing constraints unchanged.'
    $changed=[string](Invoke-GitChecked @('diff','--name-only','--') $root 'diagnostic-diff')
    $actual=@($changed -split '\r?\n' | Where-Object {$_} | Sort-Object)
    $expected=@(@('esp32t/build_options.tcl','esp32t/src/board/evt1_x2/evt1_x2.sdc')+@($d.source_deltas | ForEach-Object {$_.path}) | Sort-Object)
    if (($actual -join '|') -cne ($expected -join '|')) {throw 'Unexpected source diff paths.'}
    $report.stage='compile'
    Write-Host '5/5 Starting Gowin identity-only synthesis and place-and-route. Allow 5-15 minutes or longer.' 
    Write-Host ('Local stdout log: '+(Join-Path $runDir 'gowin.stdout.log'))
    $report.compilation_attempted=$true
    $report.compile_exit_code=Run-Captured $f.FullName @('build.tcl') $projectDir (Join-Path $runDir 'gowin')
    $report.stage='artifact_inventory'
    # No parsing of raw user paths or licence strings into shareable JSON.
    $logFiles=@(Join-Path $runDir 'gowin.stdout.log'; Join-Path $runDir 'gowin.stderr.log')
    foreach($log in $logFiles) {
        $report.output_warning_lines+=@(Select-String -LiteralPath $log -Pattern '\bWARN(?:ING)?\b' -ErrorAction SilentlyContinue).Count
        $report.output_error_lines+=@(Select-String -LiteralPath $log -Pattern '\bERROR\b|\bFATAL\b|child process exited abnormally|unknown option|while executing' -ErrorAction SilentlyContinue).Count
    }
    foreach($name in @('evt1_x2.fs','evt1_x2.bin')) {
        $output=Join-Path $pnr $name
        if (Test-Path -LiteralPath $output -PathType Leaf) {
            $info=Get-Item -LiteralPath $output
            $report.artifacts += [ordered]@{name=$name;size_bytes=$info.Length;sha256=(Get-FileHash -LiteralPath $output -Algorithm SHA256).Hash.ToLowerInvariant()}
        }
    }
    if ($report.compile_exit_code -eq 0 -and @($report.artifacts).Count -eq 2 -and
        @($report.artifacts | Where-Object {$_.size_bytes -le 0}).Count -eq 0 -and $report.output_error_lines -eq 0) {
        $report.status='IDENTITY_OUTPUT_PRESENT_REVIEW_REQUIRED'
    } else { $report.status='BUILD_FAILED_OR_INCOMPLETE' }
    $report.stage='complete'
} catch {
    $report.status='BLOCKED'
    [IO.File]::WriteAllText((Join-Path $runDir 'local-error.txt'),[string]$_)
    Write-Warning ('Stopped at '+$report.stage+'. Local error saved; no retry.')
} finally {
    $env:GIT_TERMINAL_PROMPT=$originalPrompt
    $json=$report | ConvertTo-Json -Depth 8
    $reportPath=Join-Path $runDir 'CHR-R77-build-report.json'
    [IO.File]::WriteAllText($reportPath,$json,(New-Object System.Text.UTF8Encoding($false)))
    Write-Host $json
    Write-Host ('Report: '+$reportPath)
    Write-Host 'Share this JSON only for now. Raw logs stay local unless specifically requested and reviewed for private information.'
    Write-Host 'Keep Chromatic disconnected. No output is deployment-qualified.'
}
