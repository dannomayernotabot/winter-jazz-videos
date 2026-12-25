"""Share of measured ground per light capture, and how far the filler of herolayer._filled() lies above (+) or below the true terrain. From the project folder: python3 patch/scan_captures.py"""
import sys,glob,re; sys.path[:0]=['blender','scripts']; import numpy as np, herolayer as h, journey as J
print('capture share  behind(-19..0m) beside/front(0..30m)  fitted sheet against true ground: median / worst m (+ = in the air)')
for p in sorted(glob.glob('build/film/light/c*.npz')):
    c=h.load(p[:-4]); Z=c['Z']; ok=np.isfinite(Z); y=c['ys']; X,Y=np.meshgrid(c['xs'],y); T=c['T']; g=J.near((X*T[1,0]+Y*T[1,1]+T[1,3]).ravel(),(X*T[0,0]+Y*T[0,1]+T[0,3]).ravel()).reshape(Z.shape); F=h._filled(c); d=(F-g)[~ok]; r=np.where(ok.any(1))[0]
    print(re.search(r'c(\d+)',p.split('/')[-1])[0],'%5.1f %%'%(100*ok.mean()),'%5.1f %%'%(100*ok[y<0].mean()),'%5.1f %%'%(100*ok[y>=0].mean()),'  ground seen from %.1f to %.1f m along the way'%(y[r[0]],y[r[-1]]) if len(r) else '', '  sheet %+.1f / %+.1f'%(np.median(d),d[np.abs(d).argmax()]) if d.size else '  no gap', ' measured against terrain %+.2f'%np.median((Z-g)[ok]) if ok.any() else '')
