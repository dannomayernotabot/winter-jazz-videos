# t.py old|new : rebuilds the view of a real key picture from its neighbours, and with itself among them as the film does, and compares with the real one
import sys,os,glob,json,time; S='/tmp/claude-0/s/873604846039/scratchpad/w/'; which=sys.argv[1]; R='/home/user/winter-jazz-videos/'; os.environ['WARP_THREADS']='2'
sys.path[:0]=[S+which+'/blender',R+'blender']; import warp,numpy as np,grade,journey as J; from PIL import Image; assert which in warp.__file__
def cam(k):      # same camera as make_film uses, from the route
    c,l,lens=J.camera(k/24); c=np.array(c,float); f=np.array(l,float)-c; f/=np.linalg.norm(f); r=np.cross(f,(0,0,1)); r/=np.linalg.norm(r); u=np.cross(r,f); M=np.eye(4); M[:3,0],M[:3,1],M[:3,2],M[:3,3]=r,u,-f,c; return dict(M=M.tolist(),lens=float(lens),W=1920,H=1080)
def load(k,n=0): f=sorted(glob.glob(R+f'build/film/keys/k{k:05d}.*.exr'))[n]; e=warp.exr(f); return warp.Key(e['Combined'][...,:3],e['Depth'],cam(k))
def tone(r): return (grade.agx(np.maximum(r,0)*2**.75)*255).astype('f4')
if __name__=='__main__':
    a,b,c=map(int,sys.argv[2].split(',')); t=time.time(); K=[load(k) for k in (a,b,c)]; print('prep',round(time.time()-t,1)); V=warp.Warp(1920,1080); C=cam(b); true=tone(V.view(C,[K[1]],weights=[1.])[0]); out={'true':true}
    if len(sys.argv)>3: x0,y0,x1,y1=map(int,sys.argv[3].split(','))
    else: x0,y0,x1,y1=600,640,1240,1000
    for n,w,q in (('asfilm',(.75,.125,.125),(1,0,2)),('without',(.5,.5),(0,2))):
        r=tone(V.view(C,[K[i] for i in q],weights=list(w))[0]); out[n]=r; e=np.abs(r-true).mean(-1); print(which,n,'error whole %.3f'%e.mean(),'box %.2f'%e[y0:y1,x0:x1].mean(),'>40 in whole',int((e>40).sum()),'box',int((e>40)[y0:y1,x0:x1].sum()))
    np.savez(S+which+f'_{b}.npz',**{k:v.clip(0,255).astype('u1') for k,v in out.items()})
