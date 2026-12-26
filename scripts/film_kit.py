#!/usr/bin/env python3
"""The finished film as a small package. The film repeats itself (every ride is the same, and so are the resting loops), so most of its bytes occur several times.

film_kit.py FILM.mp4 DIR [MB]  DIR gets film-part-1.bin, film-part-2.bin ... (every different byte range once, in files of MB at most, default 300), plan.txt (their order), and what puts the film together again
                               on Windows (Make the film - Windows.bat) or a Mac (Make the film - Mac.command) with what these systems bring along. The result is the same file, byte for byte; the scripts check its SHA-256."""
import sys, os, subprocess, hashlib
NAME = 'Santa in Steamboat - 4 hours.mp4'
READ = f"""Santa in Steamboat - four hours of quiet jazz

The film is so long because it repeats itself. This folder holds every part once and puts the whole film together on your computer.
{{more}}You need free space for the film: about {{gb:.0f}} GB.

Windows: double-click "Make the film - Windows.bat". If Windows warns you, choose "More info" and "Run anyway".
Mac:     open Terminal, type  sh  and a space, drag "Make the film - Mac.command" into the window and press Enter.

After some minutes the film "{NAME}" lies in this folder. The script says "Done" when it has checked that every byte is right.
"""
PS = r"""$ErrorActionPreference = 'Stop'; $here = $PSScriptRoot; $plan = [IO.File]::ReadAllLines((Join-Path $here 'plan.txt')); $head = $plan[0].Split(' '); $size = [long]$head[0]; $want = $head[1]
$from = @(); $ends = @(); $sum = [long]0; for ($k = 2; $k -lt $head.Length; $k++) { $name = 'film-part-' + ($k - 1) + '.bin'; $f = Join-Path $here $name; if (-not (Test-Path -LiteralPath $f) -or (Get-Item -LiteralPath $f).Length -ne [long]$head[$k]) { Write-Host "$name is missing or not complete. Please download it and put it into this folder: $here"; exit 1 }; $from += $f; $sum += [long]$head[$k]; $ends += $sum }
$out = Join-Path $here '@NAME@'; $tmp = $out + '.part'; $in = @($from | ForEach-Object { [IO.File]::OpenRead($_) }); $to = [IO.File]::Create($tmp); $sha = [Security.Cryptography.SHA256]::Create(); $buf = New-Object byte[] 4194304; $done = [long]0; $next = [long]0
try {
  for ($i = 1; $i -lt $plan.Length; $i++) {
    $p = $plan[$i].Split(' '); $at = [long]$p[0]; $left = [long]$p[1]
    while ($left -gt 0) {
      $k = 0; while ($at -ge $ends[$k]) { $k++ }; $s = $in[$k]; [void]$s.Seek($at - $ends[$k] + $s.Length, [IO.SeekOrigin]::Begin)
      $n = $s.Read($buf, 0, [int][Math]::Min([Math]::Min($left, $ends[$k] - $at), [long]$buf.Length)); if ($n -le 0) { throw 'A file cannot be read. Please download the parts again.' }
      $to.Write($buf, 0, $n); [void]$sha.TransformBlock($buf, 0, $n, $null, 0); $at += $n; $left -= $n; $done += $n
    }
    if ($done -ge $next) { Write-Host ('{0,3} %' -f [int][Math]::Floor(100 * $done / $size)); $next += [long]($size / 20) }
  }
} finally { $in | ForEach-Object { $_.Close() }; $to.Close() }
[void]$sha.TransformFinalBlock($buf, 0, 0); $got = [BitConverter]::ToString($sha.Hash).Replace('-', '').ToLower()
if ($got -ne $want) { Remove-Item -LiteralPath $tmp; Write-Host 'Something is wrong with the downloaded files. Please download them again.'; exit 1 }
if (Test-Path -LiteralPath $out) { Remove-Item -LiteralPath $out }; Move-Item -LiteralPath $tmp -Destination $out; Write-Host "Done: $out"
"""
SH = r"""#!/bin/sh
cd "$(dirname "$0")" || exit 1
perl -MDigest::SHA -e '
use strict; my $out = shift; open(my $p, "<", "plan.txt") or die "plan.txt is missing\n"; my ($size, $want, @sizes) = split " ", <$p>; my (@in, @ends); my $sum = 0;
for my $k (1 .. @sizes) { my $f = "film-part-$k.bin"; (-s $f || 0) == $sizes[$k - 1] or die "$f is missing or not complete. Please download it and put it into this folder.\n"; open(my $h, "<:raw", $f) or die "$f cannot be read\n"; push @in, $h; $sum += $sizes[$k - 1]; push @ends, $sum; }
open(my $to, ">:raw", "$out.part") or die "cannot write here\n"; my $sha = Digest::SHA->new(256); my ($done, $next) = (0, 0); $| = 1;
while (<$p>) { my ($at, $left) = split " "; while ($left > 0) { my $k = 0; $k++ while $at >= $ends[$k]; seek($in[$k], $at - $ends[$k] + $sizes[$k], 0); my $w = $ends[$k] - $at; $w = $left if $left < $w; $w = 4194304 if $w > 4194304;
  my $n = read($in[$k], my $b, $w); die "A file cannot be read. Please download the parts again.\n" unless $n; print $to $b or die "The disk is full.\n"; $sha->add($b); $at += $n; $left -= $n; $done += $n; } if ($done >= $next) { printf "%3d %%\n", 100 * $done / $size; $next += $size / 20; } }
close($to) or die "The disk is full.\n"; if ($sha->hexdigest ne $want) { unlink "$out.part"; die "Something is wrong with the downloaded files. Please download them again.\n"; } rename("$out.part", $out) or die; print "Done: $out\n";
' "@NAME@"
"""
def ranges(film):
    """(offset, length) of every picture and piece of sound in the file, in the order of the file"""
    q = subprocess.Popen(['ffprobe', '-v', 'error', '-show_entries', 'packet=pos,size', '-of', 'csv=p=0', film], stdout=subprocess.PIPE, text=True); R = []
    for l in q.stdout:
        a = l.strip().strip(',').split(',')
        if len(a) == 2: R.append((int(a[1]), int(a[0])))
    assert q.wait() == 0 and R; R.sort(); assert all(a + n <= b for (a, n), (b, _) in zip(R, R[1:])), 'overlapping pictures'; return R
def main(film, d, mb=300):
    os.makedirs(d, exist_ok=True); size = os.path.getsize(film); whole = hashlib.sha256(); seen = {}; plan = []; end = 0; at = 0
    with open(film, 'rb') as f, open(d + '/pieces.bin', 'wb') as o:
        def put(b, once):
            nonlocal end
            whole.update(b); k = hashlib.blake2b(b, digest_size=16).digest() if once else None; p = seen.get(k) if once else None
            if p is None: p = end; o.write(b); end += len(b); once and seen.__setitem__(k, p)
            if plan and sum(plan[-1]) == p: plan[-1][1] += len(b)
            else: plan.append([p, len(b)])
        def rest(n):
            while n: b = f.read(min(n, 1 << 24)); assert b; put(b, False); n -= len(b)
        for a, n in ranges(film): rest(a - at); b = f.read(n); assert len(b) == n; put(b, True); at = a + n
        rest(size - at)
    assert sum(n for _, n in plan) == size
    each = int(mb) * 1000000; parts = [min(each, end - a) for a in range(0, end, each)]
    with open(d + '/pieces.bin', 'rb') as f:
        for i, n in enumerate(parts):
            with open(f'{d}/film-part-{i + 1}.bin', 'wb') as o:
                while n: b = f.read(min(n, 1 << 24)); assert b; o.write(b); n -= len(b)
    os.remove(d + '/pieces.bin'); more = f"First put these files into it, if they are not there yet: {', '.join(f'film-part-{i + 1}.bin' for i in range(len(parts)))}\n" if len(parts) > 1 else ''
    open(d + '/plan.txt', 'w', newline='\n').write(f"{size} {whole.hexdigest()} {' '.join(map(str, parts))}\n" + ''.join(f'{a} {n}\n' for a, n in plan)); w = lambda n, t, e: open(f'{d}/{n}', 'w', newline=e).write(t)
    w('make.ps1', PS.replace('@NAME@', NAME), '\r\n'); w('Make the film - Windows.bat', '@echo off\npowershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0make.ps1"\npause\n', '\r\n'); w('Make the film - Mac.command', SH.replace('@NAME@', NAME), '\n'); os.chmod(d + '/Make the film - Mac.command', 0o755); w('READ ME.txt', READ.format(gb=size / 1e9 + 1, more=more), '\r\n')
    print(f'film {size / 1e6:.1f} MB, package {end / 1e6:.1f} MB in {len(plan)} ranges, {whole.hexdigest()}')
if __name__ == '__main__': main(*sys.argv[1:]) if len(sys.argv) in (3, 4) else sys.exit(__doc__)
