"""Builds the long video: every hour one ride through town, then the resting view, with a slow dissolve back to the start of the ride.
assemble_video.py frames_dir music.flac out.mp4 [hours=4] [ride=S] [loop=S] [fade=5] [crf=18] [ext=png]
frames_dir holds f00000.png ... at 24 fps: the ride (S seconds) and straight after it the resting loop (S seconds, repeats without a seam).
Without ride= and loop= the lengths come from blender/journey.py. Each clip is encoded once and then only copied, so length costs disk, not time."""
import sys, os, subprocess, tempfile, math
FPS = 24
def run(*a): subprocess.run(['nice', '-n', '10', 'ffmpeg', '-v', 'error', '-y', *map(str, a)], check=True)
def length(f, stream='v:0'): return float(subprocess.check_output(['ffprobe', '-v', 'error', '-select_streams', stream, '-show_entries', 'format=duration', '-of', 'csv=p=0', f]))
def plan(hours=4., ride=None, loop=None, fade=5.):
    """the clip structure in frames, shared with music/soundtrack.py: ride R, resting loop L, dissolve X, n loops after each ride, H rides. Ride h starts, with its dissolve, at frame h * (R + n * L)"""
    if ride is None or loop is None: sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'blender')); import journey as J; ride, loop = J.LOOP[0], J.LOOP[1] - J.LOOP[0]
    R, L, X = round(float(ride) * FPS), round(float(loop) * FPS), round(float(fade) * FPS); n = max(1, round((3600 * FPS - R) / L)) if hours >= 1 else max(1, round((float(hours) * 3600 * FPS - R) / L)); return R, L, X, n, max(1, round(float(hours)))
def main(src, music, out, hours=4., ride=None, loop=None, fade=5., crf=18, ext='png'):
    R, L, X, n, H = plan(hours, ride, loop, fade); miss = [i for i in range(R + L) if not os.path.exists(f'{src}/f{i:05d}.{ext}')]
    if miss: sys.exit(f'{len(miss)} of {R + L} frames are missing, first {miss[0]}')
    assert X < min(R, L); tmp = tempfile.mkdtemp(dir=os.path.dirname(os.path.abspath(out))); I = lambda a, n: ['-framerate', FPS, '-start_number', a, '-t', f'{n / FPS:.6f}', '-i', f'{src}/f%05d.{ext}']
    E = ['-an', '-c:v', 'libx264', '-preset', 'slow', '-crf', crf, '-pix_fmt', 'yuv420p', '-x264-params', f'keyint={2 * FPS}:open-gop=0:stitchable=1', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-video_track_timescale', FPS * 512]; tv = 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p'
    c = {k: f'{tmp}/{k}.mp4' for k in ('open', 'ride', 'rest', 'back')}
    run(*I(0, X), '-vf', f'fade=in:0:{X},{tv}', '-frames:v', X, *E, c['open'])                                    # first minute of the video: out of black
    run(*I(X, R - X), '-vf', tv, '-frames:v', R - X, *E, c['ride']); run(*I(R, L), '-vf', tv, '-frames:v', L, *E, c['rest'])
    run(*I(R, X), *I(0, X), '-filter_complex', f"[0][1]blend=all_expr='A+(B-A)*(0.5-0.5*cos(PI*(N+.5)/{X}))',{tv}", '-frames:v', X, *E, c['back'])      # the rest dissolves into the ride
    seq = []
    for h in range(H): seq += [c['back' if h else 'open'], c['ride']] + [c['rest']] * n
    total = (H * (R + n * L)) / FPS; open(f'{tmp}/list.txt', 'w').write(''.join(f"file '{f}'\n" for f in seq)); print(f'{H} rides, {n} resting minutes-loops each, {total / 3600:.3f} h', flush=True)
    end = min(12, total / 8); run('-f', 'concat', '-safe', 0, '-i', f'{tmp}/list.txt', '-stream_loop', -1, '-i', music, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-af', f'afade=in:d=3,afade=out:st={total - end:.3f}:d={end}', '-c:a', 'aac', '-b:a', '256k', '-ar', 48000, '-t', f'{total:.6f}', '-movflags', '+faststart', out)
    for f in (*c.values(), f'{tmp}/list.txt'): os.remove(f)
    os.rmdir(tmp); print('wrote', out, round(length(out), 2), 's', round(os.path.getsize(out) / 1e6, 1), 'MB'); return total
if __name__ == '__main__': a = [x for x in sys.argv[1:] if '=' not in x]; main(*a, **{k: (v if k == 'ext' else float(v) if k != 'crf' else int(v)) for k, v in (x.split('=') for x in sys.argv[1:] if '=' in x)})
