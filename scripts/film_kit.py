#!/usr/bin/env python3
"""The finished film as a small package. The film repeats itself (every ride is the same, and so are the resting loops), so most of its bytes occur several times.

film_kit.py FILM.mp4 DIR       DIR gets pieces.bin (every different byte range once), plan.txt (their order), and what puts the film together again
                               on Windows (Make the film - Windows.bat) or a Mac (Make the film - Mac.command) with what these systems bring along. The result is the same file, byte for byte; the scripts check its SHA-256."""
import sys, os, subprocess, hashlib
NAME = 'Santa in Steamboat - 4 hours.mp4'
READ = f"""Santa in Steamboat - four hours of quiet jazz

The film is so long because it repeats itself. This folder holds every part once and puts the whole film together on your computer.
You need free space for the film: about {{gb:.0f}} GB.

Windows: double-click "Make the film - Windows.bat". If Windows warns you, choose "More info" and "Run anyway".
Mac:     open Terminal, type  sh  and a space, drag "Make the film - Mac.command" into the window and press Enter.

After some minutes the film "{NAME}" lies in this folder. The script says "Done" when it has checked that every byte is right.
"""
PS = r"""$ErrorActionPreference = 'Stop'; $here = $PSScriptRoot; $plan = [IO.File]::ReadAllLines((Join-Path $here 'plan.txt')); $head = $plan[0].Split(' '); $size = [long]$head[0]; $want = $head[1]
$out = Join-Path $here '@NAME@'; $tmp = $out + '.part'; $in = [IO.File]::OpenRead((Join-Path $here 'pieces.bin')); $to = [IO.File]::Create($tmp); $sha = [Security.Cryptography.SHA256]::Create(); $buf = New-Object byte[] 4194304; $done = [long]0; $next = [long]0
try {
  for ($i = 1; $i -lt $plan.Length; $i++) {
    $p = $plan[$i].Split(' '); $left = [long]$p[1]; [void]$in.Seek([long]$p[0], [IO.SeekOrigin]::Begin)
    while ($left -gt 0) { $n = $in.Read($buf, 0, [int][Math]::Min($left, [long]$buf.Length)); if ($n -le 0) { throw 'pieces.bin is not complete. Please download it again.' }; $to.Write($buf, 0, $n); [void]$sha.TransformBlock($buf, 0, $n, $null, 0); $left -= $n; $done += $n }
    if ($done -ge $next) { Write-Host ('{0,3} %' -f [int][Math]::Floor(100 * $done / $size)); $next += [long]($size / 20) }
  }
} finally { $in.Close(); $to.Close() }
[void]$sha.TransformFinalBlock($buf, 0, 0); $got = [BitConverter]::ToString($sha.Hash).Replace('-', '').ToLower()
if ($got -ne $want) { Remove-Item -LiteralPath $tmp; Write-Host 'Something is wrong with the downloaded files. Please download them again.'; exit 1 }
if (Test-Path -LiteralPath $out) { Remove-Item -LiteralPath $out }; Move-Item -LiteralPath $tmp -Destination $out; Write-Host "Done: $out"
"""
SH = r"""#!/bin/sh
cd "$(dirname "$0")" || exit 1
perl -MDigest::SHA -e '
use strict; my $out = shift; open(my $p, "<", "plan.txt") or die "plan.txt is missing\n"; my ($size, $want) = split " ", <$p>; open(my $in, "<:raw", "pieces.bin") or die "pieces.bin is missing\n"; open(my $to, ">:raw", "$out.part") or die "cannot write here\n"; my $sha = Digest::SHA->new(256); my ($done, $next) = (0, 0); $| = 1;
while (<$p>) { my ($at, $left) = split " "; seek($in, $at, 0); while ($left > 0) { my $n = read($in, my $b, $left < 4194304 ? $left : 4194304); die "pieces.bin is not complete. Please download it again.\n" unless $n; print $to $b or die "The disk is full.\n"; $sha->add($b); $left -= $n; $done += $n; } if ($done >= $next) { printf "%3d %%\n", 100 * $done / $size; $next += $size / 20; } }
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
def main(film, d):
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
    open(d + '/plan.txt', 'w', newline='\n').write(f'{size} {whole.hexdigest()}\n' + ''.join(f'{a} {n}\n' for a, n in plan)); w = lambda n, t, e: open(f'{d}/{n}', 'w', newline=e).write(t)
    w('make.ps1', PS.replace('@NAME@', NAME), '\r\n'); w('Make the film - Windows.bat', '@echo off\npowershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0make.ps1"\npause\n', '\r\n'); w('Make the film - Mac.command', SH.replace('@NAME@', NAME), '\n'); os.chmod(d + '/Make the film - Mac.command', 0o755); w('READ ME.txt', READ.format(gb=size / 1e9 + 1), '\r\n')
    print(f'film {size / 1e6:.1f} MB, package {end / 1e6:.1f} MB in {len(plan)} ranges, {whole.hexdigest()}')
if __name__ == '__main__': main(*sys.argv[1:]) if len(sys.argv) == 3 else sys.exit(__doc__)
