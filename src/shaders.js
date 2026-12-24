export const FOG = /* glsl */`
uniform vec3 uFog; uniform vec3 uCam;
vec3 applyFog(vec3 c, vec3 wp){ float d=length(wp-uCam); float f=1.-exp(-pow(d*.0062,1.35)); f*=.9; f*=mix(1.,.55,smoothstep(4.,40.,wp.y)); return mix(c,uFog,f); }`;
export const SURF_V = /* glsl */`
attribute vec3 albedo; attribute vec2 kind; attribute vec4 aux;
#ifndef DYN
attribute vec3 light;
#else
uniform vec3 uCube[6];
#endif
varying vec3 vA,vL,vW,vN; varying vec2 vUv; flat varying vec2 vK; varying vec4 vX;
void main(){ vec4 w=modelMatrix*vec4(position,1.); vW=w.xyz; vN=normalize(mat3(modelMatrix)*normal); vA=albedo; vUv=uv; vK=kind; vX=aux;
#ifdef DYN
 vec3 n2=vN*vN; vL=(vN.x>0.?uCube[0]:uCube[1])*n2.x+(vN.y>0.?uCube[2]:uCube[3])*n2.y+(vN.z>0.?uCube[4]:uCube[5])*n2.z;
#else
 vL=light;
#endif
 gl_Position=projectionMatrix*viewMatrix*w; }`;
export const SURF_F = /* glsl */`
precision highp float; ${FOG}
uniform sampler2D tNoise,tInt,tSign; uniform float uClip;
varying vec3 vA,vL,vW,vN; varying vec2 vUv; flat varying vec2 vK; varying vec4 vX;
float line(float x,float w){ float f=fwidth(x)+1e-4; float a=abs(fract(x-.5)-.5); return mix(1.-smoothstep(w-f,w+f,a), w*2., smoothstep(.25,.7,f)); }
void main(){
 if(vW.y<uClip) discard;
 vec3 c=vA, L=vL, V=normalize(uCam-vW); int k=int(vK.x+.5); vec3 outc;
 if(k==1){
  vec4 n=texture2D(tNoise,vW.xz*.045), m=texture2D(tNoise,vW.xz*.31); float d=vUv.y+(n.r-.5)*.5, hw=vX.x;
  float road=1.-smoothstep(hw-.7,hw+.15,abs(d)+(m.g-.5)*1.1);
  float tr=0.; for(int i=0;i<4;i++){ float o=i==0?-1.55:i==1?-.75:i==2?.75:1.55; tr=max(tr,1.-smoothstep(.10,.30,abs(d-o+(n.b-.5)*.6))); }
  float bike=1.-smoothstep(.02,.07,abs(vUv.y-.02+(texture2D(tNoise,vW.xz*.02).g-.5)*.25));
  vec3 packed=mix(vec3(.60,.64,.72),vec3(.80,.84,.92),m.r); packed=mix(packed,vec3(.30,.31,.36),tr*.62*(.45+m.a*.75)); packed=mix(packed,vec3(.42,.44,.5),bike*.55);
  c=mix(mix(vec3(.88,.91,.98),vec3(.97,.98,1.),m.r),packed,road);
  float side=vX.y; c=mix(c,vec3(.66,.67,.72)*(.75+.5*m.g),side*.75);
  float g1=texture2D(tNoise,vW.xz*.6+.004).r-texture2D(tNoise,vW.xz*.6-.004).r; L*=1.+clamp(g1*2.2,-.28,.28)*(1.-road*.4);
  float sp=texture2D(tNoise,vW.xz*3.1+V.xz*.35).a; L+=L*smoothstep(.86,.95,sp)*.9*(1.-road*.6);
 } else if(k==8){ vec4 m=texture2D(tNoise,vW.xz*.4+vW.y*.2); c*=.93+.1*m.r; float sp=texture2D(tNoise,vW.xz*3.1+vW.yy+V.xz*.35).a; L+=L*smoothstep(.87,.95,sp)*.7; }
 else if(k==2){ float r=vUv.y/.085, row=floor(r); float bx=vUv.x/.24+mod(row,2.)*.5; float n=texture2D(tNoise,vec2(floor(bx)*.137,row*.219)).r; float far=smoothstep(.3,1.2,fwidth(r)); c*=mix(.72+.55*n,1.,far); c=mix(c,vec3(.42,.38,.36),max(line(r,.07),line(bx,.03))*.5*(1.-far)); c*=.85+.3*texture2D(tNoise,vUv*.13).g; }
 else if(k==3){ float r=vUv.y/.16; c*=1.-.42*line(r,.07); c*=.88+.24*texture2D(tNoise,vec2(vUv.x*.05,floor(r)*.17)).r; }
 else if(k==4){ float r=vUv.x/.22; c*=1.-.5*line(r,.05); c*=.8+.4*texture2D(tNoise,vec2(floor(r)*.17,vUv.y*.06)).r; }
 if(k==6){
  vec2 sz=vX.yz, p=vUv*sz; vec3 N=normalize(vN), T=normalize(cross(vec3(0.,1.,0.),N)); vec3 I=-V; float dz=max(-dot(I,N),.12);
  vec2 off=vec2(dot(I,T),I.y)/dz*.75; float cell=floor(vX.x+.5), sc=1.+1.1/max(sz.x,1.); vec2 q=(vUv-.5)/sc+.5+clamp(off/(sz*2.2),-.32,.32);
  float asp=sz.x/sz.y; if(asp<1.) q.x=.5+(q.x-.5)*max(asp,.55); q=clamp(q,.006,.994);
  vec2 cuv=vec2(mod(cell,4.)+q.x, 3.-floor(cell/4.)-1.+q.y)/vec2(4.,3.);
  vec3 room=texture2D(tInt,cuv).rgb*vK.y;
  float shop=vX.w; vec2 grid=shop>.5?vec2(max(1.,floor(sz.x/1.1+.5)),1.):vec2(2.,sz.y>1.5?3.:2.);
  vec2 e=min(p,sz-p); float fr=1.-smoothstep(.055,.075,min(e.x,e.y)); vec2 gg=abs(fract(vUv*grid+.5)-.5)*sz/grid; float aa=fwidth(p.x)+.004; fr=max(fr,1.-smoothstep(.022,.022+aa,min(gg.x,gg.y)));
  if(shop>.5) fr=max(fr,(1.-smoothstep(.03,.03+aa,abs(p.y-sz.y*.8))));
  float fros=smoothstep(.38,0.,min(e.x,min(e.y*1.1,1.))+.25*texture2D(tNoise,p*.35).r-.02)*.45; room=mix(room,vec3(.55,.62,.78)*(L+.12+room*.55),fros);
  float F=pow(1.-clamp(dot(V,N),0.,1.),4.)*.5; room=mix(room,uFog*1.4,F);
  outc=mix(room,c*(L+vK.y*.05),fr);
 } else if(k==7){ vec2 s=vec2(mod(vX.x,4.)+vUv.x,8.-floor(vX.x/4.)-1.+vUv.y)/vec2(4.,8.); vec3 t=texture2D(tSign,s).rgb; outc=t*(L+vK.y); }
 else outc=c*L+vA*vK.y;
 gl_FragColor=vec4(applyFog(outc,vW),1.); }`;
