"""Real land around Lincoln Avenue: Howelsen Hill with its lit runs and ski jumps, the Yampa, the rest of town, Mt. Werner.
x = d (metres right of the Lincoln centreline), y = s (metres along it), z = elevation - 2048.2.
hill(col) forest(col) lights(col) jumps(col) river(col) town(col, exclude=()) mountains(col); Z(s) = street height; H(s, d) = finished ground height."""
import bpy, math, os, sys, random, functools, zlib, base64, numpy as np
from mathutils import Vector, Matrix
from mathutils.geometry import tessellate_polygon
from scipy.ndimage import gaussian_filter, gaussian_filter1d, map_coordinates, maximum_filter
from scipy.spatial import cKDTree
from scipy.signal import fftconvolve
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'scripts'))
import plan_map as pm
from kit import mat, principled, plain, glow, snow_layer
once = functools.lru_cache(None); PI = math.pi; DATUM = 2048.2; S0, S1, D0, D1 = -700., 2300., -1450., 1250.; HS = 2.5; RS = 1.25; CROSS = (366, 483, 597, 714, 829, 945); SNOWC = (.84, .885, .96); WARM = (1, .62, .30); FLOOD = (1, .86, .64)
ss = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))
@once
def grids(): return pm.grids()
def _at(k, s, d): s, d = np.broadcast_arrays(np.asarray(s, float), np.asarray(d, float)); return grids()[k](np.atleast_1d(s), np.atleast_1d(d)).reshape(s.shape + ((3,) if k == 0 else ()))
def near(s, d): return _at(1, s, d) - DATUM
def far(s, d): return _at(2, s, d) - DATUM
def lum(s, d): return _at(0, s, d).mean(-1)
_g = np.arange(320, 1010, 5.)
@once
def _zt(): s = np.arange(-800, 2400, 5.); return gaussian_filter1d(near(_g, 0 * _g), 9), s, gaussian_filter1d(near(s, 0 * s), 9)
def Z(s):
    """Street height along Lincoln, the real smoothed grade (same curve as journey.Z, continued beyond 10th and 4th Streets)."""
    z, t, e = _zt(); s = np.asarray(s, float); f = lambda a: np.interp(a, t, e); g = lambda a: np.interp(a, _g, z)
    return np.where((s >= 330) & (s <= 1000), g(s), f(s) + np.where(s < 330, (g(330) - f(330)) * np.exp((s - 330) / 60), (g(1000) - f(1000)) * np.exp((1000 - s) / 60)))
def resample(q, step): q = np.asarray(q, float); l = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]; t = np.linspace(0, l[-1], max(2, int(l[-1] / step) + 1)); return np.c_[np.interp(t, l, q[:, 0]), np.interp(t, l, q[:, 1])], t
def lines(kind, cls=None):
    for r in pm.load(kind):
        if r['geometry']['type'] == 'LineString' and (cls is None or r['class'] in cls): yield r, np.array([pm.sd(p) for p in r['geometry']['coordinates']])

# ---- height field -------------------------------------------------------------------------------------------------
@once
def yampa():
    """River centreline (s, d) every 2 m, half width and water level, traced through the dark band of the satellite image."""
    s = np.arange(-760, 1276, 4.); d = np.arange(70, 230, 3.); C = gaussian_filter(lum(*np.meshgrid(s, d, indexing='ij')), (2, 1.2)); D = C[0].copy(); B = []; k = np.arange(len(d))
    for c in C[1:]: q = np.stack([np.r_[[1e9] * max(0, j), D[max(0, -j):len(D) - max(0, j)], [1e9] * max(0, -j)] + 6 * j * j for j in (-2, -1, 0, 1, 2)]); a = q.argmin(0); B.append(k - np.array((-2, -1, 0, 1, 2))[a]); D = q.min(0) + c
    i = [int(D.argmin())]
    for b in B[::-1]: i.append(int(b[i[-1]]))
    p = np.r_[np.c_[s, d[i[::-1]]], [(1310, 165), (1360, 185), (1410, 215), (1450, 270), (1520, 320), (1600, 390), (1660, 450), (1700, 500), (1705, 560), (1680, 640), (1655, 740), (1650, 800), (1675, 860), (1682, 940), (1680, 1040), (1690, 1110), (1730, 1150), (1800, 1165), (1920, 1155), (2000, 1180), (2060, 1215), (2130, 1300)]]
    p = resample(gaussian_filter1d(resample(p, 2)[0], 9, axis=0), 2)[0]; z = gaussian_filter1d(near(p[:, 0], p[:, 1]), 40) - .75; t = np.arange(len(p)) * 2; w = 11.5 + 2.2 * np.sin(t / 47) + 1.6 * np.sin(t / 19 + 1) + 1. * np.sin(t / 8.3 + 2); return p, w, z
@once
def _rt(): return cKDTree(yampa()[0])
def rivdist(s, d):
    """Distance outside the water's edge (negative in the river) and the local water level."""
    p, w, z = yampa(); q, i = _rt().query(np.stack([np.asarray(s, float), np.asarray(d, float)], -1)); return q - w[i], z[i]
@once
def field():
    s = np.arange(S0, S1 + 1, HS); d = np.arange(D0, D1 + 1, HS); S, D = np.meshgrid(s, d, indexing='ij'); h = gaussian_filter(near(S, D), 1.7); e = np.minimum(np.minimum(S - S0, S1 - S), np.minimum(D - D0, D1 - D)); w = ss(e, 0, 110); h = h * w + far(S, D) * (1 - w)
    for (s0, d0), (s1, d1), zz in bridges():   # road embankments up to the bridge ends
        t = ((S - s0) * (s1 - s0) + (D - d0) * (d1 - d0)) / math.hypot(s1 - s0, d1 - d0) ** 2; L = math.hypot(s1 - s0, d1 - d0); off = np.abs((S - s0) * (d1 - d0) - (D - d0) * (s1 - s0)) / L; o = np.maximum(-t, t - 1) * L; k = ss(off, 13, 7) * ss(o, 45, 0) * (o > -8); h = h * (1 - k) + np.maximum(h, zz) * k
    q, zw = rivdist(S, D); bank = zw + .2 + .5 * np.maximum(q, 0) + .4 * np.exp(-((q - 4) / 2.) ** 2); h = np.where(q < 14, np.where(q > 0, np.minimum(np.maximum(h, zw + .75 * ss(q, 0, 4)), bank), zw - 1. * ss(-q, 0, 3)), h)
    z, w = jumpland(S, D); h = h * (1 - w) + z * w
    for a, wd, _, prof, *_ in jump_specs():    # shaped landing hills
        A = resample(a, 1.)[0]; T = cKDTree(A); r, i = T.query(np.stack([S, D], -1)); k = ss(r, wd + 3.5, wd); m = k > 0; h[m] = h[m] * (1 - k[m]) + prof(A[i[m], 1]) * k[m]
    for q, half, zi in inruns():               # graded inruns, level across
        r, i = cKDTree(q).query(np.stack([S, D], -1)); k = ss(r, half + 3.2, half + .6); m = k > 0; h[m] = h[m] * (1 - k[m]) + zi[i[m]] * k[m]
    return h
AVE = (330., 1000., -72., 74.)      # stretch covered by blocks/streetscape.ground
def H(s, d, under=False):
    """Finished ground height. under=True is the mesh itself, which ducks beneath the detailed avenue ground."""
    s, d = np.broadcast_arrays(np.asarray(s, float), np.asarray(d, float)); h = map_coordinates(field(), [np.atleast_1d(s - S0) / HS, np.atleast_1d(d - D0) / HS], order=1, mode='nearest').reshape(s.shape); a = np.abs(d); z = Z(s); k = ss(s, 282, 326) * ss(s, 1048, 1004)
    c = np.abs(s[..., None] - np.array(CROSS)).min(-1); inner = z + np.where((c < 7) | (a < 13), .0, .2); w_in = ss(a, 112, 75); w_out = ss(a, 44, 13); h = (h * (1 - w_in) + inner * w_in) * k + (h * (1 - w_out) + (z - .02) * w_out) * (1 - k)
    return np.where((s > AVE[0] + .9) & (s < AVE[1] - .9) & (d > AVE[2] + .9) & (d < AVE[3] - .9), z - .6, h) if under else h
@once
def bridges():
    """Road crossings of the Yampa: (start, end, deck height)."""
    out = []
    for r, q in lines('roads', ('tertiary', 'secondary', 'trunk', 'residential', 'unclassified')):
        q = resample(q, 1)[0]; m = (q[:, 0] > S0 + 60) & (q[:, 0] < S1 - 60) & (q[:, 1] < D1 - 60)
        if not m.any(): continue
        e = rivdist(q[:, 0], q[:, 1])[0]; i = np.where(m & (e < 3.5))[0]
        if len(i) > 8 and i[-1] - i[0] < 80: a, b = q[i[0]], q[i[-1]]; zz = float(max(near(*q[max(0, i[0] - 25)]), near(*q[min(len(q) - 1, i[-1] + 25)]), rivdist(*((a + b) / 2))[1] + 3.2)); out.append((tuple(a), tuple(b), zz))
    u = []
    for b in out:
        if all(math.hypot(b[0][0] - c[0][0], b[0][1] - c[0][1]) > 25 and math.hypot(b[0][0] - c[1][0], b[0][1] - c[1][1]) > 25 for c in u): u.append(b)
    return u
# Shape of the ski jump complex, measured: USGS 3DEP 1 m lidar (CO_CONMGaps_D24, public domain), every 4 m from s 396, d 428, in decimetres.
JZ = 'c-nPXZIko14FoA!@?GxwG|5aSeV@+sTl)WhSCjO4IZGl+EEXhXJEyTurX>ml7mEeHm#H2zKC@h8!N-mjpKCi_>hUJu)#J5Zz1HJRev&`SkM;OT{#vj8DSxZiKg)mQ-|{c{hx}dsf^j?lNxrX7T<UwWNIfS}-Sws)_56YJRzD&|OFe7-OX7bC*4c=ElQ#Z%<xi#dKVj_9Z}nr>Hur?lqmJbIJ>xmM@~6xPmwL{UIJ1pr-cjmP_E+l1N9=chcY%dESf2*_5`O6;@y+hE`F)m~eubrOi+?`XUoIl_z(fzGI=0s1!d2$>{)7?xcBtE&2K(%{9rK3W-Fxvpoxa6-(#hj{_2~!ZDC!>E>f2_##s18LGweQe0*)?NW#-s{Ic+UFEp@L7JYSlnMY|QTvuUs_oiGrd?l_P-$6mc^2-{)TQZ3E!q3yoeVDnt?&ZQ#z+N_>1N1>krv%7{T?QH9?RUF#A*LS+x8Y}ClEb6{GaOEgZ@}Xa<XLtBd+G^d-Qe(ty%)sciUWE@PdM!1S#2X5tN*D)84!w_?H0*oqazY#)JbV_PcLCxq*l)Ac?%nD=7kVhuU*_oxM&|0%MLc3My;$g>13M7DIJj>`W8cS^9wW+Q&^e>1W83d=9?P&K!3xLbO*i@@<M*9$mc`FD_gcAahW#;`ngzath2C(irWTd{Okmg7vXd(UBa<Y?uC$qhU6j1ER=d7bOU>RzX53-Onu%(~b*_8=cG|Pd8GW}svWo^I6huK9IBMrQgio5+JZf@_Ghd}gfv-(9kUaqf-|GI~z)sFIQ@d}ccjoHRE9O^?HD{uB!|a0CIcRI(%p!lob%F1U>+C7Z7>C9>1bCWgjq{DodjM;W;u*fPv9Dl!f2I&Efp67SKH(h;*WR&VcWvO&jGgp%_o$MAhZJ}`fXoAyCgxPnDfazZ-@mCNY25z=OQrtyE7qK7iCrDcJ@)=r`2*&%933%};NPj{j~(~#^k%`DRmTiz>-iu$-O`En&CD({4$pNvBF5*5I1$`s-uN$fV`6+qoVZ<Uwba?-N*o9GP1xzoQ6&@htXH%&-Z>Bthq@xkE#H}6-8ToZq+IWG$G(<VH|C`bECg2wGtEWb!TJlBO1Mrx%tyglnK>get25WZJ+~FT5J8TMY0weQ6<LC<gt=#oRbj^Sxm^!sBE!e0ic^c#E21uubCs3^cHOTY;YZ8#%E-82SEMmYFi5b4`!_fHl~^floeLt`5gu$DS}k<ZS~<#QegTh7h|Qh+<X$lQH_V$)3M6xvdk&XDXN}p*cX}c3I-X0*d!>3Qi$`R5)OYlk`o>R0aZ%H=9+@kZ*4{AEbAHit4oVMk71<!pxgmAMn>>Pg+#N)El28IdF5DS;lYG`6sLpN1SM0sx!0<0kId+64IV<IesWEd#WbKUa8Eapm@)!8U_R}nMZSIVs)KIbC&bO|beP<IfZ5b*P)l<EG$GS_~`!i>rRdTxXrAV+tFn*8Dp67iPUs}%VsEK()bNoit=TBa!NPM>U>VsIFYJTd^XMg9ljJUW*Y=Vlj+`fQw-PVm6c?Xjzc;q+WBQv@)ES<?3v%FFrj7mfv>WpWWK8|SHQ_mt9Z}6zPHfAv9+^7hxZj0=_AtwiG9?;lVWVs7$ePxt7JCAk*F30Q9i=kagQ+uAxgy>(Pffu}GYk6=}M}yK<=NON=kE#OfKF9PGsDD9p3ToO>H$VF9oK@Uo2X%5+%dW>KXypYlGJ^qJCkZpBJz<sIJ1oA{Z#UK`H_Us34)iK&MYdmQt<Ao&Chkh;8PcR_h{#l-OAn2@T96H<7E3ePW@>o)P>YNIRqHlt_#GM9tiEAiTmxPin}*A4^<`nbuu9~hZfSa8P(9VsI;hxm@_T3C%&e8gRjOg(SE#&FtC2qf5oY5~Hjj6>a!9NJd_|7?wdFw7`-($OmAgFj9zvgwk@$=yO2c-B*84?YpgTj)CV24z#Jtt>4K>@>iiXIUR%^YSkeN<AH&)AM_K&Ng=T-FDLRy@brYtk^%+79td)%uTkHHBUcCA*<z;cqPIX_fRJ65#&@61?9dY>W`px=>Y?5b$1XgnJoR7jyq9czVb>D?UfOPDtPtQ&r@s^r2w$Y80Pjw)^Jjy&JTvCq`^JT&(?0~PJMuQT6*|E^*EZr7O`^XQIBf36BTlQkybB%d<-?{oTnFJ$EU@qZuhjByN|7+0SQIsC@`J-||v?Cc9!+`pk_NbDy%R?-8ncYDSz$%y2!=02~cw9Ks9eH|5nGwsCg)K?Yef?hopb}8OvCJ&guJ>ohJ$0$v|o6F^i<$B6){_Pn0madFvRxO6T71>i;wIi)2oq>^0tj=9a73725m?^TVv>sJDWvemnpQEPlyK=|1DP6B}V;{dGUmlD-_wo%YaA95&c2CaSnVO>SHk4tOdnS91?dWX^c*ZNzy;UU9l`&3wVYeZ-UUHUD(+kz@Jm71Lbhj}NpJ1DFM`hI7sy)L-UFq3#ZdHsneb95U{T_PgAo~ZK3bKA=;jW1Dg9?f2E&2r!8PS#UoPY4Vv&Ini5NC8gSN15pigM*ts1pti-BvVu2j5UvIkuf0t`gZv+0jdP{l(rt_PVmPecd$=y~^n4*<2HS>36SWqM1GKsm-UX*0yR}#8E=mMz!d<bJm$eBtMDgF;+6MGxjvnz(N~GbJI^7`pXAdu-6x<b>9zmq4ri?2s&w7>ln<E?t1W}vX{ZPBfIAz-lHz}*!A3<hfHt3Tx6n6b7K^d=saYiewL`}3VSvqwrqv}2e&Y4^Z'
@once
def _jz(): return np.cumsum(np.cumsum(np.frombuffer(zlib.decompress(base64.b85decode(JZ)), '<i2').reshape(40, 84), 0), 1) / 10.
def jumpland(s, d):
    """Lidar height around the jumps and how much it counts (0..1, fading out at the rim of the patch)."""
    s, d = np.broadcast_arrays(np.asarray(s, float), np.asarray(d, float)); z = map_coordinates(_jz(), [np.atleast_1d(s - 396) / 4, np.atleast_1d(d - 428) / 4], order=1, mode='nearest').reshape(s.shape); return z, ss(np.minimum(np.minimum(s - 396, 552 - s), np.minimum(d - 428, 760 - d)), 0, 18)
@once
def jump_specs():
    """(landing line, half width, take-off d, profile z(d), inrun top (s, d), inrun half width, K-point distance on the map). HS127, HS100, HS75 as the lidar shows them, HS100 and HS75 also mapped in OpenStreetMap; the exact lanes of HS45 and HS30 are a guess on the small hill the lidar shows there."""
    out = []
    for ln, wd, lip, top, half, k in (([(496, 652), (503, 540), (507, 467), (510, 401)], 13, 652, (492, 736), 2.1, 98), ([(470, 592), (477, 467), (480, 401)], 8, 594, (466, 665), 2., 78), ([(453, 555), (462, 470), (468, 417)], 7, 556, (446, 613), 1.7, 59), ([(441, 527), (444, 480), (446, 440)], 4, 527, (438, 566), 1.3, 36), ([(430, 500), (431, 470), (434, 446)], 3, 500, (428, 528), 1.1, 24)):
        d = np.arange(400, 680, 1.); a = np.array(ln, float); s = np.interp(d, a[::-1, 1], a[::-1, 0]); z, w = jumpland(s, d); z = gaussian_filter1d(near(s, d) * (1 - w) + z * w, 2.5); out.append((a, wd, lip, functools.partial(np.interp, xp=d, fp=z), top, half, k))
    return out
@once
def inruns():
    """(points from take-off to top, half width, height): in the lidar all five inruns are benches cut or filled into the hill, level across, the big ones at 32 to 35 degrees before they flatten towards the take-off."""
    out = []
    for ln, wd, lip, prof, top, half, k in jump_specs(): q = resample([ln[0], top], 1.)[0]; out.append((q, half, gaussian_filter1d(jumpland(q[:, 0], q[:, 1])[0], 1.5, mode='nearest')))
    return out

# ---- masks --------------------------------------------------------------------------------------------------------
W_ = dict(trunk=16, secondary=12, tertiary=11, residential=9, unclassified=8, service=5, unknown=4, track=3, cycleway=2.6, path=2, footway=1.8)
LOTS = [[(424, 248), (470, 246), (545, 262), (545, 286), (500, 284), (426, 272)], [(546, 292), (582, 292), (586, 392), (556, 396)], [(1098, 228), (1114, 228), (1114, 322), (1098, 322)], [(905, 232), (975, 230), (975, 256), (905, 258)]]     # plowed parking lots below the hill (s, d)
@once
def foot():
    """Building footprints: list of (ring, record), without closing point."""
    out = []
    for b in pm.load('buildings'):
        for r in pm.rings(b['geometry']):
            q = np.array([pm.sd(p) for p in r])[:-1]
            if len(q) > 2 and S0 + 40 < q[:, 0].mean() < S1 - 40 and D0 + 40 < q[:, 1].mean() < D1 - 40: out.append((q, b))
    return out
@once
def lamps():
    P = []; R = random.Random(4); T = []
    for r, q in lines('roads', ('trunk', 'secondary', 'tertiary', 'residential', 'unclassified')):
        p, t = resample(q, 1); n = len(p); w = W_[r['class']] / 2 + 1.4; st = 38 if r['class'] != 'residential' else 46; sg = 1
        for i in range(12, n - 6, st):
            a, b = p[max(0, i - 2)], p[min(n - 1, i + 2)]; v = (b - a) / max(1e-6, np.hypot(*(b - a))); c = p[i] + sg * w * np.array([-v[1], v[0]]); sg = -sg
            if S0 + 30 < c[0] < S1 - 30 and D0 + 30 < c[1] < D1 - 30 and not (330 < c[0] < 1000 and abs(c[1]) < 24) and rivdist(*c)[0] > 1 and all(abs(c[0] - e[0]) + abs(c[1] - e[1]) > 24 for e in P[-400:]): P.append((*c, *(-sg * np.array([-v[1], v[0]]) * -1)))
    for s, d, *_ in [(570, 300), (505, 330), (610, 300), (560, 395), (600, 400), (540, 398), (700, 300), (1100, 240), (1110, 330), (850, 390), (960, 330)]: P.append((s, d, 0, 1))
    return np.array(P)
@once
def rasters():
    """Road, lamp light and keep-out maps in town, RS metres per pixel, indexed [s, d]."""
    from PIL import Image, ImageDraw
    n, m = int((S1 - S0) / RS), int((D1 - D0) / RS); xy = lambda q: [((d - D0) / RS, (s - S0) / RS) for s, d in q]; I = Image.new('L', (m, n)); dr = ImageDraw.Draw(I); K = Image.new('L', (m, n)); dk = ImageDraw.Draw(K)
    for r, q in sorted(lines('roads'), key=lambda e: W_.get(e[0]['class'], 0)):
        w = W_.get(r['class']); 
        if r['class'] == 'standard_gauge': dr.line(xy(q), fill=110, width=2); dk.line(xy(q), fill=255, width=7); continue
        if not w: continue
        q = resample(q, 6)[0]; dr.line(xy(q), fill=230 if w > 5.5 else 95, width=max(1, round(w / RS)), joint='curve'); dk.line(xy(q), fill=255, width=round((w + 3.5) / RS))
    for q in LOTS: dr.polygon(xy(q), fill=200); dk.polygon(xy(q), fill=255)
    F = Image.new('L', (m, n)); df = ImageDraw.Draw(F); [df.polygon(xy(q), fill=255) for q, _ in foot()]; f = np.asarray(F) / 255.; s, d = (np.arange(n) + .5) * RS + S0, (np.arange(m) + .5) * RS + D0; S, D = np.meshgrid(s, d, indexing='ij'); riv = rivdist(S, D)[0]
    road = gaussian_filter(np.asarray(I) / 255., .7) * ss(riv, -1, 2) * (1 - ss(D, 402, 412) * (S > 60) * (S < 1300)); L = np.zeros((n, m)); P = lamps(); i, j = ((P[:, 0] + P[:, 2] * 1.6 - S0) / RS).astype(int), ((P[:, 1] + P[:, 3] * 1.6 - D0) / RS).astype(int); np.add.at(L, (i.clip(0, n - 1), j.clip(0, m - 1)), 1.); r = np.hypot(*np.mgrid[-32:33, -32:33]) * RS; L = np.maximum(0, fftconvolve(L, 1 / (1 + (r / 6.5) ** 2) ** 1.9 * ss(r, 40, 25), 'same'))
    for (s0, d0), (s1, d1), _ in bridges():                 # traffic lane and lamp pools on the bridge decks
        t = ((S - s0) * (s1 - s0) + (D - d0) * (d1 - d0)) / math.hypot(s1 - s0, d1 - d0); e = np.abs((S - s0) * (d1 - d0) - (D - d0) * (s1 - s0)) / math.hypot(s1 - s0, d1 - d0); on = (t > -9) & (t < math.hypot(s1 - s0, d1 - d0) + 9) & (e < 12); road = np.where(on, .9 * ss(e, 5.6, 4.8), road); L = L + (.55 * (.6 + .4 * np.cos(t / 6.)) * ss(e, 3, 7) + .18) * ss(e, 17, 7) * ss(t, -22, -6) * ss(t, math.hypot(s1 - s0, d1 - d0) + 22, math.hypot(s1 - s0, d1 - d0) + 6)
    L += .5 * np.maximum(0, gaussian_filter(f, 3.2) - .1); keep = np.maximum(np.asarray(K) / 255., maximum_filter(f, 5)); keep = np.maximum(keep, riv < 2.5); keep = np.maximum(keep, (np.abs(D) < 73) & (S > 331) & (S < 999)); return road, L, keep
def at(R, s, d): return map_coordinates(R, [(np.asarray(s, float) - S0) / RS - .5, (np.asarray(d, float) - D0) / RS - .5], order=1, mode='nearest')
@once
def runs():
    """Points along the named ski runs (Mile Run, Long John ...) with their directions."""
    P, V = [], []
    for r, q in lines('land', ('downhill',)):
        if r['name'] and not r['name'].startswith('Emerald'): q = resample(gaussian_filter1d(resample(q, 4)[0], 2, axis=0, mode='nearest'), 3)[0]; v = np.gradient(q, axis=0); P.append(q); V.append(v / np.maximum(1e-6, np.hypot(*v.T))[:, None])
    return np.concatenate(P), np.concatenate(V)
# Lifts as mapped in OpenStreetMap: the Barrows triple chair with its towers, the Schnackenberg Poma (really ends at (600, 826); cut short here because the sleigh lands there) and two carpets.
LIFT = ((698., 443.), (689., 511.), (680., 578.), (671., 650.), (655., 767.), (649., 818.), (643., 859.)); POMA = ((535., 451.), (590., 766.)); CARPETS = (((431., 445.), (412., 559.)), ((447., 417.), (433., 422.)))
FACE = np.array([(500, 455), (742, 448), (728, 560), (708, 640), (676, 770), (640, 838), (598, 832), (597, 700), (594, 622), (520, 592), (498, 560)], float)
def inside(poly, s, d):
    s, d = np.asarray(s, float), np.asarray(d, float); c = np.zeros(s.shape, bool)
    for a, b in zip(poly, np.roll(poly, -1, 0)): c ^= ((a[1] > d) != (b[1] > d)) & (s < (b[0] - a[0]) * (d - a[1]) / (b[1] - a[1] + 1e-12) + a[0])
    return c
@once
def facemask(): s = np.arange(S0, S1 + 1, HS); d = np.arange(D0, D1 + 1, HS); return gaussian_filter(inside(FACE, *np.meshgrid(s, d, indexing='ij')).astype(float), 1.8)
def groom(s, d):
    """Groomed 0..1, distance across the groomer's track and distance along it."""
    P, V = runs(); r, i = cKDTree(P).query(np.stack([s, d], -1)); e = np.stack([s, d], -1) - P[i]; ac = e[..., 0] * -V[i, 1] + e[..., 1] * V[i, 0]; al = i * 3. + e[..., 0] * V[i, 0] + e[..., 1] * V[i, 1]; g = ss(r, 13, 9); f = map_coordinates(facemask(), [np.atleast_1d(np.asarray(s, float) - S0) / HS, np.atleast_1d(np.asarray(d, float) - D0) / HS], order=1, mode='nearest').reshape(np.shape(s)); j = np.zeros_like(g)
    for a, wd, *_ in jump_specs(): j = np.maximum(j, ss(cKDTree(resample(a, 2)[0]).query(np.stack([s, d], -1))[0], wd + 4, wd))
    return np.maximum(np.maximum(g, f), j * .999), np.where((f > .02) | (j > .5), s + .13 * d, ac), np.where((f > .02) | (j > .5), d, al)
@once
def woods():
    """Conifer cover 0..1 on the hill side from the January satellite image, on the HS grid."""
    s = np.arange(S0, S1 + 1, HS); d = np.arange(D0, D1 + 1, HS); S, D = np.meshgrid(s, d, indexing='ij'); return ss(lum(S, D), 226, 130) * (rivdist(S, D)[0] > 45) * (D > 215)

# ---- mesh helpers -------------------------------------------------------------------------------------------------
def mesh(col, name, V, polys, mats, mi=None, attrs={}, uv=None, smooth=False):
    """polys: list of (k, 3) or (k, 4) index arrays; attrs: name -> per-vertex array of 1 or 3 floats."""
    me = bpy.data.meshes.new(name); me.vertices.add(len(V)); me.vertices.foreach_set('co', np.asarray(V, 'f').ravel()); polys = [np.asarray(p, 'i') for p in polys if len(p)]; n = sum(map(len, polys)); li = np.concatenate([p.ravel() for p in polys]); sz = np.concatenate([np.full(len(p), p.shape[1], 'i') for p in polys])
    me.loops.add(len(li)); me.loops.foreach_set('vertex_index', li); me.polygons.add(n); me.polygons.foreach_set('loop_start', np.r_[0, np.cumsum(sz)[:-1]].astype('i')); [me.materials.append(m) for m in mats]
    if mi is not None: me.polygons.foreach_set('material_index', np.asarray(mi, 'i'))
    for k, a in attrs.items(): a = np.asarray(a, 'f'); one = a.ndim == 1; t = me.attributes.new(k, 'FLOAT' if one else 'FLOAT_COLOR', 'POINT'); t.data.foreach_set('value' if one else 'color', a if one else np.c_[a, np.ones(len(a), 'f')].astype('f').ravel())
    if uv is not None: me.uv_layers.new(name='UVMap').data.foreach_set('uv', np.asarray(uv, 'f')[li].ravel())
    me.update(calc_edges=True); (me.shade_smooth if smooth else me.shade_flat)(); o = bpy.data.objects.new(name, me); col.objects.link(o); return o
def sheet(col, name, s, d, m, h=functools.partial(H, under=True), attrs=None, skirt=3.):
    """Grid of ground with a skirt so neighbouring patches never show a crack."""
    S, D = np.meshgrid(s, d, indexing='ij'); hh = h(S, D); n, k = S.shape; S, D, hh = (np.pad(a, 1, 'edge') for a in (S, D, hh)); a = attrs(S, D) if attrs else {}; n += 2; k += 2; hh[[0, -1]] -= skirt; hh[1:-1, 0] -= skirt; hh[1:-1, -1] -= skirt; i = np.arange(n * k).reshape(n, k); q = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)
    return mesh(col, name, np.stack([D, S, hh], -1).reshape(-1, 3), [q], [m], attrs={k_: v.ravel() for k_, v in a.items()}, smooth=True)
class Quads:
    """Loose coloured quads (own vertices each) collected into one mesh: position, colour, emission, lamp light, uv."""
    def __init__(s): s.v, s.c, s.e, s.u, s.t = [], [], [], [], []
    def add(s, q, c, e=0., uv=False): q = np.asarray(q, float).reshape(-1, 4, 3); n = len(q); s.v.append(q); s.c.append(np.broadcast_to(np.asarray(c, float).reshape(-1, 1, 3), (n, 4, 3))); s.e.append(np.broadcast_to(np.asarray(e, float).reshape(-1, 1), (n, 4))); s.u.append(np.broadcast_to(np.array([(0, 0), (1, 0), (1, 1), (0, 1)]) if uv else np.full((4, 2), -1.), (n, 4, 2)))
    def tri(s, t, c): t = np.asarray(t, float).reshape(-1, 3, 3); s.add(np.concatenate([t, (t[:, :1] + t[:, 2:]) / 2], 1), c)
    def box(s, o, x, y, z, c, e=0., top=None):
        """Box from corner o along vectors x, y, z (right-handed)."""
        o, x, y, z = (np.asarray(a, float) for a in (o, x, y, z)); s.add([[o, o + x, o + x + z, o + z], [o + x, o + x + y, o + x + y + z, o + x + z], [o + x + y, o + y, o + y + z, o + x + y + z], [o + y, o, o + z, o + y + z]], c, e); s.add([[o + z, o + x + z, o + x + y + z, o + y + z]], c if top is None else top, e if top is None else 0); s.add([[o, o + y, o + x + y, o + x]], c, e)
    def beam(s, a, b, r, c, e=0., top=None):
        a, b = np.asarray(a, float), np.asarray(b, float); z = b - a; w = np.cross(z, (0, 0, 1.)); w = np.array([1., 0, 0]) if np.linalg.norm(w) < 1e-4 * np.linalg.norm(z) + 1e-9 else w / np.linalg.norm(w); u = np.cross(z, w); u /= np.linalg.norm(u); s.box(a - w * r - u * r, w * 2 * r, u * 2 * r, z, c, e, top)
    def done(s, col, name, m, light=True):
        v = np.concatenate(s.v).reshape(-1, 3); n = len(v) // 4; L = np.clip(at(rasters()[1], v[:, 1], v[:, 0]), 0, 3) * np.exp(-np.maximum(0, v[:, 2] - H(v[:, 1], v[:, 0])) / 6.) if light else np.zeros(len(v))
        return mesh(col, name, v, [np.arange(n * 4).reshape(-1, 4)], [m], attrs=dict(c=np.concatenate(s.c).reshape(-1, 3), em=np.concatenate(s.e).ravel(), lit=L), uv=np.concatenate(s.u).reshape(-1, 2))
def picture(name, a):
    n, m = a.shape[:2]; im = bpy.data.images.new(name, m, n, alpha=False); im.colorspace_settings.name = 'Non-Color'; p = np.ones((n, m, 4), 'f'); p[..., :a.shape[2]] = np.clip(a, 0, 1); im.pixels.foreach_set(p.ravel()); im.update(); im.pack(); return im
def nosample(m): m.cycles.emission_sampling = 'NONE'; return m

# ---- materials ----------------------------------------------------------------------------------------------------
def haze(N, sh, k=1 / 24000., c=(.045, .065, .115, 1)):
    """Air between the camera and distant land."""
    d = N.n('CameraData').outputs['View Distance']; f = N.m('SUBTRACT', 1, N.m('EXPONENT', N.m('MULTIPLY', d, -k))); f = N.m('MULTIPLY', f, N.n('LightPath').outputs['Is Camera Ray']); return N.n('MixShader', i0=f, i1=sh, i2=N.n('Emission', Color=c, Strength=1.))
def cheap(N, sh, c=(.80, .85, .93, 1)): return N.n('MixShader', i0=N.n('LightPath').outputs['Is Camera Ray'], i1=N.n('BsdfDiffuse', Color=c), i2=sh)   # bounced light only needs plain snow; Cycles skips the unused branch
def snowfield():
    def f(N):
        g = N.n('NewGeometry').outputs['Position']; p = N.n('SeparateXYZ', Vector=g); uv = N.n('CombineXYZ', X=N.n('MapRange', {'clamp': False}, i0=p.outputs[0], i1=D0, i2=D1).outputs[0], Y=N.n('MapRange', {'clamp': False}, i0=p.outputs[1], i1=S0, i2=S1).outputs[0]); road, L, _ = rasters(); t = N.n('SeparateColor', i0=N.n('TexImage', {'image': picture('townmap', np.stack([road, L / 3, 0 * L], -1)), 'extension': 'EXTEND'}, Vector=uv).outputs[0])
        dist = N.n('CameraData').outputs['View Distance']; close = N.step(dist, 95, 25); mid = N.step(dist, 420, 120); A = lambda k: N.attr(k).outputs['Fac']; gr, ac, al = A('gr'), A('ac'), A('al'); mul = lambda *a: functools.reduce(lambda x, y: N.m('MULTIPLY', x, y), a); add = lambda *a: functools.reduce(lambda x, y: N.m('ADD', x, y), a)
        cord = mul(N.m('SINE', mul(ac, 2 * PI / .21)), .009, close); u = N.m('FRACT', N.m('DIVIDE', add(ac, mul(N.noise(.02, 1, .5, g), 3.)), 5.4)); seam = N.step(N.m('ABSOLUTE', N.m('SUBTRACT', u, .5)), .46, .497); trk = None   # corduroy, groomer passes, ski tracks
        for k, (wd, lam, am) in enumerate(((3.6, 21., .95), (5.3, 34., 1.7), (2.9, 14., .55), (8.3, 60., 2.6))):
            q = N.m('ADD', N.m('DIVIDE', ac, wd), k * .37); fl = N.m('FLOOR', q); r = N.n('TexWhiteNoise', {'noise_dimensions': '2D'}, Vector=N.n('CombineXYZ', X=fl, Y=k * 7.3)).outputs[0]; r2 = N.n('TexWhiteNoise', {'noise_dimensions': '2D'}, Vector=N.n('CombineXYZ', X=fl, Y=k * 7.3 + 91.)).outputs[0]; path = add(mul(N.m('SUBTRACT', r2, .5), .8), mul(N.m('SINE', add(mul(al, 2 * PI / lam), mul(r, 40.), mul(N.noise(.012, 0, .5, g), 9.))), am)); x = mul(N.m('SUBTRACT', N.m('SUBTRACT', q, fl), .5), wd)
            e = N.m('ABSOLUTE', N.m('SUBTRACT', x, path)); ln = N.step(N.m('ABSOLUTE', N.m('SUBTRACT', e, .17)), .13, .04); ln = mul(ln, N.step(r, .38, .5), N.step(N.noise(.035, 2, .5, N.n('VectorMath', {'operation': 'ADD'}, i0=g, i1=(k * 57., 0, 0)).outputs[0]), .4, .52)); trk = ln if trk is None else N.m('MAXIMUM', trk, ln)
        tk = A('tk'); trk = mul(trk, tk, mid, A('sk')); wild = N.m('SUBTRACT', 1, gr); ht = add(mul(cord, tk), mul(seam, tk, .05), mul(trk, -.07), mul(N.noise(.35, 4, .5, g), wild, .55, N.step(dist, 1500, 300)), mul(N.noise(5, 4, .6, g), .03, close)); bmp = N.n('Bump', Strength=.9, Distance=1., Height=ht)
        rd = N.m('MULTIPLY', t.outputs[0], N.step(N.noise(.9, 5, .6, g), .22, .5)); rd = N.step(rd, .18, .75); base = N.mix(N.step(N.noise(.012, 5, .6, g), .3, .7), (.80, .85, .93, 1), (.87, .905, .965, 1)); base = N.mix(mul(N.m('MAXIMUM', trk, mul(seam, tk, .7)), .5), base, (.60, .67, .82, 1)); base = N.mix(mul(rd, .66), base, N.mix(N.noise(3, 4, .6, g), (.17, .175, .19, 1), (.50, .52, .57, 1)))
        b = principled(N, Base_Color=base, Roughness=.6, Normal=bmp, Specular_IOR_Level=.35, Sheen_Weight=.1); em = N.n('Emission', Color=N.mix(1., base, (*WARM, 1), 'MULTIPLY'), Strength=mul(t.outputs[1], 3 * .62)); N.out(cheap(N, haze(N, N.n('AddShader', i0=b, i1=em))))
    return nosample(mat('snowfield', f))
def townmat():
    def f(N):
        c = N.attr('c').outputs['Color']; em = N.attr('em').outputs['Fac']; li = N.attr('lit').outputs['Fac']; s = N.n('SeparateXYZ', Vector=N.n('UVMap').outputs[0]); u, v = s.outputs[0], s.outputs[1]; w = N.m('GREATER_THAN', u, -.5); bar = lambda x, p: N.step(N.m('ABSOLUTE', N.m('SUBTRACT', x, p)), .025, .04)
        g = N.n('NewGeometry').outputs['Position']; mx = lambda *a: functools.reduce(lambda x, y: N.m('MULTIPLY', x, y), a); cl = N.step(N.n('CameraData').outputs['View Distance'], 110, 35); e1 = N.m('ABSOLUTE', N.m('SUBTRACT', u, .5)); room = N.n('MapRange', i0=N.noise(2.6, 3, .6, g), i1=.3, i2=.7, i3=.35, i4=1.25).outputs[0]      # lamps, shelves and curtains hinted behind the panes
        pat = mx(bar(u, .5), bar(v, .55), room, N.m('SUBTRACT', 1, mx(N.step(e1, .28, .36), .45)), N.n('MapRange', i0=v, i1=0., i2=.85, i3=.5, i4=1.2).outputs[0]); e = N.m('MULTIPLY', em, N.m('ADD', N.m('SUBTRACT', 1, w), N.m('MULTIPLY', w, pat)))
        up = N.m('ABSOLUTE', N.n('SeparateXYZ', Vector=N.n('NewGeometry').outputs['Normal']).outputs[2]); lap = mx(N.step(N.m('FRACT', N.m('MULTIPLY', N.n('SeparateXYZ', Vector=g).outputs[2], 4.6)), .13, .0), cl, N.m('LESS_THAN', up, .1), N.m('SUBTRACT', 1, w), .4); base = c; c = N.mix(N.m('MULTIPLY', N.m('LESS_THAN', up, .4), .55), c, N.mix(1., c, N.n('ValToRGB', Fac=N.noise(1.7, 6, .7, g)).outputs[0], 'MULTIPLY')); c = N.mix(lap, c, (.01, .01, .01, 1))
        b = principled(N, Base_Color=c, Roughness=.75, Specular_IOR_Level=.3); a = N.n('AddShader', i0=N.n('Emission', Color=base, Strength=e), i1=N.n('Emission', Color=N.mix(1., c, (*WARM, 1), 'MULTIPLY'), Strength=N.m('MULTIPLY', li, .5))); N.out(haze(N, N.n('AddShader', i0=b, i1=a)))
    return nosample(mat('townmat', f))
def bark(c, sn=.45): return mat(f'bark{c}', lambda N: N.out(N.n('MixShader', i0=N.step(N.n('SeparateXYZ', Vector=N.n('NewGeometry').outputs['Normal']).outputs[2], sn, sn + .3), i1=principled(N, Base_Color=(*c, 1), Roughness=.9), i2=principled(N, Base_Color=(*SNOWC, 1), Roughness=.6))))
def needles():
    def f(N): r = N.n('ObjectInfo').outputs['Random']; c = N.mix(r, (.012, .030, .018, 1), (.030, .052, .026, 1)); N.out(haze(N, principled(N, Base_Color=c, Roughness=.7, Specular_IOR_Level=.3)))
    return mat('needles', f)
def treesnow(): return mat('treesnow', lambda N: N.out(haze(N, principled(N, Base_Color=(.80, .85, .93, 1), Roughness=.6, Specular_IOR_Level=.3))))

# ---- trees --------------------------------------------------------------------------------------------------------
def spruce(seed, h=14., load=1.):
    """Snow-laden subalpine fir: whorls of drooping boughs, each a spine with side twigs and a lumpy pad of snow. No alpha maps."""
    R = np.random.default_rng(seed); V, F, M = [], [], []; n = [0]
    def put(v, f, m): V.append(v); F.append(np.asarray(f) + n[0]); M.append(np.full(len(f), m)); n[0] += len(v)
    a = np.arange(6) * PI / 3; r = np.r_[np.full(6, .017 * h), np.full(6, .01)]; put(np.c_[np.tile(np.cos(a), 2) * r, np.tile(np.sin(a), 2) * r, np.repeat([-.6, h * .97], 6)], [(i, (i + 1) % 6, 6 + (i + 1) % 6, 6 + i) for i in range(6)], 2); W = int(h * 2.3); lean = R.uniform(-.012, .012, 2) * h
    for k in range(W):
        t = (k + R.uniform(0, .6)) / W; z = h * (.985 - .90 * t ** .92); L = h * (.012 + .165 * t ** .8) * (1 - .35 * ss(t, .86, 1.)); nb = int(4 + 4.5 * t); ph = R.uniform(0, 6.3); z0 = z
        for b in range(nb):
            z = z0 + R.uniform(-.5, .5) * h * .9 / W; an = ph + 2 * PI * (b + R.uniform(-.3, .3)) / nb; l = L * R.uniform(.72, 1.15); up = .35 - .75 * t; dr = R.uniform(.22, .45) * (.5 + .7 * t); q = np.linspace(0, 1, 5); x = l * q; zz = l * (up * q - dr * q ** 2 * 1.3 + .22 * q ** 4); o = np.array([math.cos(an), math.sin(an), 0]); sd = np.array([-o[1], o[0], 0]); c = o * x[:, None] + np.array([0, 0, 1.]) * (z + zz)[:, None] + np.r_[lean, 0] * (z / h) ** 2; m = max(3, int(l / .19)); tv, tf = [], []
            for i in range(m):                                  # side twigs, alternating, shorter to the tip, hanging a little
                f = (i + .7) / m; p = np.array([np.interp(f, q, c[:, j]) for j in range(3)])
                for g in (-1, 1): ln = l * .46 * (1 - .72 * f) * R.uniform(.7, 1.2) + .06; e = p + o * ln * .62 + sd * g * ln * .72 + np.array([0, 0, -ln * R.uniform(.12, .5)]); w = .05 + .05 * l ** .5; j = len(tv); tv += [p - o * w, p + o * w, e + np.array([0, 0, .015]), p + np.array([0, 0, -w * 1.5])]; tf += [(j, j + 1, j + 2), (j + 1, j + 3, j + 2)]
            put(np.array(tv), tf, 0)
            if load and l > .25:                                 # snow pad, domed, following the bough
                wd = l * .30 * load; ro = [(q_, w_, h_) for q_, w_, h_ in ((.12, .25, .3), (.4, 1., .85), (.72, .9, .9), (1.02, .22, .25))]; pv = []
                for q_, w_, h_ in ro: p = np.array([np.interp(q_, q, c[:, j]) for j in range(3)]); w = wd * w_ * R.uniform(.6, 1.25); hh = (.05 + .10 * l ** .7) * h_ * load * R.uniform(.5, 1.4); pv += [p - sd * w + (0, 0, -.35 * w), p - sd * w * .5 + (0, 0, hh * .8), p + sd * w * .5 + (0, 0, hh * .8), p + sd * w + (0, 0, -.35 * w)]
                put(np.array(pv), [(4 * i + j, 4 * i + j + 1, 4 * i + j + 5, 4 * i + j + 4) for i in range(3) for j in range(3)], 1)
    return np.concatenate(V), F, np.concatenate(M)
def bare(seed, h=12., spread=.55, depth=5):
    """Leafless aspen or cottonwood."""
    R = np.random.default_rng(seed); V, F = [], []
    def go(p, d, l, r, k):
        e = p + d * l; w = np.cross(d, (.3, .2, 1.)); w /= np.linalg.norm(w); u = np.cross(d, w); j = len(V)
        for c, rr in ((p, r), (e, r * .68)): V.extend(c + (w * math.cos(a) + u * math.sin(a)) * rr for a in (0, 2.094, 4.189))
        F.extend([(j, j + 1, j + 4, j + 3), (j + 1, j + 2, j + 5, j + 4), (j + 2, j, j + 3, j + 5)])
        if k: 
            for i in range(3 if k > 1 else 4): q = d + (w * math.cos(a := R.uniform(0, 6.3)) + u * math.sin(a)) * R.uniform(.35, 1.) * spread * 1.5 * (i > 0 or k < depth) + (0, 0, .12); go(p + d * l * (1 if i == 0 else R.uniform(.55, 1.)), q / np.linalg.norm(q), l * R.uniform(.55, .82), max(.008, r * (.68 if i == 0 else .5)), k - 1)
    go(np.array([0, 0, -.4]), np.array([0, 0, 1.]), h * .30, h * .013, depth); return np.array(V), [np.array(F)], np.zeros(len(F), int)
@once
def species():
    """Hidden source meshes for the instancer."""
    c = bpy.data.collections.new('tree_sources'); o = {}; ev = [needles(), treesnow(), bark((.07, .05, .04))]
    for i in range(4): V, F, M = spruce(i, load=(1., 1.15, .8, 1.)[i]); tri = [np.concatenate([f for f in F if f.shape[1] == k]) for k in (3, 4)]; mi = np.concatenate([np.concatenate([np.full(len(f), m[0]) for f, m in zip(F, np.split(M, np.cumsum([len(f) for f in F])[:-1])) if f.shape[1] == k]) for k in (3, 4)]); o[f'spruce{i}'] = mesh(c, f'spruce{i}', V, tri, ev, mi, smooth=True)
    for i, (k, h, sp, b) in enumerate((('aspen', 11, .34, (.42, .40, .34)), ('aspen', 13, .30, (.36, .34, .29)), ('cotton', 14, .62, (.10, .083, .07)), ('cotton', 12, .55, (.13, .105, .085)))): V, F, M = bare(20 + i, h, sp); o[f'{k}{i % 2}'] = mesh(c, f'{k}{i % 2}', V, F, [bark(b)], M)
    return o
def scatter(col, name, kind, P, h, base, seed=0):
    """Instances every tree of the given kinds at points P (x, y, z) with heights h; one lightweight object per variant."""
    R = np.random.default_rng(seed); src = [o for k, o in species().items() if k.startswith(kind)]; v = R.integers(0, len(src), len(P)); out = []
    for i, o in enumerate(src):
        m = v == i
        if not m.any(): continue
        n = int(m.sum()); me = bpy.data.meshes.new(f'{name}{i}'); me.vertices.add(n); me.vertices.foreach_set('co', np.asarray(P[m], 'f').ravel()); s = h[m] / base; a = me.attributes.new('scl', 'FLOAT_VECTOR', 'POINT'); w = R.uniform(.85, 1.2, n); a.data.foreach_set('vector', np.c_[s * w, s * w, s].astype('f').ravel()); a = me.attributes.new('rot', 'FLOAT_VECTOR', 'POINT'); a.data.foreach_set('vector', np.c_[R.normal(0, .02, (n, 2)), R.uniform(0, 6.3, n)].astype('f').ravel())
        q = bpy.data.objects.new(me.name, me); col.objects.link(q); g = bpy.data.node_groups.new(f'scatter_{o.name}_{name}', 'GeometryNodeTree'); g.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); g.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry'); nn = g.nodes.new; I, O, IP, OI = nn('NodeGroupInput'), nn('NodeGroupOutput'), nn('GeometryNodeInstanceOnPoints'), nn('GeometryNodeObjectInfo'); OI.inputs['Object'].default_value = o; OI.inputs['As Instance'].default_value = True
        for k, sock in (('scl', 'Scale'), ('rot', 'Rotation')): A = nn('GeometryNodeInputNamedAttribute'); A.data_type = 'FLOAT_VECTOR'; A.inputs['Name'].default_value = k; g.links.new(next(x for x in A.outputs if x.enabled and x.name == 'Attribute'), IP.inputs[sock])
        g.links.new(I.outputs[0], IP.inputs['Points']); g.links.new(OI.outputs['Geometry'], IP.inputs['Instance']); g.links.new(IP.outputs[0], O.inputs[0]); q.modifiers.new('scatter', 'NODES').node_group = g; out.append(q)
    return out
def jitter(s0, s1, d0, d1, step, seed): R = np.random.default_rng(seed); S, D = np.meshgrid(np.arange(s0, s1, step), np.arange(d0, d1, step), indexing='ij'); return S.ravel() + R.uniform(-.5, .5, S.size) * step, D.ravel() + R.uniform(-.5, .5, S.size) * step, R

# ---- the hill -----------------------------------------------------------------------------------------------------
LANDING = [(617, 728), (605.5, 768), (601, 792), (602, 808), (607, 820), (621, 838), (634, 852)]      # the end of the route in journey.W, as (s, d), and a little beyond
def gattr(S, D):
    g, a, l = groom(S, D); j = np.zeros(S.shape, bool)      # no corduroy or tracks across the seams where one run's coordinates meet another's
    for q in (a, l):
        for ax in (0, 1): e = np.abs(np.diff(q, axis=ax)) > 9; j |= np.pad(e, [(0, int(k == ax)) for k in (0, 1)]) | np.pad(e, [(int(k == ax), 0) for k in (0, 1)])
    P = resample(np.array(LANDING, float), 1.)[0]; r = cKDTree(P).query(np.stack([S, D], -1))[0]      # no ski tracks where the sleigh lands: one pair ran on ahead of the team and looked like its own trail
    return dict(sk=ss(r, 7., 13.), gr=g, ac=a, al=l, tk=g * (1 - np.clip(gaussian_filter(maximum_filter(j, 3).astype(float), .7) * 1.6, 0, 1)))
def hill(col):
    d = np.unique(np.r_[60, 66, 73, 74.1, np.arange(77, 108, 3), np.arange(108, 204, 1.5), np.arange(204, 1150.1, 2.5), 1150]); return sheet(col, 'hill', np.arange(100, 1250.1, 2.5), d, snowfield(), attrs=gattr)
def clear(s, d):
    P = np.r_[np.array([p[:2] for p in poles()]), resample(LIFT, 4)[0], resample(POMA, 4)[0], *[resample(c, 4)[0] for c in CARPETS]]; I = np.concatenate([resample([e[4], e[0][0]], 3)[0] for e in jump_specs()]); return (groom(s, d)[0] < .15) & (cKDTree(I).query(np.stack([s, d], -1))[0] > 13) & (at(rasters()[2], s, d) < .3) & (cKDTree(P).query(np.stack([s, d], -1))[0] > 8)
def forest(col):
    """Conifers where the satellite sees them, thin aspens at the edges, cottonwoods along the Yampa."""
    s, d, R = jitter(S0 + 20, S1 - 20, 215, D1 - 5, 3.6, 1); w = map_coordinates(woods(), [(s - S0) / HS, (d - D0) / HS], order=1); k = (R.random(len(s)) < w * .95) & clear(s, d); s, d, w = s[k], d[k], w[k]; h = (8 + 9 * R.random(len(s)) ** 1.2) * (.72 + .4 * w); h[np.hypot(s - 593.8, d - 788.6) < 1.5] = .01      # this one stood 7 m from the camera at 228 s and showed its coarse sheets; kept as a buried twig, so that all others stay as they are
    scatter(col, 'fir', 'spruce', np.c_[d, s, H(s, d) - .1], h, 14.); n = len(s)
    s, d, R = jitter(S0 + 20, S1 - 20, 215, D1 - 5, 7., 2); w = map_coordinates(gaussian_filter(woods(), 6), [(s - S0) / HS, (d - D0) / HS], order=1); k = (R.random(len(s)) < .5 * ss(w, .03, .2) * ss(w, .7, .3)) & clear(s, d); s, d = s[k], d[k]; scatter(col, 'asp', 'aspen', np.c_[d, s, H(s, d) - .1], R.uniform(6, 12, len(s)), 12., 3); n += len(s)
    p = yampa()[0]; i = R.integers(3, len(p) - 3, 3000); v = p[i + 2] - p[i - 2]; v /= np.hypot(*v.T)[:, None]; o = yampa()[1][i] + 3.5 + 13 * R.random(len(i)) ** 1.6; q = p[i] + np.c_[-v[:, 1], v[:, 0]] * (o * R.choice([-1, 1], len(i)))[:, None]; k = clear(q[:, 0], q[:, 1]) & (rivdist(q[:, 0], q[:, 1])[0] > 2.5) & (np.sin(q[:, 0] / 31) + np.sin(q[:, 0] / 12 + 2) > -.9); s, d = q[k].T
    c = R.random(len(s)) < .8; scatter(col, 'cot', 'cotton', np.c_[d, s, H(s, d) - .1][c], R.uniform(6, 15, c.sum()), 13., 4); scatter(col, 'rfir', 'spruce', np.c_[d, s, H(s, d) - .1][~c], R.uniform(5, 11, (~c).sum()), 14., 5); return n + len(s)
def poles():
    """Floodlight poles: (s, d, aim s, aim d, real light?)."""
    P = [(s, d, s - 62 + max(0, d - 640) * .06, d + 8, 30000) for s, d in ((706, 455), (714, 500), (712, 545), (706, 590), (696, 635), (688, 680), (678, 725), (668, 770), (664, 812))] + [(s, d, s + 44, d + 10, 24000) for s, d in ((583, 475), (581, 520), (579, 565), (577, 610), (578, 655), (572, 700), (573, 745), (573, 788))] + [(520, 470, 552, 480, 0), (520, 530, 550, 540, 0), (524, 590, 552, 598, 0), (770, 440, 735, 470, 0)]
    P += [(492, 440, 476, 452, 0), (489, 480, 474, 492, 0), (487, 520, 471, 528, 0), (484, 560, 468, 566, 0), (483, 600, 468, 606, 0), (479, 640, 467, 645, 0), (437, 466, 460, 478, 0), (435, 515, 457, 520, 0), (432, 566, 452, 570, 0), (522, 505, 504, 513, 0), (520, 558, 502, 566, 0), (517, 612, 499, 618, 0)]
    q = next(q for r, q in lines('land', ('downhill',)) if r['name'] == 'Mile Run'); q, t = resample(q, 1); v = np.gradient(q, axis=0)
    for i in range(70, len(q) - 20, 52): n = np.array([-v[i, 1], v[i, 0]]) / np.hypot(*v[i]); c = q[i] + n * 12; P.append((*c, *(q[min(len(q) - 1, i + 14)]), 11000))
    return P
# Light over the jumps: lines (s, d) along which soft lamps hang, and their strength; the masts there are only seen.
JUMPLIGHT = (([(492, 436), (487, 520), (484, 600), (490, 668)], 4200), ([(453, 440), (450, 500), (447, 560), (453, 618)], 3800), ([(522, 450), (520, 540), (517, 640)], 4600), ([(428, 446), (425, 520)], 2200))
def lights(col, power=1.):
    """Night skiing: masts with warm-white floods along the face, the jumps and Mile Run. One real spot per mast."""
    B = Quads(); g = (.12, .11, .10); n = 0; ps = poles()
    def spot(s, d, a, b, h, watt, wide=112):
        L = bpy.data.lights.new('flood', 'SPOT'); L.energy = watt * power; L.color = FLOOD; L.spot_size = math.radians(wide); L.spot_blend = 1.; L.shadow_soft_size = 1.2; e = bpy.data.objects.new('flood', L); p = Vector((d, s, h)); e.location = p; e.rotation_euler = (Vector((b, a, float(H(a, b)))) - p).to_track_quat('-Z', 'Y').to_euler(); col.objects.link(e)
    for row in (ps[:9], ps[9:17]):          # the two mast lines of the open face: the light is spread along the line, high and wide, so the pools run into one another instead of scalloping
        q, t = resample([p[:2] for p in row], 20.); T = np.r_[0, np.cumsum(np.hypot(*np.diff(np.array([p[:2] for p in row]), axis=0).T))]; f = lambda k: np.interp(t, T, [p[k] for p in row])
        for (s, d), a, b, w in zip(q, f(2), f(3), f(4)): spot(s, d, s + (a - s) * .6, d + (b - d) * .6, float(H(s, d)) + 60., w * len(row) / len(q), 150); n += 1      # high, wide and aimed close in: the light fades out over 60 m behind the masts; from 34 m it ended within 20 m, a hard edge seen from town
    for ln, w in JUMPLIGHT:                 # the same for the landings, fading out at both ends
        q, u = resample(ln, 18.); u = u / u[-1]
        for (s, d), x in zip(q, u): spot(s, d, s, d + 4, float(H(s, d)) + 34., w * (.3 + .7 * float(ss(x, 0, .45) * ss(x, 1.05, .75))), 140); n += 1
    for i, (s, d, a, b, real) in enumerate(ps):
        z = float(H(s, d)); t = z + (11. if (s, d) == (572, 700) else 14.5);        # this one is lower: its lamps shone over the crest right behind Santa in the resting picture
        v = np.array([b - d, a - s]); v = v / np.hypot(*v); w = np.array([-v[1], v[0]]); B.beam((d, s, z - 1), (d, s, t), .13, g); B.beam((d - w[0] * 1.5, s - w[1] * 1.5, t - .3), (d + w[0] * 1.5, s + w[1] * 1.5, t - .3), .06, g)
        for k in (-1.2, 0, 1.2): o = np.array([d + w[0] * k + v[0] * .15, s + w[1] * k + v[1] * .15, t - .25]); X = np.r_[w, 0] * .55; Y = np.r_[v * .77, -.64] * .16; U = np.cross(X, Y); U = U / np.linalg.norm(U) * .45; B.box(o - X / 2 - U / 2, X, Y, U, g); q = o + Y * 1.06; B.box(q - X / 2 - U / 2, X, Y * 1.2, U, FLOOD, 22.)      # a lit block, not a flat panel: seen edge-on a panel is thinner than a pixel and blinks
        if real and i > 16: spot(s + v[1] * .6, d + v[0] * .6, a, b, t + 7., real); n += 1
    B.done(col, 'masts', townmat(), False); return n
CHAIRS, STEP = 60, 10                     # chairs on the rope; places each moves on during the resting shot, so that its last picture is its first
@functools.lru_cache(None)
def lift_rope():
    """The chairlift's rope as one closed line P (x, y, z): up on one side, round the top wheel, down on the other, round the bottom wheel; l = length along it.
    Also where the towers stand along it (at) and what jumps() needs to build them."""
    ts, td = np.array(LIFT).T; n = len(ts); (sa, da), (sb, db) = LIFT[0], LIFT[-1]; t = (td - da) / (db - da); g = H(ts, td); tz = g + np.r_[4.6, np.full(n - 2, 10.5), 4.6]; gau = 2.6; lx = np.array([db - da, sb - sa]) / math.hypot(db - da, sb - sa); px = np.array([-lx[1], lx[0]])
    k = [round(w) for w in np.diff(td)]; fr = np.r_[np.concatenate([i + np.arange(m) / m for i, m in enumerate(k)]), n - 1]; at = np.r_[0, np.cumsum(k)]; zz = np.interp(fr, np.arange(n), tz) - np.diff(td)[np.minimum(fr.astype(int), n - 2)] * .018 * np.sin(PI * (fr % 1)); cd, cs = np.interp(fr, np.arange(n), td), np.interp(fr, np.arange(n), ts); zz = gaussian_filter1d(np.maximum(zz, H(cs, cd) + 4.2), 1.3, mode='nearest')      # a point every metre, rounded over the towers as the row of wheels there does
    side = lambda o: np.c_[cd + px[0] * o, cs + px[1] * o, zz]; a = np.linspace(0, PI, 25)[1:-1, None]; turn = lambda d, s, z, o: np.c_[np.array([d, s]) + gau * o * (px * np.cos(a) + lx * np.sin(a)), np.full(len(a), z)]
    P = np.r_[side(gau), turn(db, sb, zz[-1], 1), side(-gau)[::-1], turn(da, sa, zz[0], -1), side(gau)[:1]]; l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; m = len(cd); return dict(ts=ts, td=td, g=g, tz=tz, lx=lx, px=px, gau=gau, n=n, P=P, l=l, at=np.sort(np.r_[l[at[1:-1]], l[(2 * m + len(a) - 1) - at[1:-1]]]))
def chairmat():
    """Paint that travels with the chair: nothing in it depends on the place in the world."""
    return mat('chairmat', lambda N: N.out(haze(N, principled(N, Base_Color=N.attr('c').outputs['Color'], Roughness=.6, Specular_IOR_Level=.35))))
def lift_chairs():
    """Collection 'lift_chairs': CHAIRS triple chairs, copies of three meshes (bare seat, thin snow, deep snow). It is hidden from renders, so every picture
    of the still town is without them; liftlayer.py draws them. A chair's own axes: grip at 0, y = the way it travels and faces, x = its right."""
    C = bpy.data.collections.get('lift_chairs') or bpy.data.collections.new('lift_chairs')
    if C.name not in bpy.context.scene.collection.children: bpy.context.scene.collection.children.link(C)
    C.hide_render = True; steel, dark, pad = (.20, .21, .22), (.05, .05, .055), (.035, .06, .05); w = .88; M = []
    for sn in (0, .05, .11):
        B = Quads(); line = lambda q, r, c: [B.beam(a, b, r, c) for a, b in zip(q[:-1], q[1:])]; B.box((-.05, -.14, -.06), (.1, 0, 0), (0, .28, 0), (0, 0, .13), dark)
        line([(-.02, 0, 0), (-.20, 0, -.10), (-.22, 0, -.55), (0, 0, -.92), (0, 0, -1.62)], .038, steel); line([(-w, -.16, -2.74), (-w, -.10, -1.78), (-w + .14, -.05, -1.62), (w - .14, -.05, -1.62), (w, -.10, -1.78), (w, -.16, -2.74)], .030, steel)
        B.box((-w, -.16, -2.80), (2 * w, 0, 0), (0, .56, .05), (0, 0, .08), pad); B.box((-w, -.24, -2.66), (2 * w, 0, 0), (0, .06, .01), (0, -.13, .46), pad); [B.beam((x, -.16, -2.76), (x, -.36, -2.22), .022, steel) for x in (-w / 3, w / 3)]
        line([(-w + .05, -.13, -2.15), (-w + .05, -.50, -1.86), (w - .05, -.50, -1.86), (w - .05, -.13, -2.15)], .02, steel)      # the safety bar, swung up behind
        if sn: B.box((-w + .04, -.12, -2.73), (2 * w - .08, 0, 0), (0, .47, .045), (0, 0, sn), SNOWC); B.box((-w + .02, -.39, -2.205), (2 * w - .04, 0, 0), (0, .10, 0), (0, 0, sn * .7), SNOWC); B.box((-w + .16, -.085, -1.59), (2 * w - .32, 0, 0), (0, .07, 0), (0, 0, sn * .5), SNOWC)
        B.done(C, f'liftchair{len(M)}', chairmat()); o = C.objects[-1]; M.append(o.data); bpy.data.objects.remove(o)
    for i in range(CHAIRS): o = bpy.data.objects.new(f'liftchair.{i:02d}', M[(2, 1, 2, 0, 2, 1, 1, 2, 0, 1)[i % STEP]]); o.rotation_mode = 'QUATERNION'; o['chair'] = i; C.objects.link(o)      # the pattern repeats every STEP chairs, like everything that tells two chairs apart
    lift_pose(0.)
def lift_places(t):
    """Where all chairs are at film second t: place of the grip, heading, sideways sway, nod (radians). The picture at t and at t + 60 is the same: every chair stands where the
    one STEP places ahead stood, and what differs between chairs depends on i % STEP. 15.0 m apart, 2.5 m/s, one every 6 s."""
    from journey import LOOP
    T = 60.; R = lift_rope(); P, l = R['P'], R['l']; k = (t - LOOP[0]) / T; gap = l[-1] / CHAIRS; v = STEP * gap / T; i = np.arange(CHAIRS); u = (i + STEP * k) % CHAIRS * gap; p = np.stack([np.interp(u, l, P[:, j]) for j in range(3)], 1)
    f = np.stack([np.interp((u + .4) % l[-1], l, P[:, j]) - np.interp((u - .4) % l[-1], l, P[:, j]) for j in (0, 1)], 1); r = np.random.default_rng(4).uniform(0, 2 * PI, (3, STEP))[:, i % STEP]; w = 2 * PI * k
    x = (u[:, None] - R['at'][None]) % l[-1]; bump = (np.exp(-x / (4.5 * v)) * np.sin(2 * PI * x / (3.3 * v))).sum(1)      # a push at every tower that dies away behind it
    return p, np.arctan2(-f[:, 0], f[:, 1]), np.radians(.45 * np.sin(17 * w + r[0]) + .3 * np.sin(20 * w + r[1])), np.radians(.25 * np.sin(18 * w + r[2]) + 1.3 * bump)
def lift_pose(t):
    """Puts all chairs where they are at film second t; they hang plumb but for a slight sway."""
    from mathutils import Matrix
    p, yaw, sway, nod = lift_places(t)
    for o in bpy.data.collections['lift_chairs'].objects:
        i = o['chair']; q = (Matrix.Rotation(yaw[i], 3, 'Z') @ Matrix.Rotation(nod[i], 3, 'X') @ Matrix.Rotation(sway[i], 3, 'Y')).to_quaternion(); q.make_compatible(o.rotation_quaternion); o.location = p[i]; o.rotation_quaternion = q
def jumps(col):
    """The five ski jumps with inrun, take-off and start house, judges' tower, Howelsen Lodge, chairlift, Poma and carpets."""
    B = Quads(); wood, dark, pale, steel = (.16, .095, .055), (.05, .038, .03), (.42, .33, .24), (.16, .17, .18)
    for ln, wd, lip, prof, top, half, kp in jump_specs():
        big = kp > 50
        n = 46; d = np.linspace(lip - 2, top[1], n); s = np.interp(d, (lip, top[1]), (ln[0, 0], top[0])); z = H(s, d) + .32; z[:3] = z[2] - .19 * (np.arange(2, -1, -1)) * (d[1] - d[0]); L = np.c_[d, s - half, z]; R_ = np.c_[d, s + half, z]
        q = lambda a, b, c, e: np.stack([a, b, c, e], 1); up = np.array([0, 0, 1.]); B.add(q(L[:-1], L[1:], R_[1:], R_[:-1])[:, ::-1], SNOWC); B.add(q(L[:-1] - up * .35, L[1:] - up * .35, R_[1:] - up * .35, R_[:-1] - up * .35), wood)
        for E, o in ((L, -1), (R_, 1)):                          # low side boards standing on the ground, snow-capped, with a string of lights
            y = np.array([0, o * .1, 0]); B.add(q(E[:-1] - up * .7, E[1:] - up * .7, E[1:] + up * .38, E[:-1] + up * .38), pale); B.add(q(E[:-1] + y - up * .7, E[1:] + y - up * .7, E[1:] + y + up * .38, E[:-1] + y + up * .38)[:, ::-1], wood); B.add(q(E[:-1] + up * .38 - y * .3, E[1:] + up * .38 - y * .3, E[1:] + y * 1.3 + up * .38, E[:-1] + y * 1.3 + up * .38)[:, ::-o], SNOWC)
            for i in range(n - 1): p = (E[i] + E[i + 1]) / 2 + y * 1.4 + up * .3; B.box(p - .05, (.1, 0, 0), (0, .1, 0), (0, 0, .1), (1, .8, .5), 14.)
        for k in (-.55, .55): c = np.c_[d, s + k, z + .02]; w = np.array([0, .09, 0]); B.add(q(c[:-1] - w, c[1:] - w, c[1:] + w, c[:-1] + w)[:, ::-1], (.55, .66, .85))   # iced inrun grooves
        e = np.array([lip - 2, s[0], z[0]]); g0 = float(H(s[0], lip - 2)); B.box((lip - 1.8, s[0] - half - .1, g0 - 1), (1.6, 0, 0), (0, 2 * half + .2, 0), (0, 0, z[0] - .36 - g0 + 1), wood)
        for dd, cc in ((lip - .63 * kp, (.03, .10, .5)), (lip - .8 * kp, (.03, .10, .5)), (lip - .94 * kp, (.6, .03, .02)), (lip - 1.06 * kp, (.02, .07, .03))):   # hill lines and pine-twig marks across the landing
            ds = np.linspace(-wd * .8, wd * .8, 25); sc = float(np.interp(dd, ln[::-1, 1], ln[::-1, 0])) + ds; a = np.c_[np.full(25, dd - .25), sc, H(sc, dd - .25) + .2]; b = np.c_[np.full(25, dd + .25), sc, H(sc, dd + .25) + .2]; B.add(q(a[:-1], b[:-1], b[1:], a[1:]), cc)
        if not big: continue
        td, ts = top[1], top[0] + half + 1.2; g0 = float(np.min(H([ts, ts + 3], [td - 3, td])))       # a small start hut beside the top of the track, on the ground
        B.box((td - 3, ts, g0 - .5), (3.4, 0, 0), (0, 3, 0), (0, 0, 3.2), wood); B.add([[(td - 3.03, ts + 2.2, g0 + 1.1), (td - 3.03, ts + .8, g0 + 1.1), (td - 3.03, ts + .8, g0 + 2.1), (td - 3.03, ts + 2.2, g0 + 2.1)]], (1, .66, .33), 3.2, True); B.box((td - 3.5, ts - .4, g0 + 2.7), (4.4, 0, 0), (0, 3.8, 0), (0, 0, .4), SNOWC)
    # judges' tower on its real footprint between the two hills
    s, d = 443.5, 545.; g = float(H(s, d)); fl = 3.; X, Y = np.array([7.4, 0, 0]), np.array([0, 4.6, 0]); w = lambda *q: B.add([q], (1, .72, .42), 2.6, True)
    for k in range(4):
        z0 = g + 1.5 + k * fl; B.box((d, s, z0), X, Y, (0, 0, fl - .25), (.20, .21, .22) if k % 2 else (.13, .15, .16)); B.box((d - .5, s - .5, z0 + fl - .25), X + (1, 0, 0), Y + (0, 1, 0), (0, 0, .25), pale, top=SNOWC); lo, hi = z0 + .95, z0 + 2.3; [w((d + .6 + i * 2.3 + 1.7, s + 4.63, lo), (d + .6 + i * 2.3, s + 4.63, lo), (d + .6 + i * 2.3, s + 4.63, hi), (d + .6 + i * 2.3 + 1.7, s + 4.63, hi)) for i in range(3)]; [w((d - .03, s + 2.1 + i * 2.1, lo), (d - .03, s + .5 + i * 2.1, lo), (d - .03, s + .5 + i * 2.1, hi), (d - .03, s + 2.1 + i * 2.1, hi)) for i in range(2)]
    B.box((d, s, g - 2), X, Y, (0, 0, 3.6), dark)
    lodge(B)
    # chairlift: bull wheels, towers and rope; the chairs are things of their own, see lift_chairs
    R = lift_rope(); ts, td, g, tz, lx, px, gau, n = (R[k] for k in ('ts', 'td', 'g', 'tz', 'lx', 'px', 'gau', 'n'))
    for i in range(1, n - 1): B.beam((td[i], ts[i], g[i] - 1), (td[i], ts[i], tz[i] + .6), .28, steel); B.beam((td[i] - px[0] * 3.1, ts[i] - px[1] * 3.1, tz[i] + .35), (td[i] + px[0] * 3.1, ts[i] + px[1] * 3.1, tz[i] + .35), .15, steel, top=SNOWC); [B.beam((td[i] + px[0] * k - lx[0] * 1.3, ts[i] + px[1] * k - lx[1] * 1.3, tz[i] + .1), (td[i] + px[0] * k + lx[0] * 1.3, ts[i] + px[1] * k + lx[1] * 1.3, tz[i] + .1), .13, dark) for k in (-gau, gau)]
    [B.beam(a, b, .035, dark) for a, b in zip(R['P'][:-1], R['P'][1:])]
    for (s, d), sg in ((LIFT[0], -1), (LIFT[-1], 1)): g0 = float(H(s, d)); a = 2 * PI * np.arange(16) / 16; r = np.c_[d + 2.6 * np.cos(a), s + 2.6 * np.sin(a), np.full(16, g0 + 4.4)]; r2 = np.roll(r, -1, 0); B.add(q_(r, r2, r2 + up * .3, r + up * .3), steel); B.beam((d, s, g0 - 1), (d, s, g0 + 5.2), .4, steel); B.box((d - 3, s - 1.6, g0 + 5), (6, 0, 0), (0, 3.2, 0), (0, 0, 1.4), (.05, .10, .08), top=SNOWC); B.box((d + sg * 7 - 1.6, s - 6, g0 - 1), (3.2, 0, 0), (0, 3, 0), (0, 0, 3.6), wood, top=SNOWC); B.add([[(d + sg * 7 - 1.63, s - 3.5, g0 + 1), (d + sg * 7 - 1.63, s - 5.5, g0 + 1), (d + sg * 7 - 1.63, s - 5.5, g0 + 2.1), (d + sg * 7 - 1.63, s - 3.5, g0 + 2.1)]], (1, .7, .4), 3., True)
    # Poma: single posts with a crossarm, two ropes, sticks with a platter on the way up
    a, b = np.array(POMA); L = math.hypot(*(b - a)); v = (b - a) / L; w = np.array([v[1], -v[0]]); f = lambda x, o: a + v * x + w * o; m = 9; X = np.linspace(0, L, m); zt = np.array([float(H(*f(x, 0))) for x in X]) + np.r_[3.6, np.full(m - 2, 6.2), 3.6]; P3 = lambda x, o, z: (f(x, o)[1], f(x, o)[0], z); hz = lambda x: float(np.interp(x, X, zt) - .7 * math.sin(PI * ((x / L * (m - 1)) % 1)))
    for x, z in zip(X, zt): B.beam(P3(x, 0, z - 7.4), P3(x, 0, z), .13, steel); B.beam(P3(x, -.9, z), P3(x, .9, z), .07, steel, top=SNOWC)
    for o in (-.8, .8):
        x = np.linspace(0, L, 65); [B.beam(P3(p, o, hz(p)), P3(e, o, hz(e)), .025, dark) for p, e in zip(x[:-1], x[1:])]
        for p in np.arange(9, L - 6, 13): z = hz(p); B.beam(P3(p, o, z), P3(p - 1., o, z - 2.3), .025, steel); B.box(np.array(P3(p - 1., o, z - 2.4)) - .16, (.32, 0, 0), (0, .32, 0), (0, 0, .06), dark)
    s, d = POMA[0]; g0 = float(H(s, d)); B.box((d - 6, s - 1.5, g0 - 1), (3, 0, 0), (0, 3, 0), (0, 0, 3.5), wood, top=SNOWC)
    for (s0, d0), (s1, d1) in CARPETS:                       # carpets: a dark belt between two low snow-dusted side boards
        q = resample([(s0, d0), (s1, d1)], 4)[0]; u = np.array([s1 - s0, d1 - d0]) / math.hypot(s1 - s0, d1 - d0); w = np.array([-u[1], u[0]]); z = H(q[:, 0], q[:, 1]) + .22; e = [np.c_[(q + w * o)[:, ::-1], z] for o in (-.45, .45)]; A = q_(e[0][:-1], e[0][1:], e[1][1:], e[1][:-1]); A = A if np.cross(A[0, 1] - A[0, 0], A[0, 2] - A[0, 0])[2] > 0 else A[:, ::-1]; B.add(A, (.07, .07, .08))
        for y in e: [B.beam(p - up * .25, r - up * .25, .13, steel, top=SNOWC) for p, r in zip(y[:-1], y[1:])]
    B.done(col, 'jumps', townmat()); lift_chairs(); return len(B.v)
q_ = lambda a, b, c, e: np.stack([a, b, c, e], 1)
def gable(B, P, X, Y, w, l, z0, e, r, wall, over=.6, thick=.32, bulbs=None):
    """Pitched, snow-covered roof on a w x l box whose corner is P (x, y); X across, Y along the ridge (unit vectors)."""
    P, X, Y = (np.r_[np.asarray(a, float), 0][:3] for a in (P, X, Y)); up = np.array([0, 0, 1.]); f = lambda x, y, z: P + X * x + Y * y + up * z; k = (r - e) / (w / 2)
    for y0, sg in ((0, 1), (l, -1)): B.tri([[f(0, y0, e), f(w, y0, e), f(w / 2, y0, r)][::sg]], wall)
    for x0, sg in ((0, 1), (w, -1)):
        a = x0 - sg * over; ze = e - over * k; q = [f(a, -over, ze), f(a, l + over, ze), f(w / 2, l + over, r), f(w / 2, -over, r)]; t = up * thick; q2 = [p + t for p in q]; B.add([q2[::-sg]], SNOWC); B.add([q[::sg]], (.12, .09, .07)); B.add([[q[0], q[1], q2[1], q2[0]][::-sg]], SNOWC); B.add([[q[3], q[0], q2[0], q2[3]][::-sg], [q[1], q[2], q2[2], q2[1]][::-sg]], SNOWC)
        if bulbs is not None:
            n = max(2, int((l + 2 * over) / .8)); c = np.array([f(a - sg * .06, -over + (l + 2 * over) * (i + .5) / n, ze + .02) for i in range(n)]); m = max(2, int(w / 1.4))
            for y0, o in ((-over - .06, -1), (l + over + .06, 1)): c = np.r_[c, [f(a + (w / 2 - a) * (i + .5) / m, y0, ze + (r - ze) * (i + .5) / m) for i in range(m)]]
            h = .055; cols = np.array(bulbs)[np.arange(len(c)) % len(bulbs)]
            for A in ((Y * h, up * h), (X * h, up * h)): B.add(np.stack([c - A[0] - A[1], c + A[0] - A[1], c + A[0] + A[1], c - A[0] + A[1]], 1), cols, 16.)
MIX = [(1, .1, .05), (.1, .9, .2), (1, .65, .2), (.15, .35, 1), (1, .3, .8)]; WHITE = [(1, .72, .40)]
def windows(B, a, b, z0, z1, R, on=.6, storefront=False, floor=3.1):
    """Rows of windows on the wall from a to b (x, y), seen from its right-hand side."""
    a, b = np.asarray(a, float), np.asarray(b, float); L = np.hypot(*(b - a))
    if L < 2.2: return
    st = R.__dict__.get('house')            # one household: its panes, how far apart, how warm and how bright its lamps are, how many rooms are in use
    if st is None: W = random.Random(repr((round(a[0], 1), round(a[1], 1)))); st = R.house = dict(R=W, pane=W.choice(((1.25, 1.45, .95), (.9, 1.5, .9), (1.7, 1.25, 1.05), (2.2, 1.5, .8), (1.0, 1.0, 1.3), (1.1, 1.8, .6))), gap=W.uniform(2.9, 5.2), hue=W.choice(((1, .56, .24), (1, .62, .31), (1, .68, .40), (1, .76, .52), (1, .86, .68), (.94, .93, .90))), power=W.uniform(.6, 1.5), use=W.choice((.12, .5, .8, 1.0, 1.25, 1.5)))
    W = st['R']; v = (b - a) / L; n = np.array([v[1], -v[0]]) * .04; fl = max(1, int((z1 - z0 + .4) / floor)); nw = max(1, int(L / (3.4 if not storefront else 3.8)))
    for k in range(fl):                     # the draws that R made here before, so that everything else about the houses stays as it was
        for i in range(nw):
            lit = R.random() < (on + .3 if storefront and k == 0 else on)
            if not (storefront and k == 0) and R.random() < .12: continue
            lit and (R.choice((0, 1, 2, 3)), R.uniform(.8, 2.7))
    for k in range(fl):
        shop = storefront and k == 0; w, hgt, zz = (2.7, 2.1, .55) if shop else st['pane']; m_ = max(1, int(L / (3.8 if shop else max(st['gap'], w + 1.1)))); hgt = min(hgt, max(.8, z1 - z0 - k * floor - zz - .25)); same = W.random() < .5; room = 0
        for i in range(m_):
            u = (i + .5) / m_ + (0 if shop else W.uniform(-.12, .12) / m_); c = a + v * L * u + n; z = z0 + k * floor + zz; room = room if i and W.random() < .45 else W.random(); lit = room < (min(on + .2, .95) if shop else on * st['use'])
            if not shop and W.random() < .15: continue
            t = W.random(); cc, pw = ((.50, .64, 1.), W.uniform(.25, .7)) if t < .05 and not shop else (st['hue'] if same or t < .7 else W.choice(((1, .60, .28), (1, .74, .48), (1, .88, .72))), st['power'] * (W.uniform(.9, 1.9) if t < .55 else W.uniform(.22, .8)) * (1.35 if shop else 1)); cc = cc if lit else (.02, .03, .05)      # a television, a lamp, or light from the next room
            p, q = c - v * w / 2, c + v * w / 2; m = n * .4; fr = .11; B.add([[(*(p - v * fr - m), z - fr), (*(q + v * fr - m), z - fr), (*(q + v * fr - m), z + hgt + fr), (*(p - v * fr - m), z + hgt + fr)]], (.5, .49, .47)); B.add([[(*p, z), (*q, z), (*q, z + hgt), (*p, z + hgt)]], cc, pw if lit else 0, True)
def lodge(B):
    """Howelsen Lodge: long log building under a big snowy gable, glass towards the hill, deck and lit eaves."""
    R = random.Random(8); s0, s1, d0, d1 = 562., 592., 412., 428.; g = float(np.min(H([s0, s1, s0, s1], [d0, d0, d1, d1]))) - .3; log = (.20, .105, .05); z0, e, r = g, g + 6.4, g + 10.6; c = [(d0, s0), (d1, s0), (d1, s1), (d0, s1)]
    for a, b in zip(c, c[1:] + c[:1]): B.add([[(*a, z0 - 1), (*b, z0 - 1), (*b, e), (*a, e)]], log); windows(B, a, b, z0 + .3, e, R, .9, True)
    gable(B, (d0, s0), (1, 0), (0, 1), d1 - d0, s1 - s0, z0, e, r, log, 1.3, .5, WHITE)
    gable(B, (d0 - 3, 581.), (0, -1), (1, 0), 9, 12, z0, e, r - .4, log, .9, .45, WHITE); B.box((d0 - 2.8, 572.2, z0 - 1), (3, 0, 0), (0, 8.6, 0), (0, 0, e - z0 + 1), log); windows(B, (d0 - 2.8, 580.8), (d0 - 2.8, 572.2), z0 + .3, e + 1, R, 1., True)
    gable(B, (d1 - 1, 591.5), (0, -1), (1, 0), 14, 20, z0, e, r - .9, log, .9, .45, WHITE); q = [(d1, 577.5), (d1 + 19, 577.5), (d1 + 19, 591.5), (d1, 591.5)]      # rear wing, as in the mapped footprint
    for a, b in zip(q, q[1:]): B.add([[(*a, z0 - 1), (*b, z0 - 1), (*b, e), (*a, e)]], log); windows(B, a, b, z0 + .3, e, R, .9, True)
    B.box((d1, s0, z0 - 1), (7, 0, 0), (0, 15, 0), (0, 0, 1.6), (.14, .09, .06), top=SNOWC); B.beam((d0 + 4, s0 + 6, r - 2), (d0 + 4, s0 + 6, r + 1.6), .6, (.2, .16, .13), top=SNOWC)

# ---- the river ----------------------------------------------------------------------------------------------------
def water():
    def f(N):
        g = N.n('NewGeometry').outputs['Position']; e = N.attr('edge').outputs['Fac']; n1 = N.noise(.09, 5, .62, g); n2 = N.noise(.5, 4, .6, g); ice = N.step(N.m('ADD', N.m('ADD', N.m('MULTIPLY', n1, 1.5), N.m('MULTIPLY', n2, .35)), N.m('MULTIPLY', e, -.085)), .52, .57)   # ice shelves grow in from the banks
        rp = N.n('Bump', Strength=.35, Distance=.08, Height=N.noise(1.6, 3, .6, N.n('Mapping', Vector=g, Scale=(1., .35, 1.)).outputs[0])); w = principled(N, Base_Color=(.008, .014, .018, 1), Roughness=.07, Specular_IOR_Level=.6, Normal=rp.outputs[0]); hb = N.n('Bump', Strength=.7, Distance=.25, Height=ice); s = principled(N, Base_Color=N.mix(N.step(n2, .35, .6), (.55, .66, .78, 1), (.82, .87, .95, 1)), Roughness=.55, Normal=hb.outputs[0]); N.out(haze(N, N.n('MixShader', i0=ice, i1=w, i2=s)))
    return mat('yampa', f)
def river(col):
    """The Yampa: dark open water, ice shelves along snowy banks, boulders, and the road bridges (5th Street, 13th Street)."""
    p, w, z = yampa(); p, w, z = p[::2], w[::2], z[::2]; v = np.gradient(p, axis=0); v /= np.hypot(*v.T)[:, None]; k = np.linspace(-1, 1, 13); o = (w + 3)[:, None] * k; q = p[:, None] + np.stack([-v[:, 1], v[:, 0]], -1)[:, None] * o[..., None]; V = np.stack([q[..., 1], q[..., 0], np.broadcast_to(z[:, None], o.shape)], -1); n, m = o.shape; i = np.arange(n * m).reshape(n, m); mesh(col, 'yampa', V.reshape(-1, 3), [np.stack([i[:-1, 1:], i[:-1, :-1], i[1:, :-1], i[1:, 1:]], -1).reshape(-1, 4)], [water()], attrs=dict(edge=(w[:, None] - np.abs(o)).ravel()))
    B = Quads(); R = np.random.default_rng(6); conc, rail = (.22, .21, .20), (.05, .05, .055)
    for (s0, d0), (s1, d1), zz in bridges():
        a, b = np.array([d0, s0]), np.array([d1, s1]); L = np.hypot(*(b - a)); v = (b - a) / L; a, b = a - v * 5, b + v * 5; L += 10; u = np.array([v[1], -v[0]]); hw = 7.4; o = a - u * hw; V, U = np.r_[v * L, 0], np.r_[u * 2 * hw, 0]
        B.box((*o, zz - 1.15), U, V, (0, 0, 1.1), conc, top=(.30, .31, .34)); sg = np.linspace(0, 1, 9)[:, None]; dk = np.stack([np.c_[a + v * L * sg + u * k * (hw - 1.7), np.full(9, zz + .04)] for k in (-1, 1)], 1).reshape(-1, 3); i_ = 2 * np.arange(8)[:, None]; mesh(col, 'deck', dk, [i_ + np.array([[0, 1, 3, 2]])], [snowfield()]); [B.box((*(a + u * c - u * .9), zz - .06), np.r_[u * 1.8, 0], V, (0, 0, .2), conc, top=SNOWC) for c in (-hw + .9, hw - .9)]
        for t in (.33, .67): c = a + v * L * t; B.box((*(c - u * hw * .85 - v * .5), zz - 6), np.r_[u * hw * 1.7, 0], np.r_[v, 0], (0, 0, 4.9), conc)
        for g in (-1, 1):
            e = a + u * g * (hw - .15); [B.beam((*e, zz + h), (*(e + v * L), zz + h), .05, rail, top=SNOWC) for h in (.5, .85, 1.2)]; m = int(L / 2.2); [B.beam((*(e + v * L * i / m), zz), (*(e + v * L * i / m), zz + 1.25), .06, rail) for i in range(m + 1)]
            for i in range(int(L / .55)): c = np.array([*(e + v * (i + .5) * .55), zz + 1.32]); B.box(c - .04, (.08, 0, 0), (0, .08, 0), (0, 0, .08), WHITE[0], 16.)
            for t in (.06, .5, .94): c = e + v * L * t; B.beam((*c, zz), (*c, zz + 4.6), .07, rail); B.box((*(c - .2), zz + 4.6), (.4, 0, 0), (0, .4, 0), (0, 0, .55), WARM, 22., top=SNOWC)
        l = bpy.data.lights.new('bridge', 'POINT'); l.energy = 350; l.color = WARM; l.shadow_soft_size = .3; o_ = bpy.data.objects.new('bridge', l); c = (a + b) / 2; o_.location = (*c, zz + 5.5); col.objects.link(o_)
    B.done(col, 'bridges', townmat(), False)
    ico = [Vector(v_).normalized() for v_ in ((0, 0, 1), (.89, 0, .45), (.28, .85, .45), (-.72, .53, .45), (-.72, -.53, .45), (.28, -.85, .45), (.72, .53, -.45), (-.28, .85, -.45), (-.89, 0, -.45), (-.28, -.85, -.45), (.72, -.53, -.45), (0, 0, -1))]; IF = np.array([(0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 5), (0, 5, 1), (1, 6, 2), (2, 7, 3), (3, 8, 4), (4, 9, 5), (5, 10, 1), (2, 6, 7), (3, 7, 8), (4, 8, 9), (5, 9, 10), (1, 10, 6), (11, 7, 6), (11, 8, 7), (11, 9, 8), (11, 10, 9), (11, 6, 10)])
    i = R.integers(10, len(p) - 10, 900); vv = np.gradient(p, axis=0)[i]; vv /= np.hypot(*vv.T)[:, None]; off = w[i] * (1 - .55 * R.random(900) ** 2.2) * R.choice([-1, 1], 900); c = p[i] + np.c_[-vv[:, 1], vv[:, 0]] * off[:, None]; r = .35 + .9 * R.random(900) ** 2.5; X = np.array([tuple(a) for a in ico]); V = c[:, None, ::-1] + 0.; V = np.concatenate([np.repeat(V, 12, 1), np.repeat(z[i][:, None, None], 12, 1)], 2) + X * (r[:, None] * np.stack([np.ones(900), R.uniform(.7, 1.3, 900), np.full(900, .6)], 1))[:, None] * R.uniform(.75, 1.25, (900, 12, 1)); mesh(col, 'boulders', V.reshape(-1, 3), [(IF[None] + 12 * np.arange(900)[:, None, None]).reshape(-1, 3)], [bark((.06, .055, .05), .35)], smooth=True); return len(bridges())

# ---- the rest of town ---------------------------------------------------------------------------------------------
def rect(q):
    """Smallest rectangle round a footprint: corner, unit axes, sizes (short side first)."""
    best = None
    for a, b in zip(q, np.roll(q, -1, 0)):
        L = np.hypot(*(b - a))
        if L < 1: continue
        u = (b - a) / L; v = np.array([-u[1], u[0]]); x, y = q @ u, q @ v; A = np.ptp(x) * np.ptp(y)
        if best is None or A < best[0]: best = (A, u, v, x.min(), y.min(), np.ptp(x), np.ptp(y))
    A, u, v, x, y, w, l = best; return (u * x + v * y, u, v, w, l, A) if w <= l else (u * (x + w) + v * y, v, -u, l, w, A)
WALLS = [(.34, .30, .25), (.20, .12, .075), (.42, .40, .36), (.17, .20, .23), (.12, .16, .13), (.22, .085, .06), (.26, .22, .17), (.45, .38, .27), (.10, .13, .19), (.36, .20, .13)]
def modelled(q):
    """True for buildings on Lincoln that are built in detail elsewhere."""
    a = np.abs(q[:, 1]); return 366 < q[:, 0].mean() < 945 and (a.min() < 26 or a.mean() < 62)
def town(col, exclude=()):
    """Every other real building, street lamps, parked cars and yard trees. exclude: (s0, s1, d0, d1) boxes to leave empty."""
    m = snowfield(); s_all = np.unique(np.round(np.r_[np.arange(S0, S1 + 1, 6.), 329.9, 331, 999, 1000.1, *[(c - 7.3, c - 6.6, c + 6.6, c + 7.3) for c in CROSS]], 2)); dn = np.unique(np.r_[np.arange(D0, -106, 6.), np.arange(-106, -73, 3.), -72.1, -71, -55, -40, -28, -20, -13, -8, 0, 8, 13, 20, 28, 40, 50, 60]); dr = np.unique(np.r_[60, 66, 73, 74.1, np.arange(76, 260, 2.5), np.arange(260, D1 + 1, 6.), D1]); z0 = lambda S, D: dict(gr=0 * S, ac=S, al=D)
    sheet(col, 'ground_town', s_all, dn, m, attrs=z0); sheet(col, 'ground_w', np.arange(S0, 100.1, 5), dr, m, attrs=gattr); sheet(col, 'ground_e', np.arange(1250, S1 + 1, 5), np.r_[60, 66, 73, 74.1, np.arange(78, D1 + 1, 4.)], m, attrs=z0); sheet(col, 'ground_s', np.arange(100, 1250.1, 5), np.arange(1150, D1 + 1, 5.), m, attrs=z0)
    B = Quads(); n = 0; K = rasters()[2]
    for i, (q, b) in enumerate(foot()):
        c = q.mean(0); R = random.Random(i * 7 + 1)
        if modelled(q) or b['name'] == 'Howelsen Lodge' or (440 < c[0] < 452 and 540 < c[1] < 556) or any(e[0] < c[0] < e[1] and e[2] < c[1] < e[3] for e in exclude): continue
        A = .5 * np.sum(q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1]); q = q[::-1] if A > 0 else q; A = abs(A)     # walls run so that their outside is on the right
        if A < 9 or rivdist(*c)[0] < 1: continue
        n += 1; g = H(q[:, 0], q[:, 1]); z0_, gm = float(g.min()) - .8, float(np.median(g)); big = A > 420; hh = b['height'] or (R.uniform(5.5, 8.5) if big else 3. if A < 45 else R.uniform(4.2, 7.)); hh = min(max(hh, 2.6), 22); wall = np.array(R.choice(WALLS) if c[1] < 330 or c[0] < 200 else (.15, .095, .06)) * R.uniform(.75, 1.15); front = abs(c[1]) < 130 and 100 < c[0] < 1250; stand = b['class'] == 'grandstand'; P, X, Y, w, l, Ar = rect(q[:, ::-1]); pitched = A / Ar > .74 and not big and not stand; ez = gm + (hh * .68 if pitched and hh > 4.5 else hh * .82 if pitched else hh)
        for a, e in zip(q, np.roll(q, -1, 0)): p0, p1 = a[::-1], e[::-1]; B.add([[(*p0, z0_), (*p1, z0_), (*p1, ez), (*p0, ez)]], wall); A > 45 and windows(B, p0, p1, min(ez - 2.6, float(max(H(*a), H(*e), H(*((a + e) / 2)))) + .1), ez, R, .9 if c[1] > 330 else .62 if front else .5, big and front)
        xm = R.random(); bl = None if A < 60 or xm > (.55 if front else .42) else WHITE if xm < .24 else MIX
        if pitched: gable(B, P, X, Y, w, l, gm, ez, max(gm + hh, ez + w * .28) if A > 45 else ez + w * .2, wall, .5 if A > 45 else .25, .34, bl); A > 90 and R.random() < .5 and B.beam((*(P + X * w * .3 + Y * l * .3), ez), (*(P + X * w * .3 + Y * l * .3), ez + w * .34 + .9), .38, (.22, .12, .09), top=SNOWC)
        else:
            T = tessellate_polygon([[Vector((x, y, 0)) for x, y in q[:, ::-1]]]); v = np.c_[q[:, ::-1], np.full(len(q), ez + .02)]
            for t in T: tt = v[list(t)]; tt = tt if np.cross(tt[1] - tt[0], tt[2] - tt[0])[2] > 0 else tt[::-1]; B.tri([tt], SNOWC)
            for a, e in zip(q, np.roll(q, -1, 0)):                 # snow-capped parapet
                L = np.hypot(*(e - a)); 
                if L < .5: continue
                f = np.r_[(e - a)[::-1] / L, 0]; o = np.array([f[1], -f[0], 0]); B.box(np.r_[a[::-1], ez - .25] - o * .3, o * .38, f * L, (0, 0, .75), wall * .8, top=SNOWC)
                if bl: k = max(2, int(L / .8)); p = np.r_[a[::-1], ez + .3] + o * .14 + f * (np.arange(k)[:, None] + .5) * L / k; h = .055; u = np.array([0, 0, h]); B.add(np.stack([p - f * h - u, p + f * h - u, p + f * h + u, p - f * h + u], 1), np.array(bl)[np.arange(k) % len(bl)], 16.)
            if big: x, y = q[:, ::-1].mean(0); inside(q, *c) and [B.box((x + a, y + e, ez), (2.4, 0, 0), (0, 1.9, 0), (0, 0, 1.3), (.25, .26, .27), top=SNOWC) for a, e in ((-4, -3), (3, 2))]
    for s, d, ns, nd in lamps(): z = float(H(s, d)); B.beam((d, s, z - .5), (d, s, z + 6.8), .07, (.05, .05, .055)); B.beam((d, s, z + 6.7), (d + nd * 1.5, s + ns * 1.5, z + 6.9), .045, (.05, .05, .055)); B.box((d + nd * 1.5 - .22, s + ns * 1.5 - .22, z + 6.72), (.44, 0, 0), (0, .44, 0), (0, 0, .2), (1, .70, .42), 45., top=SNOWC)
    for s, d, ns, nd in lamps():                               # the avenue ground takes no baked light, so side-street lamps standing on it are real
        if AVE[0] < s < AVE[1] and AVE[2] - 6 < d < AVE[3] + 6: l = bpy.data.lights.new('sidelamp', 'POINT'); l.energy = 420; l.color = WARM; l.shadow_soft_size = .25; o = bpy.data.objects.new('sidelamp', l); o.location = (d + nd * 1.5, s + ns * 1.5, float(H(s, d)) + 6.5); col.objects.link(o)
    cars(B); arena(B); B.done(col, 'townhouses', townmat())
    s, d, R = jitter(S0 + 20, S1 - 20, D0 + 20, 215, 9.5, 11); k = (at(K, s, d) < .15) & (rivdist(s, d)[0] > 4) & (R.random(len(s)) < .10 + .62 * ss(lum(s, d), 235, 120)); s, d = s[k], d[k]; f = R.random(len(s)); P = np.c_[d, s, H(s, d) - .1]
    for kind, a, b_, lo, hi, base in (('cotton', 0, .5, 6, 12, 13.), ('aspen', .5, .74, 6, 10, 12.), ('spruce', .74, 1, 5, 14, 14.)): e = (f >= a) & (f < b_); scatter(col, 'yard_' + kind, kind, P[e], R.uniform(lo, hi, e.sum()), base, 21)
    return n
PAINT = ((.30, .02, .02), (.03, .05, .13), (.35, .36, .38), (.02, .02, .025), (.45, .45, .44), (.05, .09, .06))
def car(B, c, v, pc):
    z = float(H(*c)); Y = np.array([v[1], v[0], 0]); X = np.array([Y[1], -Y[0], 0]); u = np.array([0, 0, 1.]); o = np.array([c[1], c[0], z]) - X * .9 - Y * 2.2; B.box(o + u * .32, X * 1.8, Y * 4.4, u * .62, pc, top=SNOWC); b = [o + u * .94 + X * a + Y * e for a, e in ((.08, .7), (1.72, .7), (1.72, 3.5), (.08, 3.5))]; t = [o + u * 1.52 + X * a + Y * e for a, e in ((.25, 1.15), (1.55, 1.15), (1.55, 3.0), (.25, 3.0))]
    B.add([[b[j], b[(j + 1) % 4], t[(j + 1) % 4], t[j]] for j in range(4)], (.02, .025, .03)); B.box(t[0] - (X + Y) * .04, X * 1.38, Y * 1.93, u * .12, SNOWC); [B.box(o + X * a + Y * e, X * .22, Y * .66, u * .5, (.012, .012, .012)) for a in (-.02, 1.6) for e in (.5, 3.2)]
def cars(B):
    """Snow-dusted cars parked along the side streets and in the lots by the hill."""
    R = random.Random(12)
    for r, q in lines('roads', ('residential', 'tertiary', 'unclassified')):
        p, _ = resample(q, 1)
        for i in range(10, len(p) - 10, 9):
            if R.random() > .24: continue
            v = p[i + 2] - p[i - 2]; v /= max(1e-6, np.hypot(*v)); g = R.choice((-1, 1)); c = p[i] + np.array([-v[1], v[0]]) * g * (W_[r['class']] / 2 - .4)
            if not (S0 + 40 < c[0] < S1 - 40 and D0 + 40 < c[1] < D1 - 40) or (abs(c[1]) < 24 and 330 < c[0] < 1000) or min(abs(c[0] - e) for e in CROSS) < 10 and abs(c[1]) < 70 or rivdist(*c)[0] < 6: continue
            car(B, c, v, R.choice(PAINT))
    for q, ax in zip(LOTS, (0, 1, 1, 0)):
        q = np.array(q, float); lo, hi = q.min(0), q.max(0)
        for a in np.arange(lo[ax] + 3, hi[ax] - 2, 3.1):
            for e in np.arange(lo[1 - ax] + 5, hi[1 - ax] - 3, 14):
                c = np.array([a, e] if ax == 0 else [e, a])
                if R.random() < .5 and inside(q, *c): car(B, c + np.array([R.uniform(-.3, .3), R.uniform(-.4, .4)]), np.array([0, 1.] if ax == 0 else [1., 0]) * R.choice((-1, 1)), R.choice(PAINT))
def arena(B):
    """Rodeo ground fence with a few posts of light, by the grandstands."""
    a = np.linspace(0, 2 * PI, 61); p = np.c_[850 + 46 * np.sign(np.cos(a)) * np.abs(np.cos(a)) ** .7, 340 + 27 * np.sign(np.sin(a)) * np.abs(np.sin(a)) ** .7]; z = H(p[:, 0], p[:, 1]); v = np.c_[p[:, ::-1], z]; u = np.array([0, 0, 1.])
    for i in range(60): B.beam(v[i], v[i] + u * 1.7, .07, (.30, .30, .29)); [B.beam(v[i] + u * h, v[i + 1] + u * h, .045, (.38, .38, .37), top=SNOWC) for h in (.6, 1.1, 1.6)]

# ---- mountains ----------------------------------------------------------------------------------------------------
M0, M1, E0, E1, MS = -3000., 14500., -8000., 6500., 26.
EYES = [(400, 1, 4), (560, 0, 5), (720, 0, 5), (850, 4, 10), (935, 60, 26), (930, 160, 40), (800, 330, 45), (680, 460, 60), (627, 600, 95), (605, 760, 140), (590, 880, 190), (560, 930, 215)]
# Ski trails and open meadows on Mt. Werner as they show from Lincoln Avenue (survey photograph 6, projected onto the relief; the last eight are not in the picture and follow the fall line): half-width in metres, points (s, d) in tens of metres.
TRAILS = [(20, [(846, -137), (835, -134), (824, -132), (811, -131), (800, -131), (775, -127), (765, -128), (754, -128), (744, -128), (734, -128), (724, -127), (713, -126), (695, -123)]), (42, [(843, -138), (838, -129), (834, -120)]), (13, [(814, -130), (805, -128), (777, -121), (767, -118), (759, -114), (751, -110), (742, -106), (732, -102)]), (12, [(771, -129), (764, -136), (757, -143), (750, -148), (740, -151), (728, -151), (703, -146)]), (19, [(803, -174), (787, -172), (774, -171), (765, -170), (756, -168), (746, -166), (738, -161), (729, -158), (704, -151), (697, -146), (688, -142), (679, -140)]), (22, [(845, -155), (832, -156), (822, -157)]), (17, [(839, -175), (834, -167), (832, -165)]), (20, [(755, -200), (763, -195), (758, -187), (757, -186)]), (12, [(757, -186), (748, -181), (740, -176), (732, -170), (705, -163), (695, -158), (687, -156), (678, -155), (675, -154)]), (38, [(721, -231), (720, -222), (726, -216), (728, -215)]), (14, [(716, -221), (708, -215), (701, -210), (693, -207)]), (14, [(703, -239), (695, -234), (686, -228), (679, -223), (672, -218)]), (12, [(723, -148), (703, -143), (697, -137), (693, -128)]), (12, [(819, -115), (808, -111), (798, -108), (773, -103), (764, -100), (755, -97), (746, -95)]), (10, [(721, -203), (710, -201), (699, -200), (690, -196), (681, -192), (672, -188)]), (10, [(824, -124), (809, -124), (795, -122), (775, -120), (764, -119), (754, -119), (743, -118), (732, -116), (722, -115), (713, -115)]), (22, [(770, -90), (762, -81), (752, -73), (740, -69), (728, -73), (718, -80), (708, -87), (697, -93), (686, -99), (676, -106), (666, -113), (656, -121), (646, -128), (635, -135), (624, -141), (612, -144), (601, -149), (591, -157), (580, -162), (567, -162), (556, -157), (550, -149)]), (20, [(730, -60), (722, -70), (714, -79), (705, -88), (695, -95), (684, -101), (673, -108), (663, -115), (653, -123), (643, -130), (633, -137), (621, -142), (609, -145), (598, -151), (588, -159), (577, -163), (564, -162), (554, -155), (547, -145), (541, -134), (540, -132)]), (20, [(700, -35), (691, -44), (685, -55), (680, -66), (676, -78), (673, -90), (671, -103), (667, -114), (658, -122), (646, -128), (636, -134), (625, -140), (613, -144), (601, -149), (591, -156), (581, -162), (568, -163), (557, -158), (552, -152)]), (17, [(690, -75), (689, -87), (686, -99), (678, -109), (666, -114), (655, -120), (646, -128), (635, -135), (624, -141), (612, -144), (601, -149), (591, -157), (580, -162), (568, -162), (556, -157), (549, -147), (542, -137), (542, -137)]), (19, [(650, -10), (638, -5), (627, -1), (615, 2), (602, 2), (590, 0), (579, -6), (569, -14), (559, -21), (548, -27), (536, -30), (524, -30), (511, -29), (500, -24), (491, -15), (488, -11)]), (16, [(630, -50), (618, -48), (605, -48), (593, -50), (580, -52), (568, -53), (556, -54), (543, -55), (531, -55), (518, -53), (507, -47), (500, -38), (495, -26), (489, -15), (486, -8)]), (18, [(610, 20), (602, 30), (600, 42), (601, 54), (603, 67), (603, 79), (601, 92), (600, 104), (598, 116), (594, 128), (587, 136)]), (15, [(590, -15), (578, -15), (565, -18), (554, -23), (542, -28), (530, -30), (518, -30), (505, -27), (495, -19), (487, -10), (479, -1), (469, 7), (467, 9)])]
@once
def cover():
    """Forest density, brown aspen share and night-skiing light on a 10 m grid over the whole view."""
    s, d = np.arange(M0, M1, 10.), np.arange(E0, E1, 10.); S, D = np.meshgrid(s, d, indexing='ij'); c = grids()[0](S, D); l = c.mean(-1); h = far(S, D); from mathutils import noise
    ok = np.ones_like(l, bool); lo = (np.abs(np.diff(c, axis=0, prepend=c[:1])).sum(-1) < .5) | (np.abs(np.diff(c, axis=1, prepend=c[:, :1])).sum(-1) < .5); ok = gaussian_filter((lo & (l < 250)).astype(float), 6) < .55      # streaks outside the image
    R = np.random.default_rng(3); nz = sum(gaussian_filter(R.standard_normal(l.shape), k) * k for k in (3, 7, 16)); nz /= nz.std(); fake = ss(nz + ss(h, 60, 500) * .9 - .9, -.4, .5); f = ss(l, 238, 120); f = np.where(ok, f, fake); bright = gaussian_filter(np.where(ok, l, 200), 2.2)
    glade = ss(h, 250, 520) * ss(h, 1230, 1000) * ss(nz, -.7, .9) * ss(bright, 254.5, 236) * .75; f = np.maximum(f, glade); br = ss(c[..., 0] - c[..., 2], 25, 80) * ok
    zone = ss(S, 4300, 5300) * ss(h, 110, 260) * ss(h, 1190, 1080); n2 = gaussian_filter(R.standard_normal(l.shape), 9); n2 /= n2.std(); up = ss(h + 70 * nz, 520, 760); wood = zone * np.clip(.80 + .10 * nz - .55 * ss(n2, 1.1, 2.) * (1 - .6 * up), 0, 1); br = np.where(wood > f, np.maximum(br, .9 * (1 - up)), br); f = np.maximum(f, wood)      # the mountain is wooded, aspen below and conifers above; the satellite's white is snow on the trees
    cut = np.zeros_like(l)
    for w, q in TRAILS: q = resample(np.array(q) * 10., 10)[0]; r = cKDTree(q).query(np.stack([S, D], -1), distance_upper_bound=140)[0]; cut = np.maximum(cut, ss(np.minimum(r, 199) + (3 + .2 * w) * nz, w + 9, w - 5))
    f = f * (1 - .96 * cut)
    lit = np.zeros_like(l)                                                  # the resort's lit lower runs, from Gondola Square up towards Christie Peak
    for q, w in (([(4560, 980), (4760, 880), (5010, 760), (5280, 640), (5560, 560), (5800, 470)], 26), ([(4600, 1000), (4860, 960), (5130, 880), (5400, 800), (5650, 660), (5800, 480)], 20), ([(4540, 930), (4700, 780), (4930, 640), (5180, 520), (5420, 470)], 20)): r = cKDTree(resample(q, 10)[0]).query(np.stack([S, D], -1), distance_upper_bound=90)[0]; lit = np.maximum(lit, ss(np.minimum(r, 99), w + 9, w))
    lit *= .55 + .45 * np.sin(S / 21) * np.sin(D / 17 + S / 40); return s, d, f * (1 - np.clip(lit * 2, 0, 1)), br, lit
def samp(R, s, d): return map_coordinates(R, [(np.asarray(s) - M0) / 10, (np.asarray(d) - E0) / 10], order=1, mode='nearest')
def visible(S, D, h, lift=12.):
    """Which ground points can be seen from somewhere on Santa's route."""
    out = np.zeros(S.shape, bool); G = h.astype('f4'); s0, d0, st = S[0, 0], D[0, 0], S[1, 0] - S[0, 0]
    for s, d, up in EYES:
        z = float(near(s, d)) + up; r = np.hypot(S - s, D - d); a = (h + lift - z) / np.maximum(r, 1); mx = np.full(S.shape, -9.)
        for t in np.linspace(.03, .985, 70) ** 1.25: mx = np.maximum(mx, (G[((s + (S - s) * t - s0) / st + .5).astype(int), ((d + (D - d) * t - d0) / st + .5).astype(int)] - z) / np.maximum(r * t, 1))
        out |= a > mx - .002
    return out
def landmat():
    def f(N):
        g = N.n('NewGeometry').outputs['Position']; p = N.n('SeparateXYZ', Vector=g); uv = N.n('CombineXYZ', X=N.n('MapRange', {'clamp': False}, i0=p.outputs[0], i1=E0, i2=E1).outputs[0], Y=N.n('MapRange', {'clamp': False}, i0=p.outputs[1], i1=M0, i2=M1).outputs[0]); _, _, fo, br, li = cover(); t = N.n('SeparateColor', i0=N.n('TexImage', {'image': picture('landmap', np.stack([fo, li, br], -1)), 'extension': 'EXTEND'}, Vector=uv).outputs[0]); fr, lt, bw = t.outputs
        k = N.step(N.m('ADD', fr, N.m('MULTIPLY', N.m('SUBTRACT', N.noise(.06, 4, .7, g), .5), 1.15)), .30, .98); c = N.mix(N.step(N.noise(.004, 5, .6, g), .3, .7), (.76, .82, .92, 1), (.86, .9, .965, 1)); c = N.mix(N.m('MULTIPLY', k, N.m('SUBTRACT', .88, N.m('MULTIPLY', bw, .34))), c, N.mix(bw, (.024, .026, .032, 1), (.10, .078, .066, 1))); b = principled(N, Base_Color=c, Roughness=.8, Specular_IOR_Level=.2, Normal=N.n('Bump', Strength=.5, Distance=6., Height=N.noise(.02, 5, .6, g)).outputs[0])
        N.out(cheap(N, haze(N, N.n('AddShader', i0=b, i1=N.n('Emission', Color=(1, .84, .62, 1), Strength=N.m('MULTIPLY', lt, .55))))))
    return nosample(mat('landmat', f))
def mountains(col, trees=300000):
    """Real relief 14 km out with Mt. Werner, forest and ski runs from the satellite, only where the route can see it."""
    s, d = np.arange(M0, M1, MS), np.arange(E0, E1, MS); S, D = np.meshgrid(s, d, indexing='ij'); h = far(S, D); v = visible(S, D, h); e = np.minimum(np.minimum(S - S0, S1 - S), np.minimum(D - D0, D1 - D)); hh = np.where(e > MS * 1.1, h - 60, h - np.where(e > -MS, .4, 0)); i = np.arange(S.size).reshape(S.shape); keep = maximum_filter(v, 5) & (e < MS * 3); q = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1); q = q[keep[:-1, :-1] | keep[1:, 1:]]; u, inv = np.unique(q, return_inverse=True); mesh(col, 'mountains', np.stack([D, S, hh], -1).reshape(-1, 3)[u], [inv.reshape(-1, 4)], [landmat()], smooth=True)
    R = np.random.default_rng(9); fo = samp(cover()[2], S, D); r = np.hypot(S - 700, D - 300); W = fo * maximum_filter(v, 3) * (e < -4) * ss(r, 11500, 9000); near_ = (r < 2600); W = .72 * W + .28 * gaussian_filter(W, 2.6) * (e < -4) * maximum_filter(v, 3); n1 = int((W * near_).sum() * MS * MS / 42); n2 = min(trees, int((W * ~near_).sum() * MS * MS / 90))      # real tree models close by, tiny cones beyond
    soft_ = gaussian_filter(cover()[2], 4.)               # woods thin out towards their edges instead of ending in a line
    def pick(w, n): w = w.ravel() / w.sum(); k = R.choice(len(w), n, p=w); a, b = S.ravel()[k] + R.uniform(-.5, .5, n) * MS, D.ravel()[k] + R.uniform(-.5, .5, n) * MS; g = R.random(n) < .06 + samp(soft_, a, b) * 1.4; return a[g], b[g]
    a, b = pick(W * near_, min(n1, 26000)); scatter(col, 'hillfir', 'spruce', np.c_[b, a, far(a, b) - .3], R.uniform(8, 17, len(a)), 14., 31); n = len(a)
    a, b = pick(W * ~near_, n2); n2 = len(a); z = far(a, b) - .5; ht = R.uniform(11, 21, n2); ra = ht * R.uniform(.20, .27, n2); th = R.uniform(0, 6.3, n2); w = np.stack([np.c_[b + np.cos(th + k * PI / 2) * ra, a + np.sin(th + k * PI / 2) * ra, z] for k in range(4)] + [np.c_[b, a, z + ht]], 1); br = samp(cover()[3], a, b); c = np.array([.016, .032, .026]) * R.uniform(.6, 1.5, (n2, 1)); c = np.where((R.random(n2) < br)[:, None], np.array([.10, .078, .066]), c); c = c + R.random((n2, 1)) ** 3 * .16; j = 5 * np.arange(n2)[:, None, None]
    m = mat('farfir', lambda N: N.out(haze(N, principled(N, Base_Color=N.attr('c').outputs['Color'], Roughness=.9, Specular_IOR_Level=.1)))); mesh(col, 'farfir', w.reshape(-1, 3), [(np.array([(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)])[None] + j).reshape(-1, 3)], [m], attrs=dict(c=np.repeat(c, 5, 0))); return n, n2
