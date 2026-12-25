"""A small moving preview of one stretch of the ride, for looking at it as a film before the real render.
preview.py outdir t0 t1 [fps=8] [size=640x360] [spp=8] [persist=1]
Builds the scene for that stretch, renders fps pictures per second of film, grades them and joins them into outdir/preview_t0_t1.mp4 at
true speed. Can be stopped and started again: finished pictures are kept. A sheet of all pictures at one per second is saved too."""
import sys, os, subprocess, time, glob; R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); B = os.path.join(R, 'blender')
def main(out, t0, t1, fps=8, size='640x360', spp=8, persist=1):
    t0, t1, fps = float(t0), float(t1), int(fps); W, H = map(int, size.split('x')); out = os.path.abspath(out); os.makedirs(out, exist_ok=True); assert 24 % fps == 0, 'fps must divide 24'
    F = list(range(round(t0 * 24), round(t1 * 24), 24 // fps)); blend = f'{out}/scene_{t0:g}_{t1:g}.blend'; T = time.time(); ok = lambda f: os.path.exists(f'{out}/p{f:05d}.png')
    if not os.path.exists(blend): subprocess.run([sys.executable, 'film.py', 'build', out + '/tmp.blend', str(t0), str(t1), str(W), str(H), str(spp)], cwd=B, check=True); os.replace(out + '/tmp.blend', blend)
    print('BUILT', round(time.time() - T), 's', flush=True); todo = [f for f in F if not ok(f)]
    if todo: subprocess.run([sys.executable, os.path.abspath(__file__), '--render', blend, out, str(W), str(H), str(spp), str(persist), ','.join(map(str, todo))], cwd=B, check=True)
    miss = [f for f in F if not ok(f)]; assert not miss, f'missing pictures {miss[:9]}'
    with open(f'{out}/list.txt', 'w') as h: [h.write(f"file '{out}/p{f:05d}.png'\nduration {1 / fps:.6f}\n") for f in F]
    mp4 = f'{out}/preview_{t0:g}_{t1:g}.mp4'; import shutil; ff = shutil.which('ffmpeg') or __import__('imageio_ffmpeg').get_ffmpeg_exe(); subprocess.run([ff, '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', f'{out}/list.txt', '-vf', f'fps={fps}', '-c:v', 'libx264', '-crf', '20', '-pix_fmt', 'yuv420p', mp4], check=True)
    from PIL import Image; S = [Image.open(f'{out}/p{f:05d}.png').convert('RGB').resize((480, 480 * H // W)) for f in F[::fps]]; c = 4
    for k in range(0, len(S), 16): q = S[k:k + 16]; h = q[0].height; s = Image.new('RGB', (480 * c, h * -(-len(q) // c))); [s.paste(i, (480 * (j % c), h * (j // c))) for j, i in enumerate(q)]; s.save(f'{out}/sheet_{t0 + k:g}.jpg', quality=90)
    print('DONE', mp4, len(F), 'pictures', round(time.time() - T), 's', flush=True)
def render(blend, out, W, H, spp, persist, frames):
    sys.path.insert(0, B); import bpy, film, grade, fast, journey as J; from concurrent.futures import ProcessPoolExecutor
    L = film.lock(); bpy.ops.wm.open_mainfile(filepath=blend); S = bpy.context.scene; fast.apply(S, 'hero'); C = S.cycles; C.samples = int(spp); S.render.resolution_x, S.render.resolution_y = int(W), int(H); S.render.use_persistent_data = bool(int(persist))
    for f in map(int, frames.split(',')):
        t = time.time(); film.pose(S, f / J.FPS); S.render.filepath = f'{out}/p{f:05d}.exr'; bpy.ops.render.render(write_still=True); r = time.time() - t
        subprocess.run([sys.executable, 'grade.py', f'{out}/p{f:05d}.exr', f'{out}/tmp.png', str(f)], cwd=B, check=True); os.replace(f'{out}/tmp.png', f'{out}/p{f:05d}.png'); os.remove(f'{out}/p{f:05d}.exr')
        print('PICTURE', f, round(r, 1), 's render', round(time.time() - t, 1), 's in all, own memory', film.mem(), 'GB', flush=True)
if __name__ == '__main__':
    a = sys.argv[1:]
    if a[0] == '--render': render(*a[1:])
    else: main(*a[:3], **dict(k.split('=') for k in a[3:]))
