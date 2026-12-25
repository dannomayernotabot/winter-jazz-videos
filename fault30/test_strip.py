import sys; exec(open('/tmp/claude-0/s/873604846039/scratchpad/w/t.py').read().split("if __name__")[0]); import warp
KS=[705,716,726,737,749]; K=[load(k) for k in KS]; pos=np.array([cam(k)['M'] for k in KS])[:,:3,3]; V=warp.Warp(1920,1080); o=[]; F=[int(q) for q in sys.argv[2].split(",")] if len(sys.argv)>2 else list(range(714,739))
for f in F:
    C=cam(f); p=np.array(C['M'])[:3,3]; i=max(j for j in range(len(KS)) if KS[j]<=f); i=min(i,len(KS)-2); a,b=np.linalg.norm(p-pos[i]),np.linalg.norm(p-pos[i+1]); W=warp.spread(i+a/(a+b),len(KS)); o.append(tone(V.view(C,[K[q] for q,_ in W],weights=[q for _,q in W])[0]).clip(0,255).astype('u1'))
np.save(S+f'mid_{which}.npy',np.array(o))
