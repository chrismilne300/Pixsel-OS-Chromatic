# Pure FAT32 geometry & exact file compare. No disk/device access.
# Windows PowerShell 5.1. One primary MBR FAT32 partition; 512-byte sectors.
function Read-LocalSector([string]$Path) {
    if ([string]::IsNullOrWhiteSpace($Path)) {throw 'Missing filename'}
    $Path=$Path.Trim('"')
    # Absolute DOS regular file path only; reject UNC / device paths / ADS.
    if ($Path -notmatch '^[A-Za-z]:\\[^:]+$' -or $Path -match '[*?\[\]]') {throw 'Only a local absolute filename is allowed'}
    # PC system drive only. Copy references here before running; do not open SD files directly.
    $Path=[IO.Path]::GetFullPath($Path)
    $drive=[IO.Path]::GetPathRoot($Path)
    $systemDrive=[IO.Path]::GetPathRoot($env:WINDIR)
    if ($drive -ine $systemDrive -or ([IO.DriveInfo]::new($drive)).DriveType -ne [IO.DriveType]::Fixed) {throw 'Copy sector files onto the PC system drive first'}
    $parent=[IO.Path]::GetDirectoryName($Path)
    while ($parent) {
        $ancestor=Get-Item -LiteralPath $parent -Force
        if (-not $ancestor.PSIsContainer -or ($ancestor.Attributes -band [IO.FileAttributes]::ReparsePoint)) {throw 'Reparse directory not allowed'}
        if ($parent -ieq $drive) {break}
        $parent=[IO.Path]::GetDirectoryName($parent)
    }
    $item=Get-Item -LiteralPath $Path -Force
    if ($item.PSIsContainer -or $item.PSProvider.Name -ne 'FileSystem' -or ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)) {throw 'Not a regular non-reparse file'}
    if ($item.Length -ne 512) {throw 'File must contain exactly 512 bytes'}
    $s=[IO.File]::Open($item.FullName,[IO.FileMode]::Open,[IO.FileAccess]::Read,[IO.FileShare]::Read)
    try {
        if ($s.Length -ne 512) {throw 'File length changed'}
        [byte[]]$b=New-Object byte[] 512
        $p=0
        while ($p -lt 512) {
            $n=$s.Read($b,$p,512-$p)
            if ($n -eq 0) {throw 'Short file read'}
            $p+=$n
        }
        return ,$b
    } finally {$s.Dispose()}
}
function Get-LE16([byte[]]$B,[int]$O) {
    if ($O -lt 0 -or $O+2 -gt $B.Length) {throw 'Bad field offset'}
    return [uint32]($B[$O]+256*[uint32]$B[$O+1])
}
function Get-LE32([byte[]]$B,[int]$O) {
    if ($O -lt 0 -or $O+4 -gt $B.Length) {throw 'Bad field offset'}
    return [uint64]($B[$O]+256*[uint64]$B[$O+1]+65536*[uint64]$B[$O+2]+16777216*[uint64]$B[$O+3])
}
function Test-SectorSignature([byte[]]$B) {
    return ($B.Length -eq 512 -and $B[510] -eq 0x55 -and $B[511] -eq 0xAA)
}
function Get-Fat32Geometry([byte[]]$M,[byte[]]$V) {
    if (-not (Test-SectorSignature $M) -or -not (Test-SectorSignature $V)) {throw 'Bad MBR/VBR signature'}
    $part=@()
    foreach ($i in 0..3) {
        $o=446+16*$i
        if ($M[$o+4] -ne 0) {
            if ($M[$o] -notin @(0,0x80) -or $M[$o+4] -notin @(0x0B,0x0C)) {throw 'Unsupported partition table'}
            $part+= $o
        }
    }
    if ($part.Count -ne 1) {throw 'Expected exactly one primary FAT32 partition'}
    $base=Get-LE32 $M ($part[0]+8)
    $length=Get-LE32 $M ($part[0]+12)
    if ($base -eq 0 -or $length -eq 0 -or ($base+$length) -gt 4294967296L) {throw 'Invalid MBR range'}
    if ($V[0] -notin @(0xEB,0xE9)) {throw 'Bad VBR jump'}
    $bps=Get-LE16 $V 11
    $spc=[uint64]$V[13]
    $reserved=Get-LE16 $V 14
    $fats=[uint64]$V[16]
    $total=Get-LE32 $V 32
    $fatSize=Get-LE32 $V 36
    $root=Get-LE32 $V 44
    if ($bps -ne 512 -or $spc -notin @(1,2,4,8,16,32,64,128) -or $reserved -eq 0 -or $fats -notin @(1,2)) {throw 'Unsupported FAT32 BPB'}
    if ((Get-LE16 $V 17) -ne 0 -or (Get-LE16 $V 19) -ne 0 -or (Get-LE16 $V 22) -ne 0 -or (Get-LE16 $V 42) -ne 0) {throw 'Not standard FAT32 BPB'}
    if ((Get-LE32 $V 28) -ne $base -or $total -eq 0 -or $total -gt $length -or $fatSize -eq 0) {throw 'BPB disagrees with MBR'}
    [uint64]$metadata=$reserved+$fats*$fatSize
    if ($metadata -ge $total) {throw 'Invalid FAT region'}
    [uint64]$clusters=[Math]::Floor(($total-$metadata)/$spc)
    if ($clusters -lt 65525 -or $clusters -gt 268435438 -or (128*$fatSize) -lt ($clusters+2)) {throw 'Invalid FAT32 cluster capacity'}
    if ($root -lt 2 -or $root -gt ($clusters+1)) {throw 'Invalid root cluster'}
    [uint64]$rootLba=$base+$metadata+($root-2)*$spc
    if ($rootLba -ge $base+$total) {throw 'Root outside partition'}
    return [ordered]@{partition_lba=$base;partition_sectors=$length;volume_sectors=$total;bytes_per_sector=$bps;sectors_per_cluster=$spc;fat_lba=$base+$reserved;fat_sectors=$fatSize;fat_count=$fats;root_cluster=$root;root_lba=$rootLba;cluster_count=$clusters}
}
function Get-SectorHash([byte[]]$B) {
    if ($B.Length -ne 512) {throw 'Sector length not 512 bytes'}
    $sha=[Security.Cryptography.SHA256]::Create()
    try {return ([BitConverter]::ToString($sha.ComputeHash($B))).Replace('-','').ToLowerInvariant()} finally {$sha.Dispose()}
}
function Compare-Sector($G,[byte[]]$M,[byte[]]$V,[byte[]]$R,[uint32]$Lba,[byte[]]$C) {
    if ($Lba -eq 0) {$ref=$M}
    elseif ($Lba -eq $G.partition_lba) {$ref=$V}
    elseif ($Lba -eq $G.root_lba) {$ref=$R}
    else {throw 'No supplied reference for requested LBA'}
    $hs=Get-SectorHash $ref
    $hc=Get-SectorHash $C
    $diff=0
    for ($i=0;$i -lt 512;$i++) {if ($ref[$i] -ne $C[$i]) {$diff++}}
    $status='FILE_MISMATCH'
    if ($diff -eq 0 -and $hs -ceq $hc) {$status='FILE_MATCH'}
    return [ordered]@{status=$status;lba=$Lba;bytes_compared=512;bytes_different=$diff;reference_sha256=$hs;candidate_sha256=$hc}
}
function Set-LE32([byte[]]$B,[int]$O,[uint32]$V) {
    for ($i=0;$i -lt 4;$i++) {$B[$O+$i]=[byte](($V -shr (8*$i)) -band 255)}
}
function Assert-Throws([scriptblock]$B) {
    try {$null=& $B;return $false} catch {return $true}
}
function Invoke-SectorTests {
    # Deliberately fabricated buffers; not real hardware evidence.
    [byte[]]$m=New-Object byte[] 512
    [byte[]]$v=New-Object byte[] 512
    [byte[]]$r=New-Object byte[] 512
    $m[510]=0x55;$m[511]=0xAA;$m[450]=0x0C
    Set-LE32 $m 454 64;Set-LE32 $m 458 1500000
    $v[0]=0xEB;$v[12]=2;$v[13]=8;$v[14]=32;$v[16]=2
    $v[510]=0x55;$v[511]=0xAA
    Set-LE32 $v 28 64;Set-LE32 $v 32 1500000;Set-LE32 $v 36 1500;Set-LE32 $v 44 2
    $g=Get-Fat32Geometry $m $v
    $bad=[byte[]]$v.Clone();$bad[510]=0
    $small=[byte[]]$v.Clone();Set-LE32 $small 36 8
    $wrong=[byte[]]$v.Clone();Set-LE32 $wrong 28 128
    $out=[byte[]]$v.Clone();Set-LE32 $out 44 250000
    $other=[byte[]]$m.Clone();$other[466]=0x0C
    $diff=[byte[]]$r.Clone();$diff[120]=1
    $checks=@(
        ($g.partition_lba -eq 64)
        ($g.fat_lba -eq 96)
        ($g.root_lba -eq 3096)
        ($g.cluster_count -eq 187121)
        ((Get-SectorHash $r) -ceq '076a27c79e5ace2a3d47f9dd2e83e4ff6ea8872b3c2218f66c92b89b55f36560')
        ((Compare-Sector $g $m $v $r 0 $m).status -ceq 'FILE_MATCH')
        ((Compare-Sector $g $m $v $r 64 $v).status -ceq 'FILE_MATCH')
        ((Compare-Sector $g $m $v $r 3096 $r).status -ceq 'FILE_MATCH')
        ((Compare-Sector $g $m $v $r 3096 $diff).bytes_different -eq 1)
        ((Compare-Sector $g $m $v $r 3096 $diff).status -ceq 'FILE_MISMATCH')
        (Assert-Throws {Get-Fat32Geometry $m $bad})
        (Assert-Throws {Get-Fat32Geometry $m $small})
        (Assert-Throws {Get-Fat32Geometry $m $wrong})
        (Assert-Throws {Get-Fat32Geometry $m $out})
        (Assert-Throws {Get-Fat32Geometry $other $v})
        (Assert-Throws {Compare-Sector $g $m $v $r 999 $r})
        (Assert-Throws {Compare-Sector $g $m $v $r 3096 ([byte[]]@(0))})
        (Assert-Throws {Read-LocalSector '\\.\PhysicalDrive0'})
        (Assert-Throws {Read-LocalSector 'D:\'})
    )
    for ($n=0;$n -lt $checks.Count;$n++) {if (-not $checks[$n]) {throw "R03 OFFLINE SELFTEST FAILED: $n"}}
    Write-Host "R03 OFFLINE SELFTEST PASS $($checks.Count)/19 (synthetic, no hardware)"
}
