"""The valley floor under the second flight: from the backs of the Lincoln Avenue blocks over Yampa Street, the river, the railway, Howelsen Parkway,
the rodeo ground and the ball fields to the foot of Howelsen Hill. World: x = d, y = s, z = height, as everywhere.
    te = terrain collection:  terrain.town(te, exclude=valley.EXCLUDE);  terrain.river(te) ...;  valley.carve(te)
    valley.build(col)          ground, water, railway, bridges, lamps, buildings, rodeo ground, fields, cars, trees; parts='ground river ...' for less
carve() lowers terrain's coarse ground under RECT and takes its stand-in river, bridge, cars, lamps, fences and trees out of it.
height(x, y) = finished snow surface.
Map data: course of river, railway, streets, paths, cross-country tracks; outlines of buildings, fields, arena, grandstands; the slopes.
Invented: how buildings look, every tree, car, lamp, fence and pole, the parking rows, the chutes, all tracks in the snow, the ice."""
import bpy, math, random, functools, numpy as np
from mathutils import Vector, Matrix
from scipy.spatial import cKDTree, Delaunay
from scipy.ndimage import gaussian_filter, gaussian_filter1d, distance_transform_edt, map_coordinates
from PIL import Image, ImageDraw
import journey as J, terrain as te, street as ST, facade
from kit import *
from street import bulbs, light, GOLD, XM
from facade import Mt, clap
from blocks.streetscape import Mk, shared, inst, pn, dim, sm, carmesh, COLORS
from blocks.b500 import Fr, sash
from blocks import aspen as AS
once = functools.lru_cache(None); PI = math.pi; UP = np.array((0, 0, 1.))
RECT = (77., 444., 400., 1060.); EXCLUDE = [(400., 1060., 62., 444.)]      # x0, x1, y0, y1 on terrain.py's own grid lines; (s0, s1, d0, d1)
GM = .25; MR = .1; H0, H1 = -.17, .10; WIND = np.array([.42, .9]) / math.hypot(.42, .9)      # metres per pixel of the distance maps and of the track map, heights the track map holds, where the wind blows to
AMB, COBRA = (1, .70, .42), 720

# ---- where things run -----------------------------------------------------------------------------------------------
xy = lambda q: np.asarray(q, float)[:, ::-1]
HW = dict(tertiary=4.6, residential=4.4, unclassified=5.0, service=2.7, unknown=2.6)
@once
def ways():
    """Streets and drives as (class, points (x, y) every metre)."""
    out = []
    for r, q in te.lines('roads'):
        if r['class'] not in HW and r['class'] not in ('path', 'track', 'standard_gauge', 'footway'): continue
        q = te.resample(q, 1.)[0][:, ::-1]; m = (q[:, 0] > RECT[0] - 25) & (q[:, 0] < RECT[1] + 25) & (q[:, 1] > RECT[2] - 25) & (q[:, 1] < RECT[3] + 25); i = np.where(m)[0]
        for k in np.split(i, np.where(np.diff(i) > 1)[0] + 1):
            if len(k) > 3: out.append((r['class'], q[k]))
    return out
@once
def nordic(): return [q for q in (te.resample(q, 1.)[0][:, ::-1] for r, q in te.lines('land', ('nordic',))) if ((q[:, 0] < RECT[1] + 5) & (q[:, 1] > RECT[2]) & (q[:, 1] < RECT[3])).any()] + [AS.curve(p, 9., 1.) for p in LOOPS]
# cross-country loops over the ball fields and round the arena (invented; the map has the ones along the hill)
LOOPS = [[(436, 548), (412, 552), (372, 596), (346, 612), (344, 660), (352, 690), (372, 704), (402, 706), (430, 700), (440, 662), (441, 600), (436, 548)], [(420, 742), (398, 730), (372, 716), (330, 706), (296, 690), (262, 694), (254, 664), (256, 600), (262, 566), (300, 556), (346, 560), (372, 596)]]
# ploughed car parks, corners (x, y); rows of cars: (from, to, direction the noses point, share taken)
LOTS = [[(232, 905), (230, 974), (252, 974), (254, 905)], [(251, 853), (247, 917), (268, 899), (270, 853)], [(236, 1000), (234, 1040), (281, 1044), (326, 1048), (328, 1008), (284, 1003)], [(247, 424), (246, 470), (262, 545), (289, 545), (287, 500), (273, 426)], [(292, 545), (292, 583), (394, 586), (396, 549)],
        [(84, 798), (84, 825), (112, 825), (112, 793)], [(78, 846), (78, 878), (112, 878), (112, 846)], [(97, 546), (97, 596), (112, 596), (112, 546)], [(99, 602), (99, 655), (112, 655), (112, 602)], [(97, 742), (97, 776), (112, 786), (112, 742)], [(112, 948), (78, 948), (78, 954), (112, 954)], [(80, 1012), (80, 1058), (100, 1058), (100, 1010)]]
ROWS = [((235, 909), (233.4, 972), 0, .62), ((249.5, 909), (248.4, 972), PI, .5), ((255, 859), (252.6, 908), 0, .5), ((266, 859), (265, 896), PI, .55), ((240, 1003), (281, 1006), PI / 2, .4), ((284, 1026), (322, 1030), PI / 2, .3), ((250, 430), (266, 540), 0, .5), ((284, 502), (286, 541), PI, .55), ((270, 430), (281, 486), PI, .4), ((298, 548.5), (392, 552), PI / 2, .62), ((298, 580.5), (392, 583.5), -PI / 2, .66),
        ((87.5, 801), (87.5, 823), 0, .7), ((108.5, 797), (108.5, 823), PI, .6), ((81.5, 849), (81.5, 860), 0, .7), ((108.5, 849), (108.5, 860), PI, .6), ((90, 875), (110, 875), -PI / 2, .7), ((100.5, 549), (100.5, 594), 0, .55), ((102.5, 605), (102.5, 652), 0, .6), ((100.5, 745), (100.5, 774), 0, .6), ((83.5, 1015), (83.5, 1055), 0, .5)]
KERBS = [((123.4, 440), (122.6, 540), PI / 2, .35), ((113.6, 500), (113.4, 590), -PI / 2, .3), ((122.4, 610), (122.2, 705), PI / 2, .4), ((112.8, 662), (112.6, 706), -PI / 2, .4), ((121.8, 724), (122.0, 780), PI / 2, .4), ((122.6, 838), (121.6, 930), PI / 2, .33), ((79, 710.6), (106, 713), 0, .5), ((80, 825), (106, 825), 0, .5), ((80, 602), (106, 602.4), PI, .5), ((108.6, 962), (106.4, 992), PI / 2, .5)]      # along the kerb
PILES = [(256, 903, 7, 2.6), (257, 928, 4.5, 1.5), (228.5, 978, 5.5, 2.1), (273, 852, 5, 1.8), (249, 921, 4.4, 1.6), (331, 1026, 6, 2.3), (290, 548, 5, 1.7), (399, 566, 7, 2.6), (291, 588, 4, 1.4), (245, 475, 6, 2.2), (114, 838, 3.6, 1.6), (115, 870, 3.6, 1.7), (99, 742, 3, 1.3), (99, 598, 3.4, 1.5), (113, 659, 3.2, 1.4), (300, 700, 4.5, 1.5), (102, 1006, 4, 1.7), (91.5, 939.5, 2.6, 1.2), (241.5, 947, 2.6, .9)]      # x, y, radius, height: what the ploughs have pushed together
# trodden paths (x, y): people cutting across
FOOT = [[(268, 880), (276, 896), (279, 908), (282, 925)], [(253, 940), (270, 938), (279, 934)], [(254, 958), (276, 958), (289, 966)], [(205, 868), (217, 872), (236, 868), (250, 866)], [(196, 944), (206, 938), (215, 920), (232, 912)], [(396, 566), (404, 570), (410, 576)], [(222, 822), (244, 806), (268, 790), (300, 770), (330, 752), (352, 746), (381, 744)], [(381, 745), (398, 738), (407, 733)], [(396, 760), (405, 770), (416, 771)], [(396, 795), (412, 798)],
        [(392, 826), (404, 824), (414, 824)], [(270, 868), (282, 870), (300, 880), (322, 884), (342, 887)], [(258, 640), (290, 652), (320, 672), (344, 692)], [(247, 588), (270, 600), (300, 604), (340, 600), (352, 604)], [(286, 512), (300, 514), (311, 509)], [(286, 494), (300, 486)], [(122, 800), (130, 806), (136, 822), (134, 850), (130, 880), (124, 900)], [(136, 822), (143, 818)], [(236, 720), (252, 742), (262, 780), (258, 830), (250, 846)], [(346, 940), (352, 952), (362, 950)], [(356, 880), (372, 890), (396, 878)], [(388, 868), (398, 872)], [(200, 700), (188, 708), (182, 716)], [(196, 640), (190, 622), (186, 612)]]
WILD = [[(300, 720), (322, 760), (318, 800), (296, 818), (270, 812), (262, 790), (280, 760), (308, 752), (340, 770), (352, 800), (346, 850), (372, 852), (380, 800), (360, 770), (330, 730), (300, 720)], [(236, 760), (250, 790), (246, 822), (286, 836), (310, 834), (330, 790), (300, 740), (268, 720), (240, 700), (222, 650)], [(388, 745), (376, 770), (384, 800), (392, 815)]]      # snowmobile
SKIERS = [[(420, 742), (380, 790), (330, 862), (296, 850), (268, 800), (240, 770), (214, 770)], [(214, 690), (250, 690), (300, 740), (350, 760), (388, 780)], [(440, 640), (380, 660), (330, 700), (280, 712), (228, 742)], [(204, 990), (222, 1000), (300, 996), (350, 990), (385, 990)]]
@once
def rings_():
    """Outlines (x, y) from the map: arena, ball fields, stadium."""
    out = {}
    for r in te.pm.load('land'):
        n = r.get('name') or ''
        for q in te.pm.rings(r['geometry']):
            q = np.array([te.pm.sd(p) for p in q])[:, ::-1]
            if 'Rodeo Arena' in n: out['arena'] = q
            elif n.startswith('Klumker'): out['north'] = q
            elif n.startswith('Vanatta'): out['south'] = q
            elif r['class'] == 'stadium' and 900 < q[:, 1].mean() < 990: out['stadium'] = q
    return out
MAIN = np.array([(299, 949), (304, 923), (309, 915), (314, 909), (319, 905), (329, 903), (342, 905), (349, 907), (353, 911), (354, 913), (345, 974), (343, 978), (338, 984), (334, 987), (315, 984), (310, 983), (306, 978), (303, 974), (300, 959)], float)      # the big oval and the practice pen, cut out of the map's one outline
PEN = np.array([(334, 870), (327, 869), (323, 865), (322, 861), (324, 858), (325, 848), (328, 827), (331, 799), (332, 794), (345, 796), (354, 797), (366, 798), (369, 802), (363, 848), (360, 873), (354, 873), (339, 870)], float)
@once
def prints():
    """Footprints of buildings that stand here: (index in terrain.foot(), outline (x, y), record)."""
    e = EXCLUDE[0]; return [(i, q[:, ::-1], b) for i, (q, b) in enumerate(te.foot()) if e[0] < q[:, 0].mean() < e[1] and e[2] < q[:, 1].mean() < e[3] and not te.modelled(q) and b['name'] != 'Howelsen Lodge' and not te.rivdist(*q.mean(0))[0] < 1]
@once
def cams(): return np.array([J.camera(t)[0] for t in np.arange(152, 206, .5)])
def neardist(x, y, z=0.):
    """Distance from the flying camera at its closest."""
    p = np.stack(np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float), z), -1); return cKDTree(cams()).query(p)[0]

# ---- the shape of the ground ----------------------------------------------------------------------------------------
def carspots():
    """All parked cars: (x, y, heading, in a lot or at the kerb)."""
    R = random.Random(31); out = []
    for L, step, lot in ((ROWS, 2.95, True), (KERBS, 6.4, False)):
        for a, b, h, share in L:
            a, b = np.array(a, float), np.array(b, float); n = int(np.hypot(*(b - a)) / step)
            for i in range(n + 1):
                if R.random() > share: continue
                p = a + (b - a) * i / max(n, 1); out.append((p[0] + R.gauss(0, .14), p[1] + R.gauss(0, .14), h + R.gauss(0, .03) + (PI if lot and R.random() < .22 else 0), lot))
    return out
@once
def rail():
    """Track centreline every half metre, direction, height of the sleepers."""
    q = max((p for c, p in ways() if c == 'standard_gauge'), key=len); q = te.resample(q, .5)[0]; q = np.c_[gaussian_filter1d(q[:, 0], 30, mode='nearest'), gaussian_filter1d(q[:, 1], 30, mode='nearest')]; t = np.gradient(q, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); z = gaussian_filter1d(te.H(q[:, 1], q[:, 0]), 36, mode='nearest') + .42; return q, t, z
@once
def geo():
    """Distance maps, indexed [y, x], GM metres per pixel: road edge (negative on the road), paths, ski tracks, buildings, river bank, drifts behind things."""
    x0, x1, y0, y1 = RECT; nx, ny = round((x1 - x0) / GM) + 1, round((y1 - y0) / GM) + 1; P = lambda q: [((x - x0) / GM, (y - y0) / GM) for x, y in q]; edt = lambda im: distance_transform_edt(np.asarray(im) == 0).astype('f4') * GM
    def dist(L):
        I = Image.new('L', (nx, ny)); D = ImageDraw.Draw(I); [D.line(P(q), fill=1) for q in L]; return edt(I) if np.asarray(I).any() else np.full((ny, nx), 99., 'f4')
    def poly_(L):
        I = Image.new('L', (nx, ny)); D = ImageDraw.Draw(I); [D.polygon(P(q), fill=1) for q in L]; a = np.asarray(I); return edt(a) - edt(1 - a)
    g = {}; rd = np.full((ny, nx), 99., 'f4')
    for hw in sorted(set(HW.values())): rd = np.minimum(rd, dist([q for c, q in ways() if HW.get(c) == hw]) - hw)
    g['road'] = gaussian_filter(np.minimum(rd, poly_(LOTS)), 1.6); g['path'] = gaussian_filter(dist([q for c, q in ways() if c in ('path', 'footway')]) - 1.25, 1.); g['foot'] = dist([AS.curve(p, 2., .25) for p in FOOT]) - .3; g['cat'] = gaussian_filter(dist([q for c, q in ways() if c == 'track']) - 2.3, 1.); g['nord'] = gaussian_filter(dist(nordic()) - 2.4, 1.); g['house'] = poly_([q for _, q, _ in prints()]); g['arena'] = np.minimum(poly_([MAIN]), poly_([PEN]))
    S, D = np.meshgrid(np.arange(y0, y1 + .1, 1.), np.arange(x0, x1 + .1, 1.), indexing='ij'); q, zw = te.rivdist(S, D); Y, X = np.meshgrid(np.arange(ny) * GM, np.arange(nx) * GM, indexing='ij'); g['riv'], g['zw'] = (map_coordinates(a, [Y, X], order=1, mode='nearest').astype('f4') for a in (q, zw)); del X, Y
    I = Image.new('L', (nx // 2 + 1, ny // 2 + 1)); D = ImageDraw.Draw(I); h = lambda q: [(a / 2, b / 2) for a, b in P(q)]; [D.polygon(h(q), fill=255) for _, q, _ in prints()]; [D.line(h(list(q) + [q[0]]), fill=110, width=1) for q in (MAIN, PEN)]; m = np.asarray(I) / 255.; o = np.zeros_like(m); st = 2 * GM
    for i in range(1, 30): d = i * .55; s = np.roll(m, (round(d * WIND[1] / st), round(d * WIND[0] / st)), (0, 1)); o += gaussian_filter(s, .6 + .09 * i) * math.exp(-i / 11) * (i > 2)
    g['lee'] = np.repeat(np.repeat(gaussian_filter(o, 1.2), 2, 0), 2, 1)[:ny, :nx].astype('f4'); return g
def at(k, x, y):
    x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float)); r = map_coordinates(geo()[k], [np.atleast_1d(y - RECT[2]) / GM, np.atleast_1d(x - RECT[0]) / GM], order=1, mode='nearest'); return r.reshape(x.shape)
def wind(x, y): return x * WIND[0] + y * WIND[1], x * WIND[1] - y * WIND[0]
@once
def deck():
    """The road bridge inside RECT: start, unit direction, length, across, deck height, half width."""
    for (s0, d0), (s1, d1), zz in te.bridges():
        if RECT[2] < s0 < RECT[3] and max(d0, d1) < RECT[1]: a, b = sorted((np.array([d0, s0]), np.array([d1, s1])), key=lambda p: p[0]); v = (b - a) / np.hypot(*(b - a)); return a - v * 5, v, float(np.hypot(*(b - a))) + 10, np.array([v[1], -v[0]]), zz, 7.4
def roadform(x, y, k):
    """Height of the ploughed surface and its share (1 on the road)."""
    on = 1 - sm(k, -.15, .45); return .04 + .022 * pn(x, y, .8, 2) + .012 * pn(x, y, 3.1, 3) + .06 * sm(k, -1.3, 0), on
def surface(x, y, full=False):
    """Finished height; with full also road share, share of ice, distance from the river."""
    x, y = np.asarray(x, float), np.asarray(y, float); base = te.H(y, x); u, v = wind(x, y); n1, n2, n3 = pn(x, y, .055, 1), pn(x, y, .17, 2), pn(x, y, .7, 3); q, zw = at('riv', x, y), at('zw', x, y)
    k = at('road', x, y) + .30 * pn(x, y, .28, 21) + .12 * pn(x, y, 1.3, 22); hs = at('house', x, y); a, dv, L, ac, zz, hw = deck(); ox, oy = x - a[0], y - a[1]; al, off = ox * dv[0] + oy * dv[1], np.abs(ox * ac[0] + oy * ac[1]); emb = (1 - sm(off, 8, 13)) * np.where((al > 1.) & (al < L - 1.), 0, 1 - sm(np.maximum(-al, al - L), 12, 34))
    # open snow: long swells, dunes across the wind, ridges carved along it
    dune = pn(u * .11, v * .05, 1., 4); saw = 1 - np.abs(pn(u * .10, v * .42, 1., 5)) * 2.6; saw2 = 1 - np.abs(pn(u * .30, v * 1.25, 1., 6)) * 2.6; calm = sm(n1, -.45, .35); snow = .42 + .26 * n1 + .24 * dune + .10 * n2 + (.25 + .75 * calm) * (.20 * np.maximum(saw, 0) ** 2 + .09 * np.maximum(saw2, 0) ** 2) + .03 * n3
    snow += .85 * np.tanh(at('lee', x, y) / 5.5) * (1 + .5 * n2) - .28 * np.exp(-((hs - .7) / .55) ** 2)
    ar = at('arena', x, y); snow = np.where(ar < 0, snow * (.55 + .45 * sm(-ar, 6, 0)), snow)
    for d, wd, low, rim in ((at('cat', x, y) + .3 * n3, 1., .17, .10), (at('nord', x, y), .5, .16, .13), (at('foot', x, y) + .10 * pn(x, y, 1.1, 9), .35, .24, .05), (at('path', x, y) + .12 * n3, .45, .10, .16)): w = sm(d, 0, wd); snow = snow * w + np.minimum(snow, low + .25 * (snow - .4) + .012 * n3) * (1 - w) + rim * np.exp(-((d - wd * .9) / (.45 * wd + .12)) ** 2)
    rh, on = roadform(x, y, k); wide = sm(pn(x, y, .13, 7), -.35, .35); lump = np.abs(pn(x, y, 1.9, 11)) * .30 + np.abs(pn(x, y, 5.2, 12)) * .16; ridge = np.exp(-(np.abs(k - .95) / (.75 + .3 * wide)) ** 2.4) * np.maximum(0, .30 + .42 * wide + .40 * pn(x, y, .31, 13) + lump) * (hs > .8); h = rh * on + snow * (1 - on) + ridge
    for px, py, r, ph in PILES:
        d = np.hypot(x - px, (y - py) * (1 + .3 * math.sin(px))) / r
        if d.min() < 1.2: d = d + .22 * pn(x, y, .45, 14); h = h + ph * np.clip(1 - d * d, 0, 1) ** .75 * (.8 + .9 * np.abs(pn(x, y, .9, 15)) + .45 * np.abs(pn(x, y, 2.6, 16)))
    h = np.where(hs < .35, np.minimum(h, .16), h)
    # the river's edge: undercut banks, a ledge of ice, open water, bars with snow on them
    q2 = q + 1.5 * pn(x, y, .10, 31) + .7 * pn(x, y, .37, 32) + .22 * pn(x, y, 1.5, 33); own = zw + .30 + .85 * sm(q2, .2, 3.2) + .42 * np.maximum(q2 - 2.5, 0) + .25 * n3 * sm(q2, 0, 2); w = sm(q, 5, 13); b = np.minimum(own, np.maximum(base, zw + .55)) * (1 - w) + base * w; b = b * (1 - emb) + np.maximum(base, zz - .02) * emb
    bank = b + h * sm(q2, -.2, 2.0); shelf = 1.0 + 3.4 * np.clip(pn(x, y, .06, 34) + .30, 0, 1) + 1.1 * pn(x, y, .33, 35); ledge = zw + .15 + .06 * n3 + .05 * np.maximum(0, pn(x, y, .9, 36)); wet = sm(-q2, shelf, shelf + .35); fl = pn(x * .16, y * .045, 1., 37) + .22 * pn(x, y, .5, 38); bar = zw + np.clip((fl - .33) * 7., -.7, .36) + .05 * n3; low = np.maximum(ledge * (1 - wet) + (zw - .7) * wet, np.where(q < -5, bar, -99)); t = sm(q2, -.25, .15); z = low * (1 - t) + bank * t
    # railway bed
    rq, rt, rz = rail(); near = np.abs(x - np.interp(y, *(lambda i: (rq[i, 1], rq[i, 0]))(np.argsort(rq[:, 1])))) < 9
    if near.any():
        d, i = _rt().query(np.stack([x[near], y[near]], -1)); e = z[near]; w = 1 - sm(d + .25 * n2[near], 2.0, 4.6); bed = rz[i] + .02 * n3[near] + .06 * np.exp(-((d - 1.35) / .3) ** 2) - .5 * sm(d, 1.7, 4.2); cross = on[near]; bed = np.where(cross > .5, rz[i] + .13, bed); z = z.copy(); z[near] = e * (1 - w) + bed * w
    if not full: return z
    return z, on * sm(q2, 0, 1), np.where(q2 < .3, 1., 0.), q2
@once
def _rt(): return cKDTree(rail()[0])
def height(x, y):
    x, y = np.broadcast_arrays(np.atleast_1d(np.asarray(x, float)), np.atleast_1d(np.asarray(y, float))); r = surface(x, y); e = np.minimum(np.minimum(x - RECT[0], RECT[1] - x), np.minimum(y - RECT[2], RECT[3] - y)); b = te.ss(e, 0, 8); r = r * b + te.H(y, x) * (1 - b); return r if r.size > 1 else float(r[0])

# ---- tracks: a map of fine relief, wear and dirt --------------------------------------------------------------------
class Marks:
    def __init__(s): s.nx, s.ny = round((RECT[1] - RECT[0]) / MR), round((RECT[3] - RECT[2]) / MR); s.h, s.w, s.d = (np.zeros((s.ny, s.nx), 'f4') for _ in range(3)); s.g = np.random.default_rng(12)
    def put(s, x, y, dh, wear, dirt=0.):
        i, j = ((y - RECT[2]) / MR).astype(int), ((x - RECT[0]) / MR).astype(int); m = (i >= 0) & (i < s.ny) & (j >= 0) & (j < s.nx); i, j = i[m], j[m]; f = lambda a: np.broadcast_to(a, x.shape)[m]; dh = f(dh); s.h[i, j] = np.where(dh < 0, np.minimum(s.h[i, j], dh), np.maximum(s.h[i, j], dh)); s.w[i, j] = np.maximum(s.w[i, j], f(wear)); s.d[i, j] = np.maximum(s.d[i, j], f(dirt))
    def groove(s, p, off=(0,), w=.12, depth=.05, wear=.5, dirt=0., wob=.12, soft=1., cleat=0., gap=0.):
        """Grooves along a line at the given offsets: w = half width."""
        p = AS.curve(p, soft, .07)
        if len(p) < 20: return
        t = np.gradient(p, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-9; n = np.c_[t[:, 1], -t[:, 0]]; a = np.arange(len(p)) * .07; k = int(s.g.integers(99)); c = np.linspace(-1.9, 1.9, max(5, int(3.8 * w / .06))); e = np.abs(c); pf = -depth * (1 - sm(e, .75, 1.1)) + .4 * depth * np.exp(-((e - 1.4) / .24) ** 2); wo = wob * pn(a, 0 * a, .06, k) * 2 + .3 * wob * pn(a, 0 * a, .35, k + 1); amp = .75 + .6 * pn(a, 0 * a, .23, k + 2); amp = amp * sm(pn(a, 0 * a, .05, k + 3), gap - .75, gap - .55) if gap else amp
        if cleat: amp = amp * (.55 + .45 * (np.sin(a * 2 * PI / cleat) > 0))
        for o in off: l = o + wo; q = p[:, None] + n[:, None] * (l[:, None] + c[None] * w)[..., None]; s.put(q[..., 0].ravel(), q[..., 1].ravel(), (pf[None] * amp[:, None]).ravel(), (wear * amp[:, None] * (e < 1.1)).ravel(), (dirt * amp[:, None] * (e < 1.1)).ravel())
    def feet(s, p, depth=.10, soft=1.5, stride=.72):
        q = AS.curve(p, soft, .05); t = np.gradient(q, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-9; i = np.arange(5, len(q) - 5, int(stride / .05)); sg = np.where(np.arange(len(i)) % 2, 1, -1); c = q[i] + np.c_[t[i, 1], -t[i, 0]] * (sg * .13 + s.g.normal(0, .04, len(i)))[:, None] + s.g.normal(0, .04, (len(i), 2)); U, V = np.meshgrid(np.linspace(-.16, .16, 6), np.linspace(-.07, .07, 3)); U, V = U.ravel(), V.ravel(); x = c[:, :1] + t[i, :1] * U + t[i, 1:] * V; y = c[:, 1:] + t[i, 1:] * U - t[i, :1] * V; s.put(x.ravel(), y.ravel(), np.repeat(-depth * s.g.uniform(.6, 1.1, len(i)), len(U)), .35)
@once
def marks():
    """Everything that has rolled, walked and slid here. Returns [y, x, 3]: relief H0..H1 as 0..1, wear, dirt."""
    M = Marks(); g = M.g; T = (-.76, .76)
    for c, p in ways():
        if c in HW:
            m = HW[c] > 4; lanes = (-2.1, 2.1, -1.8, 1.7, -2.5, 2.3) if m else (-.5, .45, .1)
            for l in lanes: M.groove(p, [l + o for o in T], .13, .035, g.uniform(.6, 1.), g.uniform(.15, .7), .22 if m else .4, 3.)
            if m: M.groove(p, (-.7, .5, -3.4, 3.5), .16, .02, .3, .2, .5, 3., gap=.5)
        if c == 'path': [M.feet(p + g.normal(0, .3, 2), .04, 3.) for _ in range(5)]; M.groove(p, (-.4, .4), .07, .025, .3, 0., .2, 2.)
        if c == 'track': M.groove(p, (-1.05, 1.05), .42, .05, .35, 0., .3, 4., cleat=.36); M.groove(p, T, .12, .05, .4, .1, .5, 4.)
    for a, b, h, _ in ROWS:                                  # driving along the rows, then in and out of the bays
        a, b = np.array(a, float), np.array(b, float); n = np.array([math.cos(h), math.sin(h)]); v = (b - a) / np.hypot(*(b - a))
        for o in (5.2, 6.4, 7.3): M.groove([a + n * o - v * 5, (a + b) / 2 + n * (o + g.normal(0, .4)), b + n * o + v * 5], T, .13, .035, g.uniform(.5, .9), g.uniform(.2, .6), .5, 6.)
        for i in range(int(np.hypot(*(b - a)) / 2.95) + 1):
            if g.random() < .8: p = a + v * i * 2.95; q = g.choice((-1, 1)); M.groove([p - n * 1.5, p + n * 2.8, p + n * 5.6 + v * q * 1.8, p + n * 6.6 + v * q * 6], T, .12, .035, .6, g.uniform(0, .5), .1, 1.6)
    q = nordic()
    for p in q: M.groove(p, (-1.0, -.78, .78, 1.0), .055, .05, .30, 0., .03, 5.); M.groove(p, (0, .4, -.4), .10, .015, .12, 0., .5, 5., gap=.45)
    for p in WILD: M.groove(p, (0,), .22, .09, .30, 0., .4, 9., cleat=.5); M.groove(p, (-.48, .48), .06, .05, .2, 0., .4, 9.)
    for p in SKIERS: M.groove(p, (-.13, .13), .06, .06, .25, 0., .8, 9.); M.groove(np.array(p) + 1.4, (-.13, .13), .06, .06, .25, 0., 1.1, 9.)
    for p in FOOT: [M.feet(np.array(p) + g.normal(0, .22, 2), .08, 2.) for _ in range(6)]
    for _ in range(26):                                      # single walkers, dogs and deer in the open snow
        a = np.array([g.uniform(215, 430), g.uniform(420, 1040)]); h = g.uniform(0, 6.3); P = [a]
        for _ in range(int(g.integers(3, 8))): h += g.normal(0, .5); P.append(P[-1] + 16 * np.array([math.cos(h), math.sin(h)]))
        M.feet(P, .11, 6., g.choice((.5, .72, .9)))
    for ring in (MAIN, PEN):                                 # riders have been round
        c = ring.mean(0)
        for f in (.88, .84, .78, .70): M.feet(c + (np.r_[ring, ring[:2]] - c) * f, .07, 5., .5)
    for f in (rings_()['north'], rings_()['south']):         # children have run about on the ball fields
        c = f.mean(0)
        for _ in range(9): a = c + g.normal(0, 13, 2); M.feet([a + g.normal(0, 9, 2) for _ in range(6)], .09, 5., .6)
    rq, rt_, _ = rail(); M.groove(rq[::8], (-.60, .60), .07, .05, .3, .2, 0., 4.); M.groove(rq[::8], (-1.5, 1.5), .5, .02, .2, .15, .6, 4.)
    h = gaussian_filter(M.h, .55); a = np.empty((M.ny, M.nx, 3), 'f4'); a[..., 0] = np.clip((h - H0) / (H1 - H0), 0, 1); del h; a[..., 1] = np.clip(gaussian_filter(M.w, .6), 0, 1); a[..., 2] = np.clip(gaussian_filter(M.d, .9), 0, 1); return a

# ---- snow, seen from the air ----------------------------------------------------------------------------------------
def snowmat():
    def f(N):
        g = N.n('NewGeometry').outputs['Position']; p = N.n('SeparateXYZ', Vector=g).outputs; mr = lambda v, a, b: N.n('MapRange', {'clamp': False}, i0=v, i1=a, i2=b).outputs[0]; A = lambda k: N.attr(k).outputs['Fac']; mul, add = (lambda *a: functools.reduce(lambda q, r: N.m('MULTIPLY', q, r), a)), (lambda *a: functools.reduce(lambda q, r: N.m('ADD', q, r), a)); far = N.n('CameraData').outputs['View Distance']
        a = marks(); im = shared('valleymarks', lambda: te.picture('valleymarks', a)); marks.cache_clear(); t = N.n('SeparateColor', i0=N.n('TexImage', {'image': im, 'interpolation': 'Cubic', 'extension': 'EXTEND'}, Vector=N.n('CombineXYZ', X=mr(p[0], RECT[0], RECT[1]), Y=mr(p[1], RECT[2], RECT[3])).outputs[0]).outputs[0]).outputs
        turn = N.n('Mapping', Vector=g, Rotation=(0, 0, math.atan2(WIND[1], WIND[0]) * -1.)).outputs[0]; W = lambda sx, sy, d=4, r=.6: N.noise(1., d, r, N.n('Mapping', Vector=turn, Scale=(sx, sy, .3)).outputs[0]); rd, ed, ice = A('rd'), A('ed'), A('ice'); open_ = N.m('SUBTRACT', 1, rd)
        rib, ribs, big, fine = W(.28, 1.5, 5), W(1.1, 5.5, 4), W(.05, .17, 4), N.noise(2.4, 5, .62, g); ridge = N.m('SUBTRACT', 1, N.m('ABSOLUTE', N.m('MULTIPLY', N.m('SUBTRACT', rib, .5), 5.)), clamp=True); near = N.step(far, 130, 40)
        hgt = add(mul(ridge, open_, .19), mul(ribs, open_, .07), mul(fine, .06), mul(N.noise(11, 4, .65, g), near, .012)); b0 = N.n('Bump', Strength=.85, Distance=1., Height=hgt); bmp = N.n('Bump', Strength=1., Distance=H1 - H0, Height=t[0], Normal=b0.outputs[0]).outputs[0]
        hol = N.step(t[0], .60, .15); base = N.mix(N.step(big, .34, .66), (.77, .825, .925, 1), (.90, .93, .98, 1)); base = N.mix(mul(N.step(ribs, .56, .36), open_, .45), base, (.68, .745, .885, 1)); base = N.mix(mul(ridge, N.step(rib, .5, .62), open_, .5), base, (.93, .95, .985, 1)); base = N.mix(A('rim'), base, (.835, .878, .948, 1)); base = N.mix(mul(hol, .72), base, (.42, .49, .66, 1)); base = N.mix(mul(ice, N.step(fine, .4, .62), .5), base, (.50, .63, .74, 1))
        st = N.noise(.55, 6, .68, g); pack = N.mix(N.step(st, .32, .68), (.40, .42, .47, 1), (.70, .74, .81, 1)); grime = mul(N.step(add(t[1], mul(N.m('SUBTRACT', fine, .5), .9), mul(N.m('SUBTRACT', st, .5), 1.1)), .42, .95), .85); pack = N.mix(grime, pack, N.mix(N.step(add(t[2], mul(N.m('SUBTRACT', st, .5), 1.3)), .3, .8), (.31, .325, .36, 1), (.085, .083, .085, 1))); base = N.mix(rd, base, pack); base = N.mix(mul(t[1], open_, .5), base, (.50, .56, .69, 1))
        glow_ = N.n('VectorMath', {'operation': 'DOT_PRODUCT'}, i0=bmp, i1=(-.60, -.80, 0.)).outputs['Value']; rel = N.n('MapRange', i0=glow_, i1=-.32, i2=.18, i3=.52, i4=1.27).outputs[0]; base = N.mix(1., base, N.n('CombineColor', i0=rel, i1=N.m('POWER', rel, .92), i2=N.m('POWER', rel, .72)).outputs[0], 'MULTIPLY')      # the last glow over the end of the street is a little brighter than the rest of the sky: too soft for the sky picture, but it is what shows wind and tracks in snow at dusk
        sh = principled(N, Base_Color=base, Roughness=N.m('SUBTRACT', .62, mul(rd, grime, .30)), Normal=bmp, Specular_IOR_Level=.4, Sheen_Weight=.08); em = N.n('Emission', Color=N.mix(1., base, (1, .62, .30, 1), 'MULTIPLY'), Strength=mul(ed, .62)); N.out(te.cheap(N, te.haze(N, N.n('AddShader', i0=sh, i1=em))))      # em: towards the rim, the lamp light terrain.py paints on its snow
    return te.nosample(mat('valleysnow', f))
def ground(col, fine=1., only=None):
    """Tiles with finer meshes where the camera passes low; the rim lies on terrain.py's ground. only: (x0, x1, y0, y1), for quick looks."""
    x0, x1, y0, y1 = RECT; nx, ny = 18, 33; X, Y = np.linspace(x0, x1, nx + 1), np.linspace(y0, y1, ny + 1); V, Nn, F, at_, n = [], [], [], dict(rd=[], ice=[], ed=[], rim=[]), 0; Lm = te.rasters()[1]
    for a, b in zip(X, X[1:]):
        for c, d in zip(Y, Y[1:]):
            m = ((a + b) / 2, (c + d) / 2)
            if only and not (only[0] - 12 < m[0] < only[1] + 12 and only[2] - 12 < m[1] < only[3] + 12): continue
            D = float(neardist(*m, float(te.H(m[1], m[0])))); wet = abs(float(at('riv', *m))) < 26; r = fine * float(np.interp(D, (30, 60, 110, 200, 340), (.20, .27, .48, .85, 1.4))) * (.8 if wet else 1); i, j = max(8, round((b - a) / r)), max(8, round((d - c) / r)); xs, ys = np.linspace(a - (b - a) / i, b + (b - a) / i, i + 3), np.linspace(c - (d - c) / j, d + (d - c) / j, j + 3); x, y = np.meshgrid(xs, ys); z, rd, ice, _ = surface(x, y, True); e = np.minimum(np.minimum(x - x0, x1 - x), np.minimum(y - y0, y1 - y)); bl = te.ss(e, 0, 8); z = z * bl + te.H(y, x) * (1 - bl); gy, gx = np.gradient(z, ys, xs); nn = np.stack([-gx, -gy, np.ones_like(z)], -1); nn /= np.linalg.norm(nn, axis=-1, keepdims=True); L = np.clip(te.at(Lm, y, x), 0, 3) * (1 - te.ss(e, 0, 18))
            cut = lambda q: np.pad(q[1:-1, 1:-1], [(1, 1), (1, 1)] + [(0, 0)] * (q.ndim - 2), 'edge'); x, y, z = cut(x), cut(y), cut(z).copy(); z[[0, -1]] -= .5; z[1:-1, 0] -= .5; z[1:-1, -1] -= .5; k = np.arange(x.size).reshape(x.shape) + n; n += x.size; V.append(np.stack([x, y, z], -1).reshape(-1, 3).astype('f4')); Nn.append(cut(nn).reshape(-1, 3).astype('f4')); F.append(np.stack([k[:-1, :-1], k[:-1, 1:], k[1:, 1:], k[1:, :-1]], -1).reshape(-1, 4).astype('i4')); [at_[w].append(cut(q).ravel().astype('f4')) for w, q in (('rd', rd * bl), ('ice', ice), ('ed', L), ('rim', 1 - te.ss(e, 2, 30)))]
    o = te.mesh(col, 'valley_ground', np.concatenate(V), [np.concatenate(F)], [snowmat()], attrs={k: np.concatenate(v) for k, v in at_.items()}, smooth=True); o.data.normals_split_custom_set_from_vertices(np.concatenate(Nn)); return o
def carve(col):
    """Makes room in terrain.py's collection."""
    x0, x1, y0, y1 = RECT; e = .05
    for o in list(col.all_objects):
        if o.type == 'LIGHT':
            if o.name.startswith('bridge') and x0 < o.location.x < x1 and y0 < o.location.y < y1: bpy.data.objects.remove(o)
            continue
        if o.type != 'MESH' or not o.name.startswith(('hill', 'ground_town', 'townhouses', 'yard_', 'cot', 'rfir', 'fir', 'asp', 'yampa', 'boulders', 'bridges', 'deck')) or o.name.startswith('hillfir'): continue
        me = o.data; n = len(me.vertices); v = np.empty(n * 3, 'f'); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3); ins = lambda p, q=0.: (p[:, 0] > x0 + q) & (p[:, 0] < x1 - q) & (p[:, 1] > y0 + q) & (p[:, 1] < y1 - q)
        if o.name.startswith(('hill', 'ground_town')): v[ins(v, e), 2] -= 6.
        elif o.name.startswith(('townhouses', 'bridges')):
            q = v.reshape(-1, 4, 3); m = q.mean(1); k = ins(m) & ~np.any([(np.abs(m[:, 1] - f[:, 0].mean()) < np.ptp(f[:, 0]) / 2 + 1.5) & (np.abs(m[:, 0] - f[:, 1].mean()) < np.ptp(f[:, 1]) / 2 + 1.5) for f in kept()] or [np.zeros(len(m), bool)], 0); q[k] = (0, 0, -900)
        elif o.name.startswith('yampa'): k = (v[:, 1] > y0 + 3) & (v[:, 1] < y1 - 3) & (v[:, 0] < x1); v[k, 2] -= 6.
        elif o.name.startswith('boulders'): q = v.reshape(-1, 12, 3); q[ins(q.mean(1))] = (0, 0, -900)
        elif o.name.startswith('deck'): v[np.full(n, bool(ins(v.mean(0)[None])[0]))] = (0, 0, -900)
        else: v[ins(v), 2] -= 900
        me.vertices.foreach_set('co', v.ravel()); me.update()
@once
def kept():
    """Footprints at the edge of RECT that stay with terrain.py."""
    x0, x1, y0, y1 = RECT; mine = {i for i, _, _ in prints()}; return [q for i, (q, _) in enumerate(te.foot()) if i not in mine and not te.modelled(q) and q[:, 1].max() > x0 - 2 and q[:, 1].min() < x1 + 2 and q[:, 0].max() > y0 - 2 and q[:, 0].min() < y1 + 2]

# ---- river, bridges, railway ----------------------------------------------------------------------------------------
def watermat():
    def f(N):
        g = N.n('NewGeometry').outputs['Position']; fl = lambda a, b, d=4: N.noise(1., d, .6, N.n('Mapping', Vector=g, Scale=(a, b, 1.)).outputs[0]); far = N.n('CameraData').outputs['View Distance']; rp = N.n('Bump', Strength=N.m('ADD', .12, N.m('MULTIPLY', N.step(fl(.12, .05), .45, .62), .5)), Distance=.10, Height=N.m('ADD', fl(2.6, .9, 3), N.m('MULTIPLY', fl(8., 4., 2), .3)))
        w = principled(N, Base_Color=(.006, .011, .015, 1), Roughness=.09, Specular_IOR_Level=.55, Normal=rp.outputs[0]); sl = principled(N, Base_Color=(.42, .50, .60, 1), Roughness=.6); k = N.m('MULTIPLY', N.step(N.m('ADD', N.m('MULTIPLY', fl(.75, .07, 5), .8), N.m('MULTIPLY', N.noise(2.2, 4, .6, g), .28)), .60, .72), .55); N.out(te.haze(N, N.n('MixShader', i0=k, i1=w, i2=sl)))      # frazil drifts down the current in streaks
    return mat('valleywater', f)
def ico(sub=2):
    import bmesh; b = bmesh.new(); bmesh.ops.create_icosphere(b, subdivisions=sub, radius=1.); v = np.array([q.co for q in b.verts]); f = np.array([[q.index for q in p.verts] for p in b.faces]); b.free(); return v, f
def bouldergeo(v):
    p, f = ico(3); p = p * (1 + .30 * pn(p[:, 0] + v * 3, p[:, 1] + p[:, 2] * 1.7, 1.1, v)[:, None] + .10 * pn(p[:, 0] * 2 + p[:, 2], p[:, 1] * 2, 2.1, v + 9)[:, None]) * (1.15, .9, .62); up = sm(p[:, 2], .06, .34); p[:, 2] += .20 * up + .05 * pn(p[:, 0], p[:, 1], 2.5, v) * up; me = bpy.data.meshes.new(f'boulder{v}'); me.from_pydata(p, [], f.tolist()); me.materials.append(te.bark((.06, .055, .05), .12)); me.shade_smooth(); return me
def river(col):
    p, w, z = te.yampa(); m = (p[:, 0] > RECT[2] - 2) & (p[:, 0] < RECT[3] + 2) & (p[:, 1] < RECT[1]); p, w, z = p[m], w[m], z[m]; v = np.gradient(p, axis=0); v /= np.hypot(*v.T)[:, None]; o = (w + 5)[:, None] * np.linspace(-1, 1, 9); q = p[:, None] + np.stack([-v[:, 1], v[:, 0]], -1)[:, None] * o[..., None]; n, k = o.shape; i = np.arange(n * k).reshape(n, k); te.mesh(col, 'valley_water', np.stack([q[..., 1], q[..., 0], np.broadcast_to(z[:, None], o.shape)], -1).reshape(-1, 3), [np.stack([i[:-1, 1:], i[:-1, :-1], i[1:, :-1], i[1:, 1:]], -1).reshape(-1, 4)], [watermat()], smooth=True)
    g = np.random.default_rng(6); n = 0; a, dv, L, ac, _, hw = deck()
    for _ in range(420):
        i = g.integers(5, len(p) - 5); c = p[i] + np.array([-v[i, 1], v[i, 0]]) * w[i] * g.choice((-1, 1)) * (1.05 - .8 * g.random() ** 1.7); x, y = c[1], c[0]; r = .28 + .85 * g.random() ** 2.6; q = float(at('riv', [x], [y])[0])
        if abs((x - a[0]) * ac[0] + (y - a[1]) * ac[1]) < hw + 1 or q > 1: continue
        inst(col, shared(('boulder', n % 5), lambda v_=n % 5: bouldergeo(v_)), Matrix.Translation((x, y, float(z[i]) + r * g.uniform(-.05, .15))) @ Matrix.Rotation(g.uniform(0, 6.3), 4, 'Z') @ Matrix.Diagonal((r * g.uniform(.8, 1.3), r, r * g.uniform(.8, 1.1), 1))); n += 1
    return n
CONC = lambda: plain((.24, .235, .23), .85, bump=.02)
STEEL = lambda: plain((.10, .105, .11), .5, .6)
def patchmesh(col, name, x, y, z, rd=1.): i = np.arange(x.size).reshape(x.shape); f = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4); P = np.stack([x, y, z], -1).reshape(-1, 3); f = f if np.cross(P[f[0, 1]] - P[f[0, 0]], P[f[0, 3]] - P[f[0, 0]])[2] > 0 else f[:, ::-1]; return te.mesh(col, name, P, [f], [snowmat()], attrs=dict(rd=np.broadcast_to(rd, x.shape).ravel()), smooth=True)
def bridge(col):
    """Fifth Street over the Yampa: a plain three-span concrete girder bridge, rails strung with lights."""
    a, v, L, u, zz, hw = deck(); M = Matrix(((v[0], u[0], 0, a[0]), (v[1], u[1], 0, a[1]), (0, 0, 1, zz), (0, 0, 0, 1))); b = Build(col, 'bridge5'); b.M = M; c, st = CONC(), STEEL(); W = hw
    b.box(0, L, -W, W, -.42, -.05, c, .02); [b.box(0, L, y - .22, y + .22, -1.35, -.42, c, .02) for y in np.linspace(-W + 1, W - 1, 6)]; [b.box(0, L, s * W - .05 * (s < 0) - (.30 if s > 0 else 0), s * W + (.30 if s < 0 else .05), -.62, .28, c, .03) for s in (-1, 1)]
    zw = float(at('zw', [a[0] + v[0] * L / 2], [a[1]])[0]) - zz
    for t in (.33, .67): b.box(L * t - .55, L * t + .55, -W + .5, W - .5, zw - 1.2, -1.85, c, .12); b.box(L * t - .75, L * t + .75, -W + .1, W - .1, -1.85, -1.35, c, .05)
    for q in (0, L): b.box(q - .6, q + .6, -W - .3, W + .3, zw - 1, -.44, c, .04); [b.box(min(q, q + e * 6), max(q, q + e * 6), s * (W + .1) - .2, s * (W + .1) + .2, zw - .5, -.1, c, .04) for s in (-1, 1) for e in ((-1,) if q == 0 else (1,))]
    for s in (-1, 1):
        y = s * (W - .15); [b.box(0, L, y - .035, y + .035, h, h + .07, st, .01) for h in (.42, .68, .94, 1.20)]; n = round(L / 2.4); [b.box(L * i / n - .05, L * i / n + .05, y - .05, y + .05, .28, 1.27, st, .008) for i in range(n + 1)]; b.box(0, L, y - .05, y + .05, 1.275, 1.36, SNOW(), .03); [b.box(0, L, y - .04, y + .04, h + .07, h + .10, SNOW(), 0) for h in (.42, .68, .94)]
        bulbs(col, [M @ Vector((q, y - s * .02, 1.24)) for q in np.arange(.2, L, .45)], GOLD, .045)
        for t in (.03, .35, .66, .97): lamp(col, *(M @ Vector((L * t, y - s * .55, 0)))[:2], math.atan2(-u[1] * s, -u[0] * s), zz + .2, 300, 5.6)
    b.finish(); t, o = np.meshgrid(np.linspace(-.6, L + .6, 220), np.linspace(-W + .32, W - .32, 72), indexing='ij'); x, y = a[0] + v[0] * t + u[0] * o, a[1] + v[1] * t + u[1] * o; side = np.abs(o) - (W - 2.0); h = np.where(side < 0, .03 + .02 * pn(x, y, .9, 2) + .28 * np.exp(-((side + .25) / .33) ** 2) * (1 + pn(x, y, .5, 8)), .24 + .03 * pn(x, y, .8, 4)); patchmesh(col, 'bridge5_snow', x, y, zz + h, np.clip(1 - sm(side, -.5, -.2) + .5 * (side > .2), 0, 1))
def footbridge(col):
    """Core Trail over the river beside Ninth Street: a steel truss with a trodden deck."""
    q = next((p for c, p in ways() if c == 'path' and len(p) > 100 and (np.abs(p[:, 1] - 428) < 6).any() and p[:, 0].min() < 155), None)
    if q is None: return
    k = (q[:, 0] > 148) & (q[:, 0] < 199) & (np.abs(q[:, 1] - 428) < 12); q = q[k]; a, c = q[0], q[-1]; L = float(np.hypot(*(c - a))); v = (c - a) / L; u = np.array([v[1], -v[0]]); z0 = max(float(te.H(a[1], a[0])), float(te.H(c[1], c[0])), float(at('zw', [170], [428])[0]) + 2.4) + .3; b = Build(col, 'footbridge'); b.M = Matrix(((v[0], u[0], 0, a[0]), (v[1], u[1], 0, a[1]), (0, 0, 1, z0), (0, 0, 0, 1))); st = plain((.16, .075, .045), .75, .3); n = round(L / 2.6)
    b.box(0, L, -1.5, 1.5, -.30, -.12, st); [b.box(e - 1.2, e + 1.2, -1.9, 1.9, -5, -.3, CONC(), .04) for e in (0, L)]
    for s in (-1, 1):
        y = s * 1.55; [b.box(0, L, y - .07, y + .07, h, h + .14, st) for h in (-.32, 1.35)]; b.box(0, L, y - .07, y + .07, 1.493, 1.58, SNOW(), .02); [b.box(L * i / n - .05, L * i / n + .05, y - .05, y + .05, -.3, 1.4, st) for i in range(n + 1)]
        for i in range(n): p, r = L * i / n, L * (i + 1) / n; p, r = (p, r) if i % 2 else (r, p); b.mesh([(p, y - .03, -.2), (p, y + .03, -.2), (r, y + .03, 1.35), (r, y - .03, 1.35), (p + .07, y - .03, -.2), (p + .07, y + .03, -.2), (r + .07, y + .03, 1.35), (r + .07, y - .03, 1.35)], [(0, 1, 2, 3), (7, 6, 5, 4), (0, 3, 7, 4), (1, 5, 6, 2)], st)
    b.finish(); t, o = np.meshgrid(np.linspace(-.5, L + .5, 120), np.linspace(-1.47, 1.47, 9), indexing='ij'); x, y = a[0] + v[0] * t + u[0] * o, a[1] + v[1] * t + u[1] * o; patchmesh(col, 'footbridge_snow', x, y, z0 - .06 + .12 * np.abs(o / 1.47) ** 3 + .02 * pn(x, y, 1.1, 3), .25)
def railway(col):
    """One line of track, cleared by the last train; poles beside it, lights where it crosses Fifth Street."""
    q, t, z = rail(); m = (q[:, 1] > RECT[2]) & (q[:, 1] < RECT[3]); q, t, z = q[m], t[m], z[m]; n = np.c_[t[:, 1], -t[:, 0]]; k = Mk(); top = plain((.42, .43, .45), .25, 1.); rust = plain((.12, .07, .045), .8, .2)
    for s in (-1, 1):
        c = q + n * s * .7525; f = lambda o, h: np.c_[c + n * o, z + h]; k.grid(np.stack([f(-.07, .0), f(-.025, .03), f(-.036, .115), f(-.036, .15)], 1), rust); k.grid(np.stack([f(.036, .15), f(.036, .115), f(.025, .03), f(.07, .0)], 1), rust); k.grid(np.stack([f(-.036, .15), f(.036, .15)], 1), top)
    g = np.random.default_rng(2); i = np.arange(0, len(q), 1); i = i[(pn(q[:, 1], 0 * i, .03, 6) > -.05) & (g.random(len(q)) < .75)]
    for s in (-1, 1):
        for j in i: c = q[j] + n[j] * s * 1.18; X, Y = np.r_[n[j] * .16, 0], np.r_[t[j] * .11, 0]; e = np.r_[c, z[j] + .075]; k.add([e - X - Y, e + X - Y, e + X + Y, e - X + Y], [(0, 1, 2, 3)] if np.cross(X, Y)[2] > 0 else [(3, 2, 1, 0)], rust, flat=True)
    col.objects.link(bpy.data.objects.new('valley_rails', k.mesh('valley_rails'))); w = Mk(); P = []; wm = plain((.02, .02, .022), .6)
    for y in np.arange(418, 1056, 43.):
        j = int(np.argmin(np.abs(q[:, 1] - y))); c = q[j] + n[j] * (5.6 if n[j][0] > 0 else -5.6)
        if abs(y - 945) < 14 or at('road', [c[0]], [c[1]])[0] < 1: continue
        zz = height(*c); [inst(col, me, Matrix.Translation((*c, zz)) @ Matrix.Rotation(math.atan2(t[j][1], t[j][0]) + PI / 2, 4, 'Z'), None, sh) for me, sh in ST_bake('utilpole0', lambda e: AS.polegeo(e, False))]; P.append(np.r_[c, zz])
    for a, b in zip(P, P[1:]):
        for o, h, r in ((-1.05, 9.2, .010), (-.45, 9.2, .010), (1.05, 9.2, .010), (0, 7.2, .02)): s = np.linspace(0, 1, 13)[:, None]; e = a * (1 - s) + b * s + (o, 0, h); e[:, 2] -= .8 * 4 * (s * (1 - s))[:, 0]; w.tube(e, r, wm, 4)
    w.V and col.objects.link(bpy.data.objects.new('valley_wires', w.mesh('valley_wires')))
    a, dv, L, ac, zz, _ = deck(); j = int(np.argmin(np.hypot(*(q - (np.interp(945, q[:, 1], q[:, 0]), 945)).T))); yy = 945.
    for s in (-1, 1): crossing(col, q[j][0] + s * 4.2, yy + s * 6.8, float(height(q[j][0] + s * 4.2, yy + s * 6.8)), 0 if s > 0 else PI)
from blocks.streetscape import bake as ST_bake
def crossing(col, x, y, z, a):
    """Crossbuck, two dark lamps and a raised barrier arm."""
    def geo_(t):
        b = Build(t, 'xing'); g, w, r, k = plain((.40, .41, .42), .4, .7), plain((.75, .75, .73), .5), plain((.45, .02, .02), .4), plain((.02, .02, .02), .5); b.box(-.06, .06, -.06, .06, -.5, 4.1, g, .01); b.box(-.25, .25, -.35, .15, 0, 1.2, g, .03)
        for s in (-1, 1): b.M = Matrix.Translation((0, 0, 3.55)) @ Matrix.Rotation(s * PI / 4, 4, 'Y'); b.box(-.62, .62, .07 + .02 * (s > 0), .085 + .02 * (s > 0), -.11, .11, w, .003); b.M = Matrix(); b.box(s * .38 - .16, s * .38 + .16, .05, .20, 2.55, 2.87, k, .05)
        b.box(-.4, .4, .04, .08, 2.68, 2.73, g, 0); b.M = Matrix.Translation((.32, -.1, 1.1)) @ Matrix.Rotation(math.radians(6), 4, 'Y')
        for i in range(12): b.box(-.05, .05, -.02, .02, i * .55, i * .55 + .545, (r, w)[i % 2], 0)
        b.finish(); snow_slab(t, TRS(0, -.1, 1.2), .5, .5, .18, .06)
    [inst(col, me, Matrix.Translation((x, y, z)) @ Matrix.Rotation(a, 4, 'Z'), None, sh) for me, sh in ST_bake('valleycrossing', geo_)]

# ---- lamps ----------------------------------------------------------------------------------------------------------
def lampgeo(H):
    k = Mk(); g = plain((.10, .10, .105), .45, .6); k.tube([(0, 0, -.6), (0, 0, H * .5), (0, 0, H)], (.085, .07, .055), g, 8, cap=True); k.tube([(0, 0, H - .5), (.45, 0, H - .05), (1.5, 0, H + .12)], .03, g, 6); k.box(1.4, 2.0, -.14, .14, H + .07, H + .17, g); k.lathe([(0, 0), (.16, 0), (.17, .06), (.10, .14), (0, .16)], SNOW(), 8, (1.7, 0, H + .16)); k.add([(1.45, -.10, H + .064), (1.95, -.10, H + .064), (1.95, .10, H + .064), (1.45, .10, H + .064)], [(0, 3, 2, 1)], dim(glow((1, .74, .46), 60)), flat=True); k.box(1.42, 1.98, -.12, .12, H + .02, H + .055, dim(glow((1, .74, .46), 34))); return k.mesh(f'vlamp{H}')
POSTS = []          # where lamps stand: trees keep clear of them
def lamp(col, x, y, a, z=None, e=COBRA, H=7.4):
    """Street lamp with its arm in direction a and a real light."""
    POSTS.append((x + .85 * math.cos(a), y + .85 * math.sin(a))); z = height(x, y) if z is None else z; M = Matrix.Translation((x, y, z)) @ Matrix.Rotation(a, 4, 'Z'); inst(col, shared(('vlamp', H), lambda: lampgeo(H)), M); l = light(col, M @ Vector((1.7, 0, H - .06)), e * (H / 7.4) ** 2, .2, AMB, 'SPOT'); l.data.spot_size = math.radians(148); l.data.spot_blend = .9; return l
def lamps(col):
    """terrain.py's lamp posts inside RECT, pushed clear of roofs, cars and water; more by the rodeo ground and in the car parks."""
    n = 0; a_, dv, L, ac, _, hw = deck(); T = cKDTree(np.array([c[:2] for c in carspots()])); P = [(d, s, math.atan2(ns, nd)) for s, d, ns, nd in te.lamps() if RECT[0] < d < RECT[1] and RECT[2] < s < RECT[3] and not (840 < s < 860 and d > 380) and not (950 < s < 970 and d > 320)]
    P += [(256.5, 916, PI), (255.5, 950, PI), (272, 876, PI), (296, 1024, 0), (330, 566, PI / 2 + 0), (362, 566, PI / 2), (290, 898, PI / 2), (392, 812, PI / 2), (394, 772, PI / 2), (356, 884, PI), (98, 862, 0), (97, 811, 0), (131, 856, PI), (133, 806, PI), (290, 1000, 0)]
    for x, y, a in P:
        if abs((x - a_[0]) * ac[0] + (y - a_[1]) * ac[1]) < hw + 1 and -3 < (x - a_[0]) * dv[0] + (y - a_[1]) * dv[1] < L + 3 or at('house', [x], [y])[0] < .8 or at('riv', [x], [y])[0] < 1: continue
        if T.query((x, y))[0] < 2.4: x, y = x - 2.2 * math.cos(a), y - 2.2 * math.sin(a)
        lamp(col, x, y, a); n += 1
    return n
def floodpole(col, x, y, a, H=16., lit=0):
    """Timber pole with a cross of floodlights, aimed along a."""
    def geo_(t):
        k = Mk(); w = plain((.16, .115, .08), .9); g = plain((.20, .21, .22), .5, .6); k.tube([(0, 0, -1), (0, 0, H * .5), (0, 0, H)], (.19, .16, .12), w, 10, cap=True)
        for j, z in enumerate((H - .4, H - 1.5)):
            k.box(-.05, .05, -1.7, 1.7, z, z + .12, g)
            for y_ in (-1.4, -.47, .47, 1.4): k.box(.06, .34, y_ - .24, y_ + .24, z - .42, z + .02, g); k.add([(.345, y_ - .2, z - .38), (.345, y_ + .2, z - .38), (.345, y_ + .2, z - .02), (.345, y_ - .2, z - .02)], [(0, 1, 2, 3)], dim(glow((1, .88, .70), 90)) if lit else plain((.25, .27, .30), .15, .3), flat=True); k.box(.04, .36, y_ - .25, y_ + .25, z + .024, z + .10, SNOW())
        t.objects.link(bpy.data.objects.new('floodpole', k.mesh('floodpole')))
    z = height(x, y); M = Matrix.Translation((x, y, z)) @ Matrix.Rotation(a, 4, 'Z'); [inst(col, me, M, None, sh) for me, sh in ST_bake(('floodpole', H, lit), geo_)]
    if lit: l = light(col, M @ Vector((.8, 0, H - .9)), lit, .8, (1, .86, .66), 'SPOT', rot=(Matrix.Rotation(a, 4, 'Z') @ Matrix.Rotation(-math.radians(42), 4, 'Y'))); l.data.spot_size = math.radians(118); l.data.spot_blend = 1.

# ---- fences and the rodeo ground ------------------------------------------------------------------------------------
def fence(k, pts, H=1.7, rails=(.5, .95, 1.4, 1.7), step=2.6, m=None, r=.035, board=0., post=.055, snow=True, skip=lambda x, y: False):
    """Posts and rails along pts into the mesh collector k; board: height of a solid plank wall below."""
    m = m or plain((.30, .30, .29), .6, .4); p = te.resample(pts, step)[0]; z = height(p[:, 0], p[:, 1]) - .30; sn = SNOW()
    for (a, za), (b, zb) in zip(zip(p, z), zip(p[1:], z[1:])):
        if skip(*((a + b) / 2)): continue
        k.tube([(*a, za - .5), (*a, za + .30 + H + .08)], post, m, 5, cap=True); snow and k.lathe([(post * 1.5, 0), (post * 1.2, .06), (0, .09)], sn, 6, (*a, za + .30 + H + .08)); v = np.r_[(b - a) / np.hypot(*(b - a)), 0]; n = np.array([v[1], -v[0], 0])
        for h in rails:
            A, B = np.r_[a, za + .3 + h], np.r_[b, zb + .3 + h]; k.tube([A, B], r, m, 5)
            if snow: C, D = A + UP * (r + .008), B + UP * (r + .008); k.tube([C, (C + D) / 2 + UP * .012, D], (r * .8, r * 1.25, r * .8), sn, 4)
        if board:
            for j in range(2): h0, h1 = .02 + board * j / 2, board * (j + 1) / 2; k.add([p_ + UP * h + n * .05 for p_, h in ((np.r_[a, za + .3], h0), (np.r_[b, zb + .3], h0), (np.r_[b, zb + .3], h1), (np.r_[a, za + .3], h1))] + [p_ + UP * h - n * .0 for p_, h in ((np.r_[a, za + .3], h0), (np.r_[b, zb + .3], h0), (np.r_[b, zb + .3], h1), (np.r_[a, za + .3], h1))], [(0, 1, 2, 3), (7, 6, 5, 4), (3, 2, 6, 7)], boardmat(), flat=True)
            A, B = np.r_[a, za + .3 + board], np.r_[b, zb + .3 + board]; k.tube([A + n * .025, B + n * .025], .06, sn, 5)
def boardmat(): return scanmat('weathered_plank_siding', (.42, .36, .29), keep=.4)
def frame_(q):
    """Local frame of a footprint: matrix at the middle of its smallest rectangle (x along the long side), length, width."""
    P, X, Y, w, l, A = te.rect(q); X, Y, P = (np.asarray(e, float) for e in (X, Y, P)); c = P + X * w / 2 + Y * l / 2; return c, Y, X, l, w
def grandstand(col, q, focus, roof=False, rows=None):
    """Timber and steel benches rising away from the arena, every plank under its own strip of snow."""
    c, a, b, l, w = frame_(q); n = b if np.dot(b, focus - c) > 0 else -b; n, L, D = (n, l, w); t = np.array([-n[1], n[0]])      # n: towards the arena
    if abs(np.dot(a, focus - c)) > 1.6 * abs(np.dot(b, focus - c)): n = a if np.dot(a, focus - c) > 0 else -a; L, D = w, l; t = np.array([-n[1], n[0]])
    z = min(float(te.H(p[1], p[0])) for p in q); M = Matrix(((t[0], -n[0], 0, c[0]), (t[1], -n[1], 0, c[1]), (0, 0, 1, z), (0, 0, 0, 1))); k = Build(col, 'stand'); k.M = M; st, wd = STEEL(), scanmat('dark_wooden_planks', (.30, .21, .14), keep=.4); N = rows or min(10, max(4, int(D / .82))); dp = D / N; bw = scanmat('weathered_plank_siding', (.62, .56, .47), keep=.3); R_ = random.Random(int(c[0]))
    k.box(-L / 2, L / 2, -D / 2 - .02, -D / 2 + .06, .0, .95, wd, 0); aisles = [-L / 2 + L * (i + 1) / (max(1, round(L / 9)) + 1) for i in range(max(1, round(L / 9)))]
    for i in range(N):
        y0 = -D / 2 + i * dp; h = .55 + i * .30; k.box(-L / 2, L / 2, y0, y0 + dp + .02, h - .06, h, wd, 0); segs = np.r_[-L / 2, sum(([e - .55, e + .55] for e in aisles), []), L / 2]
        for e0, e1 in segs.reshape(-1, 2): k.box(e0, e1, y0 + dp * .52, y0 + dp * .92, h + .36, h + .42, wd, 0); snow_slab(col, M @ TRS((e0 + e1) / 2, y0 + dp * .72, h + .42), e1 - e0, dp * .46, .17, .22, i + e0, .02)
        snow_slab(col, M @ TRS(0, y0 + dp * .28, h), L, dp * .5, .14 + .05 * R_.random(), .3, i, .0)
    top = .55 + N * .30; [k.box(e - .06, e + .06, y - .06, y + .06, -.8, .55 + (y + D / 2) / dp * .30 - .06, st, 0) for e in np.linspace(-L / 2 + .1, L / 2 - .1, max(3, round(L / 3))) for y in (-D / 2 + D * .33, D * .17, D / 2 - .06)]
    for h in (.45, .8, 1.12): k.box(-L / 2, L / 2, D / 2 - .03, D / 2 + .03, top + h, top + h + .05, st, 0)
    [k.box(e, e + .22, D / 2 + .03, D / 2 + .08, -.5, top + .05, bw, 0) for e in np.arange(-L / 2, L / 2 - .1, .34)]; [k.box(-L / 2, L / 2, D / 2 - .02, D / 2 + .03, h, h + .12, bw, 0) for h in (.9, top * .6, top - .2)]; snow_slab(col, M @ TRS(0, D / 2 + .02, top + 1.17), L, .12, .10, .1, 3, .01); [k.box(s * L / 2 - .04, s * L / 2 + .04, -D / 2 + D * j / N, -D / 2 + D * (j + 1) / N, .55 + j * .30 + .75, .55 + j * .30 + .80, st, 0) for s in (-1, 1) for j in range(N)]
    if roof:
        z0, z1, W = top + 3.1, top + 2.2, D / 2 + 1.; V = [(x, y, h) for x in (-L / 2 - .6, L / 2 + .6) for y, h in ((-W - .8, z0), (W, z1), (W, z1 + .2), (-W - .8, z0 + .2))]; k.mesh(V, [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], scanmat('dark_wooden_planks', (.17, .11, .07), keep=.3)); g = math.atan2(z1 - z0, 2 * W + .8); snow_slab(col, M @ TRS(0, -.4, (z0 + z1) / 2 + .2) @ Matrix.Rotation(g, 4, 'X'), L + 1.3, 2 * W + .9, .42, .3, 4, .05)
        [k.box(e - .11, e + .11, y - .11, y + .11, -.6, h, wd, 0) for e in np.linspace(-L / 2 + .2, L / 2 - .2, 5) for y, h in ((-D / 2 - .3, z0 - .1), (D / 2 - .2, z1 + .05))]; light(col, M @ Vector((0, 0, z1 - .4)), 220, .3, (1, .68, .38), 'POINT')
    k.finish()
def rodeo(col):
    """The oval behind plank walls, the pen beside it, holding pens and chutes between, the judges' box, stands."""
    k = Mk(); w = plain((.50, .49, .46), .6, .1); gate = lambda x, y: (abs(x - 353) < 4 and abs(y - 928) < 5) or (abs(x - 336) < 7 and abs(y - 904) < 4) or (abs(x - 336) < 6 and abs(y - 871) < 5); ring = lambda q: np.r_[q, q[:1]]
    fence(k, ring(MAIN), 1.9, (1.45, 1.9), 2.4, w, .04, 1.15, skip=gate); fence(k, ring(PEN), 1.7, (.45, .8, 1.15, 1.5, 1.7), 2.8, w, .035, skip=gate); st = plain((.09, .13, .10), .5, .5)
    for x in np.arange(333.5, 351, 4.2): fence(k, [(x, 874), (x - 1.2, 901.5)], 1.7, (.4, .75, 1.1, 1.45, 1.7), 2.6, st, .03)      # holding pens
    for y in np.arange(876, 902, 5.1): fence(k, [(332.4 + (901 - y) * .04, y), (346.2 + (901 - y) * .04, y)], 1.7, (.4, .75, 1.1, 1.45, 1.7), 2.4, st, .03)
    for a, b in (((352, 925), (366, 918)), ((352, 931), (366, 925)), ((366, 918), (372, 905)), ((366, 925), (377, 914)), ((377, 914), (394, 884)), ((372, 905), (380, 884))): fence(k, [a, b], 1.6, (.5, 1., 1.5), 3., plain((.20, .14, .10), .9), .04)
    b = Build(col, 'chutes'); wd = scanmat('weathered_plank_siding', (.44, .40, .34), keep=.3); red = scanmat('wood_peeling_paint_weathered', (.36, .05, .035), keep=.12)
    for i in range(7):                                       # bucking chutes along the south wall, a walkway behind them
        y = 936 + i * 2.6; x = 351.2 - (y - 936) * .148; z = height(x, y) - .2
        b.box(x - .06, x + .06, y - 1.2, y + 1.2, z + .25, z + 1.95, red if i % 2 else wd, 0); [b.box(x, x + 3.2, y + s - .05, y + s + .05, z, z + 2.0, wd, 0) for s in ((-1.3,) if i else (-1.3,))]; b.box(x + 3.2, x + 4.6, y - 1.3, y + 1.3, z + 1.15, z + 1.27, wd, 0); snow_slab(col, TRS(x + 3.9, y, z + 1.27), 1.4, 2.6, .24, .16, i, .02); b.box(x + 4.55, x + 4.62, y - 1.3, y + 1.3, z + 2.2, z + 2.28, wd, 0); snow_slab(col, TRS(x, y, z + 1.95), .16, 2.4, .12, .08, i, .02)
    z = height(351, 953); b.box(348, 351.8, 953.5, 953.6, z, z + 2, wd, 0); b.finish(); col.objects.link(bpy.data.objects.new('valley_fences', k.mesh('valley_fences')))
    for i, q, r in prints():
        if r['class'] == 'grandstand': grandstand(col, q, np.array([327., 945.]), roof=te.rect(q)[3] > 14)
    for x, y, a, lit in ((296, 921, .9, 0), (298, 978, 2.4, 9000), (358, 972, 3.9, 0), (359, 914, 5.3, 0), (318, 797, .8, 0), (372, 800, 5.2, 0), (376, 868, 4.2, 7000), (319, 864, 2.3, 0)): floodpole(col, x, y, a, 15., lit)
def fields(col):
    """Two ball diamonds asleep under the snow: wire fences, backstops, dugouts, lamp poles, a score board."""
    k = Mk(); g = plain((.26, .27, .28), .5, .6); wire = mat('chainlink', lambda N: N.out(N.n('MixShader', i0=.86, i1=principled(N, Base_Color=(.38, .40, .43, 1), Roughness=.5, Metallic=.4), i2=N.n('BsdfTransparent', Color=(1, 1, 1, 1))))); R_ = rings_()
    def net(pts, H, step=3.2):
        fence(k, pts, H, (H,), step, g, .025, post=.035); p = te.resample(pts, step)[0]; z = height(p[:, 0], p[:, 1]) - .1; k.grid(np.stack([np.c_[p, z], np.c_[p, z + H + .1]], 1), wire)
    for n, home, H in (('north', (262, 566), 2.4), ('south', (446, 612), 2.4)):
        q = R_[n]; r = np.r_[q, q[:1]] if np.hypot(*(q[0] - q[-1])) > .5 else q; r = te.resample(r, 1.)[0]; c = q.mean(0); gap = np.hypot(*(r - (c + (c - home) * .9)).T).argmin(); r = np.roll(r[:-1], -gap, 0); net(r[3:-3], H); h = np.array(home, float); v = (c - h) / np.hypot(*(c - h)); s = np.array([v[1], -v[0]]); h = h + v * 6
        if n == 'south': h = np.array([441, 616.]);
        net([h + s * 9 + v * 6, h + s * 4 - v * .5, h - s * 4 - v * .5, h - s * 9 + v * 6], 5.5, 2.5); b = Build(col, 'dug')
        for e in (-1, 1): p = h + s * e * 13 + v * 10; d = v * .9 + s * e * .42; shed(b, col, p, d / np.hypot(*d), 7.5, 2.6, 2.1, (.13, .20, .16))
        b.finish()
    for x, y, a in ((262, 600, 0), (268, 648, .9), (346, 636, 3.6), (354, 572, 3.9), (352, 606, 1.2), (352, 690, 2.0), (441, 690, 4.), (420, 604, .3)): floodpole(col, x, y, a, 17.)
    b = Build(col, 'score'); x, y = 340.5, 622.; z = height(x, y); b.M = Matrix.Translation((x, y, z)) @ Matrix.Rotation(2.4, 4, 'Z'); [b.box(e - .12, e + .12, -.1, .1, -.6, 5.2, g, 0) for e in (-2.4, 2.4)]; b.box(-3.2, 3.2, -.18, .18, 2.4, 5.2, plain((.02, .07, .045), .7), .01); b.finish(); snow_slab(col, b.M @ TRS(0, 0, 5.2), 6.4, .4, .22, .1, 1)
    for q in ([(313, 646), (337, 644), (340, 680), (317, 682)], [(298, 657), (303, 680), (293, 683), (287, 659)], [(288, 684), (277, 686), (272, 663), (283, 661)]):      # volleyball and tennis courts: posts and nets left out all winter
        p = np.array(q, float); a, c = (p[0] + p[3]) / 2, (p[1] + p[2]) / 2; m0, m1 = (p[0] + p[1]) / 2, (p[2] + p[3]) / 2; fence(k, [m0 + (m1 - m0) * .12, m0 + (m1 - m0) * .88], 2.2, (2.2, 1.4), 99, g, .015, post=.05)
    col.objects.link(bpy.data.objects.new('valley_nets', k.mesh('valley_nets')))
def shed(b, col, p, u, L, D, h, c):
    """Lean-to: open front, sloping roof with its snow. u: along the front."""
    z = height(*p) - .2; M = Matrix(((u[0], -u[1], 0, p[0]), (u[1], u[0], 0, p[1]), (0, 0, 1, z), (0, 0, 0, 1))); b.M = M; m = scanmat('wood_peeling_paint_weathered', c, keep=.12); b.box(-L / 2, L / 2, D / 2 - .1, D / 2, -.4, h, m, 0); [b.box(s * L / 2 - .05, s * L / 2 + .05, -D / 2, D / 2, -.4, h, m, 0) for s in (-1, 1)]; b.box(-L / 2 - .3, L / 2 + .3, -D / 2 - .4, D / 2 + .3, h, h + .12, m, 0); snow_slab(col, M @ TRS(0, -.05, h + .12), L + .6, D + .7, .42, .16, p[0], .05)

# ---- buildings ------------------------------------------------------------------------------------------------------
def roofmat():
    """Snow on a flat roof: soft swells and hollows round the parapet; the ribs the wind draws on open ground look like corrugated iron up here."""
    def f(N):
        g = N.n('NewGeometry').outputs['Position']; turn = N.n('Mapping', Vector=g, Rotation=(0, 0, .7), Scale=(.6, 1., 1.)).outputs[0]; swell, lump = N.noise(.32, 4, .55, turn), N.noise(1.5, 5, .6, g); near = N.step(N.n('CameraData').outputs['View Distance'], 110, 30)
        b0 = N.n('Bump', Strength=.8, Distance=1., Height=N.m('ADD', N.m('MULTIPLY', swell, .30), N.m('MULTIPLY', lump, .03))); b = N.n('Bump', Strength=N.m('MULTIPLY', near, .5), Distance=.03, Height=N.noise(9, 4, .65, g), Normal=b0.outputs[0]).outputs[0]
        base = N.mix(N.step(swell, .36, .64), (.77, .825, .925, 1), (.89, .925, .98, 1)); glow_ = N.n('VectorMath', {'operation': 'DOT_PRODUCT'}, i0=b, i1=(-.60, -.80, 0.)).outputs['Value']; rel = N.n('MapRange', i0=glow_, i1=-.32, i2=.18, i3=.62, i4=1.21).outputs[0]; base = N.mix(1., base, N.n('CombineColor', i0=rel, i1=N.m('POWER', rel, .92), i2=N.m('POWER', rel, .72)).outputs[0], 'MULTIPLY')
        N.out(te.cheap(N, te.haze(N, principled(N, Base_Color=base, Roughness=.62, Normal=b, Specular_IOR_Level=.35, Sheen_Weight=.08))))
    return te.nosample(mat('valleyroof', f))
def flatroof(col, q, z, seed=0, things=()):
    """Snow on a flat roof: a drifted sheet cut to the outline, lowest in the open, banked against the parapet, with a tail behind and a hollow before everything that stands there (x, y, half width)."""
    a, b = q.min(0), q.max(0); g = np.stack(np.meshgrid(np.arange(a[0], b[0], .45), np.arange(a[1], b[1], .45)), -1).reshape(-1, 2); rim = te.resample(np.r_[q, q[:1]], .45)[0][:-1]; T = cKDTree(rim); g = g[te.inside(q, g[:, 0], g[:, 1])]; t = np.roll(rim, -1, 0) - np.roll(rim, 1, 0); t /= np.linalg.norm(t, axis=1)[:, None]; n = np.c_[-t[:, 1], t[:, 0]]; n *= 1 if te.inside(q, *(rim + n * .1).T).mean() > .5 else -1; rows = [r_[T.query(r_)[0] > k * .93] for k in (.12, .3, .55, .9) for r_ in (rim + n * k,)]; g = g[T.query(g)[0] > 1.2]; p = np.r_[(rim, *rows, g)]      # rows along the edge, so that it does not fray
    t = Delaunay(p + np.random.default_rng(1).normal(0, 1e-4, p.shape)).simplices; m = p[t].mean(1); t = t[te.inside(q, m[:, 0], m[:, 1])]; e, near = T.query(p); w = np.array(WIND) / np.hypot(*WIND); u, v = p @ w, p @ np.array((-w[1], w[0])); out = (rim[near] - p) / np.maximum(e, .2)[:, None] @ w
    a_ = pn(u * .55, v, .11, seed); h = .12 + .30 * np.maximum(0, 1 - 2.4 * np.abs(a_)) ** 1.6 + .20 * pn(u, v * .6, .16, seed + 1) + .02 * pn(p[:, 0], p[:, 1], 1.1, seed + 2) + (.24 + .12 * np.abs(out)) * np.exp(-(e / (1.3 + .8 * np.maximum(-out, 0))) ** 1.3) * (1 + .35 * pn(p[:, 0], p[:, 1], .22, seed + 3))
    for x, y, rad in things: l, k = (p[:, 0] - x) * w[0] + (p[:, 1] - y) * w[1], (p[:, 1] - y) * w[0] - (p[:, 0] - x) * w[1]; g_ = np.exp(-(k / (rad * (.9 + .10 * np.maximum(l, 0)))) ** 2); h += .30 * g_ * np.where(l > 0, np.exp(-np.maximum(l - rad, 0) / (1.2 + 1.2 * rad)), 0) * np.clip(l / rad, 0, 1) - .09 * g_ * np.exp(-((l + rad * 1.4) / .6) ** 2)
    h = z + np.clip(h, .02, .60) * (.4 + .6 * sm(e, 0, .55)); P = np.c_[p, h]; f = np.cross(P[t[:, 1]] - P[t[:, 0]], P[t[:, 2]] - P[t[:, 0]])[:, 2] < 0; t[f] = t[f][:, ::-1]; te.mesh(col, 'flatroof', P, [t], [roofmat()], smooth=True)
def block(col, i, q, h, wall, trim, seed, shops=(), balcony=False, lights=None, on=.5, base=None):
    """A flat-roofed town building on its real outline: storeys of windows, parapet, plant and drifts on the roof. shops: sides (E, W, N, S) with glass at street level."""
    A = .5 * np.sum(q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1]); q = q if A > 0 else q[::-1]; gz = te.H(q[:, 1], q[:, 0]); z = float(np.median(gz)) + .15; R = random.Random(seed); facade.R.seed(seed); fl = max(1, round(h / 3.3)); fh = (h - .6) / fl; b = None; F_ = []
    for a, c in zip(q, np.roll(q, -1, 0)):
        L = float(np.hypot(*(c - a)))
        if L < .4: continue
        v = (c - a) / L; n = np.array([v[1], -v[0]]); o = math.atan2(n[1], n[0]); m = (a + c) / 2; f = Fr(col, Matrix.Translation((*m, z)) @ Matrix.Rotation(o - PI / 2, 4, 'Z'), L, 'vb', seed); F_.append(f); side = 'E' if n[0] > .7 else 'W' if n[0] < -.7 else 'S' if n[1] > 0 else 'N'; H_ = []; W_ = []
        for k in range(fl):
            shop = side in shops and k == 0; nw = int(L / (3.6 if shop else 3.0)); w, hh, z0 = (2.7, 2.2, .45) if shop else (1.35, 1.5, .85)
            for j in range(nw if L > 2.2 else 0):
                if not shop and R.random() < .10: continue
                u = L * (j + .5) / nw; zz = k * fh + z0; H_.append((u - w / 2, u + w / 2, zz, zz + hh)); W_.append((u, zz, w, hh, shop, k))
        f.wall(wall, 0, L, -1.2, h, H_); f.cope(trim, [(0, h), (L, h)], .10, .08, .42)
        if base: f.box(-.03, L + .03, -.02, .05, -1.2, .40, base, 0)
        for u, zz, w, hh, shop, k in W_:
            sash(f, u, zz, w, hh, trim, rec=.09, lit=-1 if R.random() > (on + .3 if shop else on) else R.choice((0, 1, 1, 3)), cols=3 if shop else 2, t=.06, blind=.3, meet=False)
            if balcony and k and side in ('E', 'S', 'N') and R.random() < .5: f.box(u - 1.5, u + 1.5, 0, 1.5, zz - .85, zz - .72, trim, 0); [f.box(u - 1.5, u + 1.5, 1.42, 1.46, zz - .72 + e, zz - .72 + e + .04, (.05, .05, .055), 0) for e in (.3, .6, .95)]; [f.box(u + e - .03, u + e + .03, 1.4, 1.48, zz - .72, zz + .27, (.05, .05, .055), 0) for e in (-1.47, 0, 1.47)]; snow_slab(col, f.T(u, .75, zz - .72), 2.9, 1.3, .2, .16, u, .02)
        if fl > 1: f.box(0, L, -.02, .06, fh - .12, fh + .06, trim, 0)
        if shops and side in shops: f.box(.2, L - .2, 0, 1.25, 2.9, 3.0, trim, 0); snow_slab(col, f.T(L / 2, .66, 3.0), L - .4, 1.3, .3, .14, L, .03); l = light(col, f.P(L / 2, 1.4, 2.7), 14 * L, L * .8, (1, .66, .36), sy=.3); l.visible_camera = False
        if lights and (side in shops or not shops): bulbs(col, [f.P(e, .1, h - .1) for e in np.arange(.2, L, .5)], lights, .04)
    [f.done() for f in F_]; r = q.mean(0) + (q - q.mean(0)) * (1 - .30 / np.maximum(np.linalg.norm(q - q.mean(0), axis=1), 1))[:, None]; things = []; b = Build(col, 'plant'); gm = plain((.30, .31, .32), .55, .4); c = q.mean(0)
    for j in range(max(3, int(abs(A) / 70))):
        p = np.array([R.uniform(*sorted((q[:, k].min(), q[:, k].max()))) for k in (0, 1)])
        if not te.inside(q, p[:1], p[1:])[0] or np.hypot(*(te.resample(np.r_[q, q[:1]], 1.)[0] - p).T).min() < 2.6: continue
        w, d, hh = R.uniform(1.2, 2.6), R.uniform(1., 1.8), R.uniform(.9, 1.5); b.M = Matrix.Translation((*p, z + h - .1)) @ Matrix.Rotation(math.atan2(*(q[1] - q[0])[::-1]), 4, 'Z'); b.box(-w / 2, w / 2, -d / 2, d / 2, -.2, hh, gm, .02); snow_slab(col, b.M @ TRS(0, 0, hh), w, d, .3, .14, j); b.box(w / 2 + .6, w / 2 + .85, -.12, .12, -.2, 1.0, gm, .01); things.append((*p, (w + d) / 4))
    b.finish(); flatroof(col, r, z + h - .22, seed, things)
def footing(col, q, z, rect=False):
    """Buildings on the river bank stand on a stone foot that follows the ground down: walls alone would hang in the air there. z: a height inside the wall."""
    if rect: P, X, Y, w, l, _ = te.rect(q); P, X, Y = (np.asarray(a, float) for a in (P, X, Y)); q = np.array([P, P + X * w, P + X * w + Y * l, P + Y * l])
    if np.sum(q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1]) < 0: q = q[::-1]
    e = te.resample(np.r_[q, q[:1]], 1.)[0]; lo = np.minimum(np.atleast_1d(height(e[:, 0], e[:, 1])), te.H(e[:, 1], e[:, 0]))
    if lo.min() > z - .1: return 0
    t = np.gradient(e, axis=0); t /= np.linalg.norm(t, axis=1)[:, None] + 1e-9; e = e - np.c_[t[:, 1], -t[:, 0]] * .04; k = Mk(); k.grid([np.c_[e, np.minimum(lo - .6, z)], np.c_[e, np.full(len(e), z + .25)]], scanmat('stone_wall', (.24, .23, .22), keep=.6)); inst(col, k.mesh('footing'), Matrix()); return float(z - lo.min())
def pitched(col, i, q, wall, trim, e, pitch, seed, doors='', lights=None, wins=1., big=None, gable=None, on=.75, roof=AS.DARK, porch=None, chimney=False):
    """Gabled building on the smallest rectangle round its outline. doors: letters of the sides with wide plank doors, in the building's own frame (N and S are the gables); porch: the side
    with the front door as a compass on the map sees it (E = +x, S = +y)."""
    P, X, Y, w, l, _ = te.rect(q); X, Y, P = (np.asarray(a, float) for a in (X, Y, P))
    if X[0] * Y[1] - X[1] * Y[0] < 0: P = P + X * w; X = -X
    M = Matrix(((X[0], Y[0], 0, P[0]), (X[1], Y[1], 0, P[1]), (0, 0, 1, 0), (0, 0, 0, 1))); g = float(np.median(te.H(q[:, 1], q[:, 0]))); porch = porch and max('EWSN', key=lambda k: float(np.dot(dict(E=X, W=-X, S=Y, N=-Y)[k], dict(E=(1, 0), W=(-1, 0), S=(0, 1), N=(0, -1))[porch]))); rr = random.Random(seed); h = AS.House(col, g + .3, M, seed, trim, roof=roof, lights=lights, lod=1, glow_=on); op = {}
    for k in 'EWSN':
        L = l if k in 'EW' else w; n = max(1, int(L / 3.4)); us = [L * (j + .5) / n for j in range(n)]; o = [('w', u, .95, rr.choice((1.1, 1.4)), 1.2, 2) for u in us if rr.random() < wins]
        if e > 4.8: o += [('w', u, 3.7, 1.2, 1.25, 2) for u in us if rr.random() < wins]
        if k in doors: o = [a for a in o if abs(a[1] - L / 2) > 2.4 or a[2] > 3]; o.append(('g', L / 2, min(3.2, L - 1.2), big or trim))
        elif porch == k: o = [a for a in o if abs(a[1] - L / 2) > 1.4 or a[2] > 3]; o.append(('d', L / 2, (.28, .04, .03)))
        if k in 'NS' and w > 6: o.append(('G', .5, 1.3, 1.0, 2))
        op[k] = o
    f = h.wing((.1, w - .1, .1, l - .1), e, 'y', pitch, wall, gable, op, corner=False, over=.55, rake=.5, snow=.46)
    if porch: L = l if porch in 'EW' else w; h.porch(f[porch], max(.2, L / 2 - 3), min(L - .2, L / 2 + 3), 2., posts=3, step=None, rail=False, e=40)
    if chimney: h.chimney(w * .3, l * .4, e + pitch * w / 2 + .8, .7, .6, 'red')
    h.done(); return M, w, l, g + .3
def pavilion(col, q, h=2.9, rise=.55, walls=None, warm=60):
    """Many-sided shelter with a tent of a roof, snow lying on it."""
    c = q.mean(0); r = float(np.linalg.norm(q - c, axis=1).mean()); n = 12 if len(q) > 9 else 8 if len(q) > 6 else 6; z = float(te.H(c[1], c[0])) + .15; a0 = math.atan2(*(q[0] - c)[::-1]); k = Mk(); A = a0 + np.arange(n) * 2 * PI / n; wd = scanmat('dark_wooden_planks', (.24, .15, .09), keep=.35); R = lambda rr, zz: np.c_[c[0] + rr * np.cos(A), c[1] + rr * np.sin(A), np.full(n, z + zz)]; [k.tube([(*p[:2], z - .6), (*p[:2], z + h)], .10, wd, 6) for p in R(r * .93, 0)]; e = r + .55; top = h + rise * e; k.grid([R(e, h - .02), R(e, h + .16)], wd, True, flat=True); k.grid([R(.05, h - .05), R(e, h - .02)], wd, True, flat=True); pf = [(e + .05, .15), (e + .10, .27), (e - .02, .42), (e - .28, .50), (e * .75, .50), (e * .5, .48), (e * .25, .46), (.35, .42), (.02, .40)]; k.grid([R(p, h + rise * (e - min(p, e)) + t) for p, t in pf], SNOW(), True)
    if walls: k.grid([R(r * .9, -.8), R(r * .9, h)], walls, True, flat=True)
    col.objects.link(bpy.data.objects.new('pavilion', k.mesh('pavilion')))
    if warm: l = light(col, Vector((*c, z + h - .4)), warm, .2, (1, .64, .34), 'POINT'); l.visible_camera = False
    if walls:
        b = Build(col, 'pavwin')
        for j in range(n): m = R(r * .9, 0)[[j, (j + 1) % n]].mean(0); o = math.atan2(m[1] - c[1], m[0] - c[0]); b.M = Matrix.Translation(m) @ Matrix.Rotation(o + PI / 2, 4, 'Z'); (b.box(-.5, .5, -.06, .04, -.1, 2.0, plain((.18, .09, .05), .6), 0) if j == 1 else [b.box(-.55, .55, -.05, .03, .95, 2.05, plain((.55, .53, .49), .6), 0), b.quad([(-.47, -.054, 1.03), (.47, -.054, 1.03), (.47, -.054, 1.97), (-.47, -.054, 1.97)], dim(glow((1, .60, .28), 1.6)) if j % 3 else plain((.02, .03, .05), .1))])
        b.finish()
BARN, SAGE, GREY, OCHRE, UMBER, DARKG = (.27, .055, .035), (.23, .27, .21), (.30, .30, .29), (.42, .28, .13), (.24, .15, .09), (.09, .13, .11); WHITE = [(1, .66, .33)]
def buildings(col, only=None):
    """Every real outline in EXCLUDE; what stands on it is guessed from size and place."""
    pl = lambda c: scanmat('weathered_plank_siding', c, keep=.33, bump=.8); V = {}; T = [(b, q.mean(0), q, r) for b, q, r in prints()]
    def pick(s, d): return min(T, key=lambda e: math.hypot(e[1][1] - s, e[1][0] - d))
    S = {}; put_ = lambda s, d, f: S.setdefault(pick(s, d)[0], f)
    # across the river: stables, rodeo office, park huts
    put_(771, 421, lambda i, q, r: pitched(col, i, q, pl(BARN), (.62, .60, .55), 3.3, .62, i, 'NS', wins=.45, big=(.55, .52, .46), on=.4, lights=WHITE)); put_(800, 420, lambda i, q, r: pitched(col, i, q, pl(UMBER), (.40, .36, .30), 3.1, .55, i, 'NW', wins=.4, big=(.30, .19, .11), on=.4)); put_(824, 417, lambda i, q, r: pitched(col, i, q, pl(OCHRE), (.24, .15, .09), 2.7, .7, i, porch='W', on=1., lights=XM, chimney=True)); put_(874, 402, lambda i, q, r: pitched(col, i, q, pl(GREY), (.36, .34, .31), 2.6, .5, i, 'W', wins=.2, on=0)); put_(984, 376, lambda i, q, r: pitched(col, i, q, pl(SAGE), (.36, .34, .31), 2.5, .5, i, 'W', wins=.2, on=0))
    put_(870, 286, lambda i, q, r: pitched(col, i, q, pl(UMBER), (.52, .48, .40), 2.8, .62, i, porch='W', on=1., lights=WHITE)); put_(908, 286, lambda i, q, r: pitched(col, i, q, clap(BARN), (.66, .64, .58), 3.0, .55, i, porch='W', on=.9, lights=GOLD, chimney=True)); put_(888, 346, lambda i, q, r: box_on_stilts(col, q)); put_(693, 346, lambda i, q, r: pitched(col, i, q, clap(DARKG), (.60, .58, .52), 2.7, .5, i, 'E', wins=.4, on=.3)); put_(487, 249, lambda i, q, r: pitched(col, i, q, pl(SAGE), (.45, .43, .38), 2.7, .5, i, 'S', wins=.4, on=.8)); put_(508, 312, lambda i, q, r: pitched(col, i, q, 'ledge', (.30, .20, .12), 2.9, .42, i, porch='W', on=.9, lights=WHITE))
    put_(732, 410, lambda i, q, r: pavilion(col, q)); put_(485, 307, lambda i, q, r: pavilion(col, q, 3.1, .5)); put_(528, 429, lambda i, q, r: pavilion(col, q, 2.6, .5, pl((.30, .20, .12)), 0))
    # Yampa Street and the lots behind Lincoln
    B = lambda wall, trim, h=None, **k: (lambda i, q, r: block(col, i, q, h or max(3.6, r['height'] or 4.5), wall, trim, i, **k)); G = lambda wall, trim, e, p, **k: (lambda i, q, r: pitched(col, i, q, wall, trim, e, p, i, **k))
    put_(899, 82, B('tan', (.14, .11, .09), 10.3, shops='E', balcony=True, lights=WHITE, on=.55, base='ledge')); put_(635, 85, B('red2', (.60, .56, .48), 10.1, balcony=True, on=.5)); put_(673, 85, B('sand', (.12, .09, .07), 13.1, shops='E', balcony=True, on=.5, base='ledge')); put_(681, 144, B(pl(UMBER), (.10, .08, .07), 8.3, shops='W', balcony=True, lights=WHITE, on=.6)); put_(799, 70, B('cream', (.22, .16, .11), 5.4, shops='E', on=.5)); put_(723, 142, B('brown', (.16, .12, .10), 5.2, shops='W', lights=XM, on=.6)); put_(516, 90, B('blond', (.25, .20, .15), 6.2, on=.45)); put_(569, 144, B(pl(OCHRE), (.13, .10, .08), 4.8, shops='W', lights=WHITE, on=.7)); put_(565, 74, B('whitebrick', (.2, .22, .24), 4.7, on=.4)); put_(963, 84, G(clap((.42, .40, .35)), (.68, .66, .60), 3.4, .38, on=.6, porch='W', lights=WHITE)); put_(985, 90, G(clap((.16, .22, .28)), (.70, .69, .65), 3.0, .55, on=.8, porch='N', lights=XM, chimney=True))
    put_(752, 140, G(clap((.40, .33, .22)), (.70, .67, .58), 3.6, .6, porch='W', on=.7, lights=WHITE)); put_(780, 139, G(clap((.33, .10, .07)), (.70, .67, .60), 3.5, .65, porch='W', on=.8, lights=GOLD)); put_(502, 148, G(pl(SAGE), (.6, .58, .5), 3.6, .5, porch='N', on=.6)); put_(622, 138, G(clap((.44, .30, .10)), (.18, .26, .24), 3.4, .55, porch='N', on=.9, lights=XM)); put_(607, 139, G(pl(UMBER), (.55, .50, .42), 5.2, .55, porch='N', on=.6, lights=WHITE)); put_(647, 143, G(clap((.12, .26, .28)), (.68, .64, .55), 4.9, .5, porch='N', on=.8, lights=XM)); put_(636, 134, G(pl(BARN), (.6, .58, .52), 2.8, .7, porch='N', on=1.)); n = 0
    for i, c, q, r in T:
        if r['class'] == 'grandstand' or (only and not (only[0] < c[0] < only[1] and only[2] < c[1] < only[3])): continue
        A = .5 * abs(np.sum(q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1])); n += 1
        gz = float(np.median(te.H(q[:, 1], q[:, 0]))); flat_ = (i in S and S[i].__code__.co_names.count('block')) or (i not in S and A > 420); d_ = 0 if A < 30 else footing(col, q, gz - (1.05 if flat_ else .6), not flat_)
        if d_: print('footing', i, c.round(), round(d_, 2))
        if i in S: S[i](i, q, r)
        elif A < 9 or r['class'] == 'roof': pavilion(col, q[:, :] if len(q) > 4 else q, 2.6, .35, warm=30 if A > 60 else 0)
        elif A > 420: B('brown', (.2, .18, .16))(i, q, r)
        else: G(clap(AS.WALLS[i % 8][0]), AS.WALLS[i % 8][1], 2.6 if A < 45 else 3.2, .6, porch=None if A < 45 else 'W', on=.6)(i, q, r)
    ST.MERGE.flush(col); return n
def box_on_stilts(col, q):
    """The announcer's box: one glazed room above the fence line, stair at the back."""
    c, a, b, l, w = frame_(q); n = b if b[1] > 0 else -b; t = np.array([-n[1], n[0]]); z = float(te.H(c[1], c[0])) + .2; M = Matrix(((t[0], -n[0], 0, c[0]), (t[1], -n[1], 0, c[1]), (0, 0, 1, z), (0, 0, 0, 1))); k = Build(col, 'booth'); k.M = M; W, D = l / 2, w / 2; m, tr = scanmat('weathered_plank_siding', (.44, .40, .33), keep=.35), Mt((.62, .60, .55)); [k.box(x - .11, x + .11, y - .11, y + .11, -.8, 2.7, m, 0) for x in (-W + .2, W - .2) for y in (-D + .2, D - .2)]; k.box(-W, W, -D, D, 2.7, 2.9, m, 0); k.box(-W, W, -D, D, 2.9, 3.75, m, 0); k.box(-W, W, -D, D, 5.0, 5.35, m, 0); g = dim(glow((1, .62, .30), .9))
    [k.box(x - .07, x + .07, y - .07, y + .07, 3.75, 5.0, tr, 0) for x in np.linspace(-W + .07, W - .07, 5) for y in (-D + .07, D - .07)]; [k.box(x - .07, x + .07, y - .07, y + .07, 3.75, 5.0, tr, 0) for y in np.linspace(-D + .07, D - .07, 4)[1:-1] for x in (-W + .07, W - .07)]; k.box(-W + .1, W - .1, -D + .1, D - .1, 3.7, 5.02, g, 0); k.box(-W - .5, W + .5, -D - .6, D + .5, 5.35, 5.5, Mt((.20, .13, .09)), 0); snow_slab(col, M @ TRS(0, -.05, 5.5), 2 * W + 1.1, 2 * D + 1.2, .42, .16, 3, .06)
    for i in range(12): k.box(W + .1, W + 1.0, D - .3 - i * .32, D - i * .32, 2.65 - i * .22, 2.72 - i * .22, m, 0)
    k.finish()

def trailergeo(t):
    b = Build(t, 'trailer'); m, d, w = plain((.44, .45, .47), .4, .5), plain((.02, .022, .026), .5), plain((.33, .06, .05), .5); b.box(-2.6, 2.4, -1.05, 1.05, .55, 2.55, m, .12); b.box(-2.61, 2.41, -1.062, 1.062, .95, 1.10, w, 0); [b.box(x, x + .7, s * 1.055 - .01, s * 1.055 + .01, 1.75, 2.15, d, 0) for x in (-1.9, -.9, .1, 1.1) for s in (-1, 1)]; [b.box(x - .33, x + .33, s * 1.12 - .12, s * 1.12 + .12, 0, .66, d, .12) for x in (-.55, .25) for s in (-1, 1)]; [b.box(-.98, .68, s * 1.12 - .14, s * 1.12 + .14, .66, .76, m, .02) for s in (-1, 1)]; b.box(2.4, 3.7, -.05, .05, .45, .55, d, 0); b.box(3.4, 3.5, -.05, .05, 0, .8, d, 0); b.finish(); snow_slab(t, TRS(-.1, 0, 2.55), 4.9, 2.0, .42, .12, 3, .02)
def balegeo():
    k = Mk(); m = mat('hay', lambda N: N.out(principled(N, Base_Color=N.mix(N.noise(14, 4, .7), (.17, .115, .05, 1), (.36, .27, .13, 1)), Roughness=.95, Normal=N.n('Bump', Strength=.6, Distance=.03, Height=N.noise(30, 3, .7)).outputs[0]))); a = np.linspace(0, 2 * PI, 22, endpoint=False); C = lambda x, r: np.c_[np.full(22, x), np.cos(a) * r, .74 + np.sin(a) * r]; k.grid([C(x, r) for x, r in ((-.6, .02), (-.6, .70), (-.56, .75), (.56, .75), (.6, .70), (.6, .02))], m, True, flip=True); t = np.linspace(.42, PI - .42, 11); k.grid([np.c_[np.full(11, x), np.cos(t) * (.755 + h * np.sin(t) ** .6), .74 + np.sin(t) * (.755 + h * np.sin(t) ** .6)] for x, h in ((-.62, .0), (-.6, .12), (-.4, .22), (0, .25), (.4, .21), (.6, .12), (.62, 0))], SNOW()); return k.mesh('bale')
def tablegeo(t):
    b = Build(t, 'picnic'); w = scanmat('weathered_plank_siding', (.33, .27, .20), keep=.4); b.box(-.9, .9, -.38, .38, .70, .75, w, 0); [b.box(-.9, .9, s * .72 - .13, s * .72 + .13, .42, .46, w, 0) for s in (-1, 1)]; [b.box(x - .04, x + .04, -.75, .75, .36, .42, w, 0) or b.box(x - .04, x + .04, -.3, .3, -.2, .7, w, 0) for x in (-.65, .65)]; b.finish(); snow_slab(t, TRS(0, 0, .75), 1.8, .78, .40, .1, 2, .03); [snow_slab(t, TRS(0, s * .72, .46), 1.8, .26, .26, .08, s, .02) for s in (-1, 1)]
def binsgeo(t):
    b = Build(t, 'skip'); m = plain((.035, .10, .075), .6, .2); b.box(-.95, .95, -.7, .7, .12, 1.25, m, .02); b.box(-1.0, 1.0, -.74, .74, 1.25, 1.33, plain((.02, .02, .022), .6), .02); [b.box(x - .03, x + .03, -.74, -.7, .2, 1.2, m, 0) for x in (-.6, -.2, .2, .6)]; b.finish(); snow_slab(t, TRS(0, 0, 1.33), 1.95, 1.45, .36, .1, 5, .03)
def props(col):
    """Horse trailers and hay by the stables, picnic tables in the parks, rubbish skips behind the shops."""
    g = np.random.default_rng(3); put_ = lambda key, geo_, x, y, a: [inst(col, me, Matrix.Translation((x, y, height(x, y) - (.18 if key != 'vtable' else .25))) @ Matrix.Rotation(a, 4, 'Z'), None, sh) for me, sh in ST_bake(key, geo_)]
    for x, y, a in ((381.5, 812, .1), (381, 816.5, .02), (380.8, 821.4, -.06), (380.2, 830.5, .05), (257.5, 838, 1.5), (404.5, 747, 1.0), (262.5, 862, .02)): put_('vtrailer', trailergeo, x, y, a)
    for i in range(26):                                      # two rows of round bales, some on top
        q = i % 9; row = i // 9; x, y = 408.5 + (row % 2) * 1.62 + (row > 1) * .8, 783.0 + q * 1.24; inst(col, shared('vbale', balegeo), Matrix.Translation((x + g.normal(0, .06), y, height(409, 787) - .35 + (row > 1) * 1.38)) @ Matrix.Rotation(PI / 2 + g.normal(0, .06), 4, 'Z'))
    for x, y in ((131, 803), (135, 811), (128.6, 822), (138, 836), (131, 845), (134, 868), (129, 884), (136, 893), (397, 727), (400, 737), (84, 738), (82, 755), (306, 478), (312, 480)): put_('vtable', tablegeo, x, y, g.uniform(0, 3))
    for x, y, a in ((80, 640, 0), (80.5, 643, .1), (80, 777, 0), (92, 843, 1.5), (97.5, 583, 0), (80, 530, 0), (142, 733, 0), (92, 992, .4)): put_('vskip', binsgeo, x, y, a + PI / 2)

def alley(col):
    """The service lane behind Lincoln's last block (x 54 to 77, on streetscape.py's sheet), which the camera looks down into right after the lift-off: cars against the wall, skips, a lamp, ploughed-up snow."""
    R = random.Random(21); z = lambda x, y: float(te.H(y, x)); k = Mk()
    for j, y in enumerate((888.6, 891.7, 894.6, 900.9, 904., 907., 919.8, 922.8)):
        kd = KIND[(j * 3) % 7]; x = 59.6 + R.uniform(-.3, .3) if j > 2 else 60.4; inst(col, shared(('car', kd, 1), lambda: carmesh(kd, 1)), Matrix.Translation((x, y, z(x, y) + .03)) @ Matrix.Rotation((PI if R.random() < .7 else 0) + R.gauss(0, .04), 4, 'Z'), COLORS[R.randrange(len(COLORS))])
    for x, y, a in ((55.6, 897.6, .05), (74.6, 883.2, PI / 2 + .1)): [inst(col, me, Matrix.Translation((x, y, z(x, y) - .1)) @ Matrix.Rotation(a, 4, 'Z'), None, sh) for me, sh in ST_bake('vskip', binsgeo)]
    g = np.linspace(-1, 1, 25); U, V_ = np.meshgrid(g, g)
    for x, y, a, b, h in ((73.6, 888.5, 2.6, 4.2, 1.25), (74.3, 909., 2.1, 5., .9), (74.4, 925., 2., 5., 1.0), (55.8, 907.2, 1.7, 2.2, .9), (74.2, 874.6, 2.2, 3.6, 1.1)):
        r = np.hypot(U, V_); X, Y = x + U * a, y + V_ * b; f = np.clip(1 - r * r * (1 + .5 * pn(X, Y, .45, 14)), 0, 1) ** .7; k.grid(np.stack([X, Y, z(x, y) - .08 + h * f * (.8 + .5 * np.abs(pn(X, Y, .9, 15)) + .35 * np.abs(pn(X, Y, 2.6, 16)))], -1), SNOW())
    col.objects.link(bpy.data.objects.new('alleysnow', k.mesh('alleysnow'))); [lamp(col, 67.6, y, PI, z(67.6, y), COBRA * 2.6) for y in (904.2, 928.)]; return 8

# ---- cars, trees, brush ---------------------------------------------------------------------------------------------
KIND = ('suv', 'pickup', 'wagon', 'sedan', 'suv', 'pickup', 'wagon')
def cars(col, only=None):
    R = random.Random(8); n = 0
    for x, y, h, lot in carspots():
        kd, c, sc = R.choice(KIND), R.randrange(len(COLORS)), R.uniform(.97, 1.03)
        if only and not (only[0] < x < only[1] and only[2] < y < only[3]): continue
        if at('house', [x], [y])[0] < 1.6: continue
        d = np.array([math.cos(h), math.sin(h)]) * 1.4; za, zb = height(x + d[0], y + d[1]), height(x - d[0], y - d[1]); z = (za + zb) / 2; inst(col, shared(('car', kd, 1), lambda: carmesh(kd, 1)), Matrix.Translation((x, y, min(z, float(te.H(y, x)) + .12))) @ Matrix.Rotation(h, 4, 'Z') @ Matrix.Rotation(-math.atan2(za - zb, 2.8) * .8, 4, 'Y') @ Matrix.Scale(sc, 4), COLORS[c]); n += 1
    return n
def reedgeo(v):
    """A tuft of dead grass and dock stalks standing out of the snow."""
    g = np.random.default_rng(70 + v); k = Mk(); m = mat('reed', lambda N: N.out(principled(N, Base_Color=N.mix(N.n('ObjectInfo').outputs['Random'], (.17, .105, .05, 1), (.40, .28, .14, 1)), Roughness=.85)))
    for _ in range(46): a, L, b = g.uniform(0, 6.3), g.uniform(.35, .95), g.uniform(.05, .45); o = g.normal(0, .16, 2); T = np.linspace(0, 1, 4); k.tube(np.stack([o[0] + math.cos(a) * L * b * T ** 1.8, o[1] + math.sin(a) * L * b * T ** 1.8, L * T - .15], 1), .006 * (1 - .7 * T), m, 3)
    return k.mesh('reed')
def willowgeo(v):
    """Red-stemmed willow and dogwood along the bank: a fan of thin rods, snow caught in the middle."""
    g = np.random.default_rng(40 + v); k = Mk(); m = mat('willowrod', lambda N: N.out(principled(N, Base_Color=N.mix(N.n('ObjectInfo').outputs['Random'], (.20, .055, .025, 1), (.26, .16, .05, 1)), Roughness=.6))); UPv = UP
    for j in range(64):
        a, th, L = g.uniform(0, 6.3), abs(g.normal(0, .38)), g.uniform(1.6, 3.4); o = g.normal(0, .30, 2); T = np.linspace(0, 1, 5); p = np.stack([o[0] + math.cos(a) * L * np.sin(th) * T ** 1.3, o[1] + math.sin(a) * L * np.sin(th) * T ** 1.3, L * math.cos(th) * T - .2], 1); k.tube(p, .014 * (1 - .75 * T), m, 3)
        for _ in range(4): t = g.uniform(.3, .85); i = int(t * 4); q = p[i] + (p[i + 1] - p[i]) * (t * 4 - i); e = q + (p[-1] - p[0]) / L * g.uniform(.4, .8) + g.normal(0, .16, 3); k.tube([q, e], (.006, .002), m, 3)
    p, f = ico(2); p = p * (.62, .62, .26) * (1 + .5 * pn(p[:, 0] * 2, p[:, 1] * 2 + p[:, 2], 1., v)[:, None]) + (0, 0, .12); k.add(p, f, SNOW()); return k.mesh('willow')
def frosted(v):
    """The avenue's cottonwood with rime on its outer twigs: the open river smokes in the cold and freezes to the trees beside it."""
    def f(N):
        g = N.n('TexCoord').outputs['Object']; p = N.n('SeparateXYZ', Vector=g).outputs; r = N.m('POWER', N.m('ADD', N.m('MULTIPLY', p[0], p[0]), N.m('MULTIPLY', p[1], p[1])), .5); out_ = N.m('MAXIMUM', N.step(r, .7, 3.6), N.step(p[2], 6., 12.)); k = N.m('MULTIPLY', out_, N.step(N.noise(1.3, 3, .6, g), .28, .62)); N.out(principled(N, Base_Color=N.mix(N.m('MULTIPLY', k, .72), N.mix(N.noise(4, 4, .6, g), (.050, .038, .030, 1), (.13, .105, .085, 1)), (.72, .78, .88, 1)), Roughness=.85))
    me = AS.treemesh('cotton', v); me.materials[0] = mat('rimebark', f); return me
def trees(col, only=None):
    """Cottonwoods, willows and spruces along the river, shade trees in the parks, brush at the foot of the hill; never in the camera's way."""
    g = np.random.default_rng(44); C = cams(); got = []; n = 0; a_, dv, L, ac, _, hw = deck(); near_ = []; far_ = dict(cotton=[], spruce=[], aspen=[])
    def ok(x, y, rad, top, gap):
        if not (RECT[0] + 1 < x < RECT[1] - 1 and RECT[2] + 1 < y < RECT[3] - 1) or at('road', [x], [y])[0] < .9 or at('house', [x], [y])[0] < rad * .55 + .8 or at('path', [x], [y])[0] < .8 or at('nord', [x], [y])[0] < .8 or at('cat', [x], [y])[0] < .8 or at('riv', [x], [y])[0] < .7 or at('arena', [x], [y])[0] < 1.5: return False
        if _rt().query((x, y))[0] < 3.4 or (abs((x - a_[0]) * ac[0] + (y - a_[1]) * ac[1]) < hw + rad * .6 + 1 and -14 < (x - a_[0]) * dv[0] + (y - a_[1]) * dv[1] < L + 14): return False
        if any(math.hypot(x - p[0], y - p[1]) < gap + p[2] * .5 for p in got) or any(math.hypot(x - p[0], y - p[1]) < rad + 1 for p in POSTS): return False
        z = float(te.H(y, x)); d = np.hypot(C[:, 0] - x, C[:, 1] - y); return not ((d < rad + 5) & (C[:, 2] < z + top + 5)).any()
    p, w, z = te.yampa(); m = (p[:, 0] > RECT[2]) & (p[:, 0] < RECT[3]); p, w = p[m], w[m]; v = np.gradient(p, axis=0); v /= np.hypot(*v.T)[:, None]; W_ = []
    for _ in range(1500): i = g.integers(0, len(p)); o = w[i] + 1.5 + 15 * g.random() ** 1.5; q = p[i] + np.array([-v[i, 1], v[i, 0]]) * o * g.choice((-1, 1)); W_.append((q[1], q[0], g.choice(('cotton', 'spruce', 'aspen', 'willow'), p=(.42, .13, .08, .37)), pn(q[0], q[1] * .5, .03, 3) + .22))
    def region(n, x0, x1, y0, y1, pr): W_.extend((g.uniform(x0, x1), g.uniform(y0, y1), g.choice(('cotton', 'spruce', 'aspen', 'willow'), p=pr), 1.) for _ in range(n))
    region(60, 124, 144, 790, 918, (.6, .3, .1, 0)); region(26, 80, 90, 727, 768, (.4, .4, .2, 0)); region(150, 78, 142, 410, 1056, (.45, .3, .2, .05)); region(70, 203, 246, 420, 1050, (.5, .3, .15, .05)); region(26, 272, 300, 545, 1050, (.3, .5, .2, 0)); region(60, 392, 442, 700, 1050, (.2, .6, .2, 0)); region(44, 330, 440, 985, 1055, (.3, .4, .3, 0)); region(30, 396, 442, 440, 545, (.2, .6, .2, 0)); region(18, 380, 402, 745, 850, (.5, .3, .2, 0)); region(24, 286, 440, 402, 480, (.4, .4, .2, 0))
    H_ = dict(cotton=14, spruce=14, aspen=10.5, willow=3); R_ = dict(cotton=5., spruce=2.4, aspen=1.8, willow=1.); k = 0
    for x, y, kd, pr in W_:
        s = g.uniform(.6, 1.05) if kd == 'cotton' else g.uniform(.45, 1.) if kd == 'spruce' else g.uniform(.6, 1.) if kd == 'aspen' else g.uniform(.6, 1.15); r = R_[kd] * s
        if g.random() > pr or not ok(x, y, r, H_[kd] * s, r * (.55 if kd != 'willow' else .4) + .4): continue
        got.append((x, y, r)); k += 1
        if only and not (only[0] < x < only[1] and only[2] < y < only[3]): continue
        z = height(x, y); D = float(neardist(x, y, z + 5))
        if kd == 'willow': [inst(col, shared(('willow', (k + j) % 4), lambda v_=(k + j) % 4: willowgeo(v_)), Matrix.Translation((x + a, y + b, height(x + a, y + b) - .1)) @ Matrix.Rotation(k + j, 4, 'Z') @ Matrix.Scale(s * c, 4)) for j, (a, b, c) in enumerate(((0, 0, 1), (.9, 1.3, .8), (-.7, 1.8, .7))[:1 + k % 3])]
        elif kd == 'spruce' or D > 210: far_[kd].append((x, y, z - .1, H_[kd] * s))
        elif kd == 'aspen': [inst(col, shared(('aspen', (k + j) % 4), lambda v_=(k + j) % 4: AS.treemesh('aspen', v_)), Matrix.Translation((x + a, y + b, z - .1)) @ Matrix.Rotation(k + j, 4, 'Z') @ Matrix.Scale(s * c, 4)) for j, (a, b, c) in enumerate(((0, 0, 1), (1.5, .8, .85), (-.6, 1.7, .9)))]
        else: inst(col, shared(('rime', k % 3), lambda v_=k % 3: frosted(v_)), Matrix.Translation((x, y, z - .12)) @ Matrix.Rotation(k * 1.7, 4, 'Z') @ Matrix.Diagonal((s, s * (1 if k % 2 else -1), s, 1)))
    for kd, P in far_.items():
        if P: P = np.array(P); te.scatter(col, 'valley_' + kd, kd, P[:, :3], P[:, 3], dict(cotton=13., aspen=12., spruce=14.)[kd], 9)
    i = g.integers(0, len(p), 900); o = w[i] + .8 + 5 * g.random(900) ** 1.6; q = p[i] + np.c_[-v[i, 1], v[i, 0]] * (o * g.choice((-1, 1), 900))[:, None]; X, Y = q[:, 1], q[:, 0]; e = np.concatenate([te.resample(np.r_[a, a[:1]], 1.)[0] for a in (MAIN, PEN, rings_()['north'], rings_()['south'])]); e = e[g.integers(0, len(e), 420)] + g.normal(0, .5, (420, 2)); rr = rail()[0]; f = rr[g.integers(0, len(rr), 420)] + np.c_[g.choice((-1, 1), 420) * g.uniform(3.6, 8, 420), np.zeros(420)]; X, Y = np.r_[X, e[:, 0], f[:, 0]], np.r_[Y, e[:, 1], f[:, 1]]; m = (X > RECT[0]) & (X < RECT[1]) & (Y > RECT[2]) & (Y < RECT[3]); X, Y = X[m], Y[m]; m = (at('road', X, Y) > .6) & (at('house', X, Y) > .4) & (at('riv', X, Y) > .4) & (neardist(X, Y, 0.) < 170); X, Y = X[m], Y[m]
    if only: m = (X > only[0]) & (X < only[1]) & (Y > only[2]) & (Y < only[3]); X, Y = X[m], Y[m]
    if len(X) > 1: Z = height(X, Y); [inst(col, shared(('reed', j % 4), lambda v_=j % 4: reedgeo(v_)), Matrix.Translation((x, y, z)) @ Matrix.Rotation(j, 4, 'Z') @ Matrix.Scale(.8 + .5 * ((j * 37) % 10) / 10, 4)) for j, (x, y, z) in enumerate(zip(X, Y, Z))]
    return k
def plainer(col, near=26.):
    """Rounded edges nobody can see from the air cost memory: takes them off everything farther than near metres."""
    n = 0
    for o in col.all_objects:
        for m in list(o.modifiers):
            if m.type == 'BEVEL':
                v = np.empty(len(o.data.vertices) * 3, 'f'); o.data.vertices.foreach_get('co', v)
                if neardist(*(np.array(o.matrix_world @ Vector(v.reshape(-1, 3).mean(0))))) > near: o.modifiers.remove(m); n += 1
    return n
PARTS = 'ground river bridge footbridge railway lamps rodeo fields buildings props alley cars trees'
def build(col, parts=PARTS, only=None, fine=1.3):
    """only: (x0, x1, y0, y1), builds ground, houses, cars and trees of that part alone."""
    import time; T = time.time(); f = dict(ground=lambda: ground(col, fine, only), buildings=lambda: buildings(col, only), cars=lambda: cars(col, only), trees=lambda: trees(col, only))
    for p in parts.split(): r = f.get(p, lambda: globals()[p](col))(); print('valley', p, r if isinstance(r, int) else '', round(time.time() - T), 's', flush=True)
    plainer(col)
