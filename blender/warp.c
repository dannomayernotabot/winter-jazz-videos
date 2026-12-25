// Re-uses rendered images of a static scene for cameras in between. See warp.py for the wrapper and the meaning of the arrays.
// All depths are inverse view depths (1/m, 0 = sky at infinity): planes are linear in them and infinity needs no special case.
#include <math.h>
#include <stdlib.h>
#include <string.h>
#include <omp.h>
#define MIN(a, b) ((a) < (b) ? (a) : (b))
#define MAX(a, b) ((a) > (b) ? (a) : (b))
static inline float soft(float x) { x = x < 0 ? 0 : x > 1 ? 1 : x; return x * x * (3 - 2 * x); }
static inline float clampf(float x, float a, float b) { return x < a ? a : x > b ? b : x; }

#define I(x, y) inv[(size_t)(y) * w + (x)]
#define JOIN(a0, a, b, b1) ({ float d = (b) - (a), s0 = (a) - (a0), s1 = (b1) - (b), e0 = fabsf(d - s0), e1 = fabsf(d - s1), ad = fabsf(d); ad < tol || e0 < tol + .5f * MIN(fabsf(s0), ad) || e1 < tol + .5f * MIN(fabsf(s1), ad); })
#define L(x, y, b) ((x) >= 0 && (y) >= 0 && (x) < w && (y) < h && (lk[(size_t)(y) * w + (x)] & (b)))
// which neighbours lie on the same surface (bit 1: right, bit 2: below), and the slope of that surface per pixel
static void surfaces(int w, int h, const float *inv, float tol, unsigned char *lk, float *g) {
    #pragma omp parallel for schedule(static)
    for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) {
        int b = 0; if (x + 1 < w && JOIN(I(MAX(x - 1, 0), y), I(x, y), I(x + 1, y), I(MIN(x + 2, w - 1), y))) b |= 1;
        if (y + 1 < h && JOIN(I(x, MAX(y - 1, 0)), I(x, y), I(x, y + 1), I(x, MIN(y + 2, h - 1)))) b |= 2; lk[(size_t)y * w + x] = b;
    }
    #pragma omp parallel for schedule(static)
    for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) {
        size_t i = (size_t)y * w + x; float c = inv[i], gx = 0, gy = 0; int a = L(x - 1, y, 1), b = L(x, y, 1), u = L(x, y - 1, 2), d = L(x, y, 2);
        if (a) gx += c - inv[i - 1]; if (b) gx += inv[i + 1] - c; if (a && b) gx *= .5f; if (u) gy += c - inv[i - w]; if (d) gy += inv[i + w] - c; if (u && d) gy *= .5f; g[2 * i] = gx; g[2 * i + 1] = gy;
    }
}
// is (X, Y) a separate surface in front of the one at pixel i?
static inline int front(int w, const float *inv, const float *g, float tol, size_t i, int p, int q, float o) {
    float c = inv[i], pl = p * g[2 * i] + q * g[2 * i + 1]; return o - c > 3 * tol && o > c * 1.04f && fabsf(o - c - pl) >= 3 * tol + .5f * fabsf(pl);
}
// Whose lights are these? Around pixel (x, y), where a nearer surface (twigs, posts) stands before a farther one: how much of the brightness peaks belongs to the near surface (a tree with bulbs on it),
// how much to the far one (a string of lights, a lamp, a lit window seen through bare twigs). *fv: inverse depth of the strongest far peak close by.
#define BR(i) MAX(MAX(im[4 * (i)], im[4 * (i) + 1]), im[4 * (i) + 2])
static inline void lights(int w, int h, const float *im, const float *inv, const unsigned char *pk, int x, int y, float mid, float *sn, float *sf, float *fv) {
    float best = 0; *sn = *sf = 0; *fv = -1; for (int Y = MAX(y - 6, 0); Y <= MIN(y + 6, h - 1); Y++) for (int X = MAX(x - 6, 0); X <= MIN(x + 6, w - 1); X++) { size_t j = (size_t)Y * w + X; if (!pk[j]) continue; float q = MIN(BR(j), 3) / (4 + (X - x) * (X - x) + (Y - y) * (Y - y)); if (inv[j] > mid) *sn += q; else { *sf += q; if (q > best) best = q, *fv = inv[j]; } }
}
// z: view depth rendered at sub x the colour resolution, exact pixel centres. im: colour (rgba). base: metres between keys, sets what counts as a depth step.
// inv[h*w], corner[h*w*4] (tl tr bl br), conf[h*w]. im[.. 3] = 2 marks light from behind that is seen between or on twigs: blend() believes it only if another key sees it too
void prep(int w, int h, int sub, const float *z, float *im, float F, float base, float *inv, float *corner, float *conf) {
    float tol = .35f / (F * base); int n = sub * sub; size_t N = (size_t)w * h;
    unsigned char *part = calloc(N, 1), *lk = calloc(N, 1), *ring = calloc(N, 1); float *g = calloc(N * 2, 4), *mv = malloc(N * 4), *nc = malloc(N * 12); unsigned char *pk = calloc(N, 1), *mark = calloc(N, 1);
    #pragma omp parallel for schedule(static)
    for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) {  // the nearest surface inside the pixel owns the pixel, so wires and twigs keep their colour
        float v[16], mx = 0, mn = 1e9f; int k = 0;
        for (int j = 0; j < sub; j++) for (int i = 0; i < sub; i++) { float q = z[(size_t)(y * sub + j) * w * sub + x * sub + i]; q = q > 1e8f || q <= 0 ? 0 : 1 / q; v[k++] = q; mx = MAX(mx, q); mn = MIN(mn, q); }
        float cut = mx - mn > tol ? .5f * (mx + mn) : -1, s = 0; int c = 0; for (k = 0; k < n; k++) if (v[k] >= cut) s += v[k], c++;
        inv[(size_t)y * w + x] = s / c; part[(size_t)y * w + x] = c < n && mx - mn > 3 * tol;
    }
    // The pixel filter and glow of small lamps reach past their outline. Pixels just outside a nearer thing that look more like it than like
    // their own surface are handed to it; the others next to it get the clean colour of their own surface, so that no outline stays behind when the nearer thing moves off.
    #pragma omp parallel for schedule(static)
    for (int y = 1; y < h - 1; y++) for (int x = 1; x < w - 1; x++) { size_t i = (size_t)y * w + x; float l = BR(i), lo = l; if (l < .15f) continue; int top = 1; for (int q = -1; q <= 1 && top; q++) for (int p = -1; p <= 1; p++) if (BR(i + q * w + p) > l) { top = 0; break; } if (!top) continue; for (int q = -3; q <= 3; q++) for (int p = -3; p <= 3; p++) { int X = x + p, Y = y + q; if (X >= 0 && Y >= 0 && X < w && Y < h) { float b = BR((size_t)Y * w + X); lo = MIN(lo, b); } } pk[i] = l > 2 * lo; }
    for (int pass = 0; pass < 2; pass++) {
        surfaces(w, h, inv, tol, lk, g);
        #pragma omp parallel for schedule(static)
        for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) { size_t i = (size_t)y * w + x; int r = 0; for (int q = -2; q <= 2; q++) for (int p = -2; p <= 2; p++) { int X = x + p, Y = y + q; if (X < 0 || Y < 0 || X >= w || Y >= h || !(p | q)) continue; if (front(w, inv, g, tol, i, p, q, I(X, Y))) { int d = MAX(abs(p), abs(q)); r = r ? MIN(r, d) : d; } } ring[i] = r; }
        if (pass) break;
        #pragma omp parallel for schedule(static)
        for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) {
            size_t i = (size_t)y * w + x; mv[i] = -1; int hit = 0, md = 99; float ne = 0;
            for (int k = 0; k < 9 && hit + 9 - k > 7; k++) if (k != 4) for (int r = 1, p = k % 3 - 1, q = k / 3 - 1; r <= 6; r++) { int X = x + p * r, Y = y + q * r; if (X < 0 || Y < 0 || X >= w || Y >= h) break; float o = I(X, Y); if (front(w, inv, g, tol, i, p * r, q * r, o)) { hit++; if (r < md) md = r, ne = o; break; } }
            int lit = 1; float mn = inv[i], mx = inv[i]; for (int q = -3; q <= 3; q++) for (int p = -3; p <= 3; p++) { int X = x + p, Y = y + q; if (X < 0 || Y < 0 || X >= w || Y >= h) continue; float o = I(X, Y); mn = MIN(mn, o); mx = MAX(mx, o); }
            if (mx - mn > 3 * tol && mx > mn * 1.04f) {
                float sn, sf, fv, l = BR(i); lights(w, h, im, inv, pk, x, y, .5f * (mn + mx), &sn, &sf, &fv); lit = sn >= sf && sn > 0;
                if (!lit && sf > 0 && l > .12f) { float lo = l, top = l; for (int q = -3; q <= 3; q++) for (int p = -3; p <= 3; p++) { int X = x + p, Y = y + q; if (X < 0 || Y < 0 || X >= w || Y >= h) continue; float b = BR((size_t)Y * w + X); lo = MIN(lo, b); top = MAX(top, b); } if (l > 3 * lo && l > .25f * top) { mark[i] = 1; if (inv[i] > .5f * (mn + mx)) mv[i] = fv; continue; } }      // light from behind stays where it is, also where it spreads over a twig
            }
            if (hit >= 7 && lit) { mv[i] = ne; continue; }  // a small gap, closed in on all sides (between twigs, bulbs of a tree): it travels with what surrounds it
            if (!ring[i]) continue; float f[3] = {0}, b[3] = {0}, sf = 0, sb = 0, best = 1e9f, bi = 0;
            for (int q = -4; q <= 4; q++) for (int p = -4; p <= 4; p++) {
                int X = x + p, Y = y + q; if (X < 0 || Y < 0 || X >= w || Y >= h || !(p | q)) continue; size_t j = (size_t)Y * w + X; float d2 = p * p + q * q, k = 1 / (d2 * d2);
                if (d2 <= 8 && front(w, inv, g, tol, i, p, q, inv[j])) { for (int c = 0; c < 3; c++) f[c] += k * im[4 * j + c]; sf += k; if (d2 < best) best = d2, bi = inv[j]; }
                else if (!ring[j] && fabsf(inv[j] - inv[i] - p * g[2 * i] - q * g[2 * i + 1]) < 6 * tol + .03f * inv[i]) { for (int c = 0; c < 3; c++) b[c] += k * im[4 * j + c]; sb += k; }
            }
            if (sf <= 0) continue; if (sb <= 0) { if (lit) mv[i] = bi; continue; }  // a gap too small to show its own clean colour travels with what surrounds it
            float u = 0, v = 0; for (int c = 0; c < 3; c++) { float B = logf(1 + 6 * b[c] / sb), A = logf(1 + 6 * f[c] / sf) - B, C = logf(1 + 6 * im[4 * i + c]) - B; u += A * C; v += A * A; }
            if (v < .004f) continue; u /= v; if (u > .5f) mv[i] = bi; else { u = clampf(4 * u, 0, 1); mv[i] = -2; for (int c = 0; c < 3; c++) nc[3 * i + c] = im[4 * i + c] + u * (b[c] / sb - im[4 * i + c]); }
        }
        for (size_t i = 0; i < N; i++) if (mv[i] >= 0) inv[i] = mv[i], part[i] = 1; else if (mv[i] == -2) memcpy(im + 4 * i, nc + 3 * i, 12);
    }
    for (size_t i = 0; i < N; i++) if (mark[i]) im[4 * i + 3] = 2;
    #pragma omp parallel for schedule(static)
    for (size_t i = 0; i < N; i++) conf[i] = ring[i] == 1 ? .02f : ring[i] == 2 ? .06f : part[i] ? .4f : 1;  // colour next to a nearer, separate surface is mixed with it: trust the other key more
    #pragma omp parallel for schedule(static)
    for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) { int e = 0; for (int q = -2; q <= 2 && !e; q++) for (int p = -2; p <= 2; p++) { int X = x + p, Y = y + q; if (X < 0 || Y < 0 || X >= w || Y >= h) continue; if (ring[(size_t)Y * w + X] || part[(size_t)Y * w + X]) { e = 1; break; } } if (e) conf[(size_t)y * w + x] *= -1; }  // negative: an edge is near, look colours up with care
    #pragma omp parallel for schedule(static)
    for (int y = 0; y <= h; y++) for (int x = 0; x <= w; x++) {  // one shared corner: pixels that belong together agree on its depth, the others keep their own
        int X[4] = {x - 1, x, x - 1, x}, Y[4] = {y - 1, y - 1, y, y}, id[4] = {0, 1, 2, 3}; float e[4]; int in[4];
        for (int k = 0; k < 4; k++) { in[k] = X[k] >= 0 && Y[k] >= 0 && X[k] < w && Y[k] < h; if (in[k]) { size_t i = (size_t)Y[k] * w + X[k]; e[k] = inv[i] + ((k & 1) ? -.5f : .5f) * g[2 * i] + ((k & 2) ? -.5f : .5f) * g[2 * i + 1]; } }
        #define U(a, b) { int s = id[a], t = id[b]; for (int k = 0; k < 4; k++) if (id[k] == t) id[k] = s; }
        if (L(x - 1, y - 1, 1) && in[1]) U(0, 1) if (L(x - 1, y, 1) && in[3]) U(2, 3) if (L(x - 1, y - 1, 2) && in[2]) U(0, 2) if (L(x, y - 1, 2) && in[3]) U(1, 3)
        for (int k = 0; k < 4; k++) if (in[k]) { float s = 0; int c = 0; for (int q = 0; q < 4; q++) if (in[q] && id[q] == id[k]) s += e[q], c++; corner[((size_t)Y[k] * w + X[k]) * 4 + 3 - k] = MAX(0, s / c); }
    }
    free(part); free(lk); free(g); free(ring); free(mv); free(nc); free(pk); free(mark);
}

// Draws one key into the target view. cam_k / cam_t: F, cx, cy; M (3x3) and t take key camera space to target camera space (x right, y up, looking down -z).
// out[H*W*4]: inverse depth (-1 = nothing), key x, key y, target pixels per key pixel along the longest side
#define CH 32
void raster(int w, int h, const float *corner, const float *K, const float *M, const float *t, int W, int H, const float *T, float *out) {
    int nc = (w + CH - 1) / CH; float *lim = malloc((size_t)h * nc * 2 * 4); float iF = 1 / K[0];
    #define ROW(y, x0, n) float X[4][CH], Y[4][CH], D[4][CH], N = 1e9f, Q = -1e9f; for (int k = 0; k < 4; k++) { float v = -((y) + (k >> 1) - K[2]) * iF; const float *cp = corner + ((size_t)(y) * w + (x0)) * 4 + k; \
        for (int i = 0; i < n; i++) { float u = ((x0) + i + (k & 1) - K[1]) * iF, d = cp[4 * i]; float a = M[0] * u + M[1] * v - M[2] + t[0] * d, b = M[3] * u + M[4] * v - M[5] + t[1] * d, c = -(M[6] * u + M[7] * v - M[8] + t[2] * d); \
            float r = c > .02f ? 1 / c : 0; X[k][i] = T[1] + T[0] * a * r; Y[k][i] = T[2] - T[0] * b * r; D[k][i] = r > 0 ? d * r : -9; } }
    #pragma omp parallel for schedule(static)
    for (int y = 0; y < h; y++) for (int c = 0; c < nc; c++) { int n = MIN(CH, w - c * CH); ROW(y, c * CH, n) for (int k = 0; k < 4; k++) for (int i = 0; i < n; i++) { float q = D[k][i] < -1 ? 0 : Y[k][i]; N = MIN(N, q); Q = MAX(Q, q); if (D[k][i] < -1) N = -1e9f, Q = 1e9f; } lim[((size_t)y * nc + c) * 2] = N; lim[((size_t)y * nc + c) * 2 + 1] = Q; }
    int nb = (H + 31) / 32;
    #pragma omp parallel for schedule(dynamic, 1)
    for (int b = 0; b < nb; b++) {
        int r0 = b * 32, r1 = MIN(H, r0 + 32); for (size_t i = (size_t)r0 * W; i < (size_t)r1 * W; i++) out[i * 4] = -1, out[i * 4 + 1] = out[i * 4 + 2] = out[i * 4 + 3] = 0;
        for (int y = 0; y < h; y++) for (int c = 0; c < nc; c++) {
            const float *l = lim + ((size_t)y * nc + c) * 2; if (l[1] < r0 || l[0] > r1) continue;
            int x0 = c * CH, n = MIN(CH, w - x0); ROW(y, x0, n) (void)N; (void)Q;
            for (int i = 0; i < n; i++) {
                if (D[0][i] < -1 || D[1][i] < -1 || D[2][i] < -1 || D[3][i] < -1) continue;
                float ax = X[0][i], bx = X[1][i], cx = X[2][i], dx = X[3][i], ay = Y[0][i], by = Y[1][i], cy = Y[2][i], dy = Y[3][i];
                float lo = MIN(MIN(ay, by), MIN(cy, dy)), hi = MAX(MAX(ay, by), MAX(cy, dy)), le = MIN(MIN(ax, bx), MIN(cx, dx)), ri = MAX(MAX(ax, bx), MAX(cx, dx));
                int y0 = MAX(r0, (int)ceilf(lo - .5f)), y1 = MIN(r1 - 1, (int)floorf(hi - .5f)), xa = MAX(0, (int)ceilf(le - .5f)), xb = MIN(W - 1, (int)floorf(ri - .5f)); if (y0 > y1 || xa > xb) continue;
                float ex = MAX(hypotf(bx - ax, by - ay), hypotf(dx - cx, dy - cy)), ey = MAX(hypotf(cx - ax, cy - ay), hypotf(dx - bx, dy - by)), st = MAX(ex, ey);
                for (int tr = 0; tr < 2; tr++) {  // triangles a b c and d c b
                    float px = tr ? dx : ax, py = tr ? dy : ay, qx = tr ? cx : bx, qy = tr ? cy : by, sx = tr ? bx : cx, sy = tr ? by : cy, A = (qx - px) * (sy - py) - (qy - py) * (sx - px); if (A <= 1e-7f) continue;
                    float iA = 1 / A, dp = tr ? D[3][i] : D[0][i], dq = tr ? D[2][i] : D[1][i], ds = tr ? D[1][i] : D[2][i];
                    for (int yy = y0; yy <= y1; yy++) for (int xx = xa; xx <= xb; xx++) {
                        float fx = xx + .5f - px, fy = yy + .5f - py, u = (fx * (sy - py) - fy * (sx - px)) * iA, v = ((qx - px) * fy - (qy - py) * fx) * iA; if (u < -1e-4f || v < -1e-4f || u + v > 1.0001f) continue;
                        float d = dp + u * (dq - dp) + v * (ds - dp), *o = out + ((size_t)yy * W + xx) * 4; if (d <= o[0]) continue;
                        o[0] = d; o[1] = x0 + i + (tr ? 1 - u : u); o[2] = y + (tr ? 1 - v : v); o[3] = st;
                    }
                }
            }
        }
    }
    free(lim);
}

// Catmull-Rom lookup, limited to the range of the nearest four pixels so that bright bulbs do not get dark rings. x, y in pixels, centres at .5
static inline void cubic(const float *im, int w, int h, float x, float y, float *o) {
    x -= .5f; y -= .5f; int ix = (int)floorf(x), iy = (int)floorf(y); float f = x - ix, g = y - iy, a[4], b[4];
    a[0] = f * (-.5f + f * (1 - .5f * f)); a[1] = 1 + f * f * (-2.5f + 1.5f * f); a[2] = f * (.5f + f * (2 - 1.5f * f)); a[3] = f * f * (-.5f + .5f * f); b[0] = g * (-.5f + g * (1 - .5f * g)); b[1] = 1 + g * g * (-2.5f + 1.5f * g); b[2] = g * (.5f + g * (2 - 1.5f * g)); b[3] = g * g * (-.5f + .5f * g);
    float s[4] = {0}, mn[4] = {1e9f, 1e9f, 1e9f, 1e9f}, mx[4] = {0}; int in = ix >= 1 && iy >= 1 && ix < w - 2 && iy < h - 2;
    for (int j = 0; j < 4; j++) { const float *r = im + (size_t)(in ? iy - 1 + j : MIN(MAX(iy - 1 + j, 0), h - 1)) * w * 4; for (int i = 0; i < 4; i++) { const float *p = r + (in ? ix - 1 + i : MIN(MAX(ix - 1 + i, 0), w - 1)) * 4; float k = a[i] * b[j];
        #pragma omp simd
        for (int c = 0; c < 4; c++) s[c] += k * p[c];
        if ((i == 1 || i == 2) && (j == 1 || j == 2)) for (int c = 0; c < 4; c++) mn[c] = MIN(mn[c], p[c]), mx[c] = MAX(mx[c], p[c]); } }
    for (int c = 0; c < 4; c++) { float e = .2f * (mx[c] - mn[c]); o[c] = clampf(s[c], MAX(0, mn[c] - e), mx[c] + e); }
}
// The same near an edge: only pixels of the surface with inverse depth d take part
static inline void careful(const float *im, const float *inv, const float *conf, int w, int h, float x, float y, float d, float *o) {
    x -= .5f; y -= .5f; int ix = (int)floorf(x), iy = (int)floorf(y); float f = x - ix, g = y - iy, s = 0, c[3] = {0}, it = 1 / (.05f * d + 1.5e-4f);
    for (int j = -1; j < 3; j++) for (int i = -1; i < 3; i++) { size_t k = (size_t)MIN(MAX(iy + j, 0), h - 1) * w + MIN(MAX(ix + i, 0), w - 1); float a = i - f, b = j - g, e = (inv[k] - d) * it; e *= e; float q = expf(-1.6f * (a * a + b * b)) * fabsf(conf[k]) / (1 + e * e) + 1e-9f; s += q; for (int l = 0; l < 3; l++) c[l] += q * im[4 * k + l]; }
    for (int l = 0; l < 3; l++) o[l] = c[l] / s;
}
void half(int w, int h, const float *a, float *o) {
    #pragma omp parallel for schedule(static)
    for (int y = 0; y < h / 2; y++) for (int x = 0; x < w / 2; x++) for (int c = 0; c < 4; c++) { size_t i = ((size_t)(2 * y) * w + 2 * x) * 4 + c; o[((size_t)y * (w / 2) + x) * 4 + c] = .25f * (a[i] + a[i + 4] + a[i + 4 * w] + a[i + 4 * w + 4]); }
}
// Blends n drawn keys. im[k], m1[k]: key colour (rgba) and its half-size copy; map[k]: from raster; cf[k]: confidence; tw[k]: weight by position on the path.
// rgb[H*W*3], inv[H*W] (supersampled target). Returns the number of pixels no key could see (filled from the farther side of the hole,
// clean and dark neighbours first: a dim patch is not noticed, a smeared lamp is).
long blend(int n, const int *w, const int *h, const float **im, const float **m1, const float **map, const float **cf, const float **iv, const float *tw, int W, int H, float px, float *rgb, float *inv) {
    long holes = 0; unsigned char *good = malloc((size_t)W * H);
    // Lamps that only one key claims to be here are copies out of place (seen through twigs, or beside an edge): lm = brightness of each key in this view, 0 where it is dark, -1 where it sees nothing
    float *lm[8]; unsigned char *mk[8]; for (int k = 0; k < n; k++) {
        lm[k] = malloc((size_t)W * H * 4); mk[k] = calloc((size_t)W * H, 1);
        #pragma omp parallel for schedule(static)
        for (size_t i = 0; i < (size_t)W * H; i++) { const float *m = map[k] + 4 * i; if (m[0] < 0) { lm[k][i] = -1; continue; } const float *p = im[k] + ((size_t)MIN(MAX((int)m[2], 0), h[k] - 1) * w[k] + MIN(MAX((int)m[1], 0), w[k] - 1)) * 4; lm[k][i] = MAX(MAX(p[0], p[1]), p[2]); mk[k][i] = p[3] > 1.5f; }
    }
    #pragma omp parallel for schedule(dynamic, 16) reduction(+ : holes)
    for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) {
        size_t i = (size_t)y * W + x; float wt[8], s = 0, c[3] = {0}, dz = 0, ok[8], all = 0; good[i] = 0;
        for (int k = 0; k < n; k++) if (lm[k][i] >= 0) all += tw[k];
        for (int k = 0; k < n; k++) {  // ok: 0 for a copy that no other key confirms (one that sees something nearer here cannot tell); the key that is almost alone at this place of the path is always believed
            float l = lm[k][i], u = all > 0 ? clampf((.8f - tw[k] / all) / .25f, 0, 1) : 0, best = -1; ok[k] = 1; if (!mk[k][i] || l < .15f || u <= 0) continue;
            for (int j = 0; j < n; j++) if (j != k && lm[j][i] >= 0 && map[j][4 * i] < map[k][4 * i] * 1.03f + 1e-4f) { float b = 0; for (int Y = MAX(y - 3, 0); Y <= MIN(y + 3, H - 1); Y++) for (int X = MAX(x - 3, 0); X <= MIN(x + 3, W - 1); X++) b = MAX(b, lm[j][(size_t)Y * W + X]); best = MAX(best, b); }
            if (best >= 0) ok[k] = 1 - u * clampf((.5f - best / l) / .25f, 0, 1);
        }
        for (int k = 0; k < n; k++) {
            const float *m = map[k] + 4 * i; if (m[0] < 0) { wt[k] = 0; continue; }
            float q = MAX(1, m[3] / px), v = 1; for (int j = 0; j < n; j++) if (j != k) { float o = map[j][4 * i]; if (o < 0) continue; float g = (o - m[0] * 1.02f - 1e-4f) / (.03f * m[0] + 2e-4f); v *= 1 - clampf(g, 0, 1) * MIN(1, tw[j] * 8) * ok[j] * soft((tw[j] / MAX(tw[k], 1e-6f) - .15f) / .45f); }  // the last factor: near a key its own picture is right, and a neighbour with little weight must not punch holes into it with twigs a little out of place
            int X = MIN(MAX((int)m[1], 0), w[k] - 1), Y = MIN(MAX((int)m[2], 0), h[k] - 1); float rim = MIN(MIN(m[1], w[k] - m[1]), MIN(m[2], h[k] - m[2])) / (.05f * w[k]); rim = clampf(rim, 0, 1); rim *= rim * (3 - 2 * rim);  // fades out towards the border of the key, or a line would show where its picture ends and the other goes on alone
            wt[k] = (tw[k] * v * rim * ok[k] + 1e-5f * (.001f + ok[k])) * fabsf(cf[k][(size_t)Y * w[k] + X]) / (q * q * q); s += wt[k]; if (fabsf(cf[k][(size_t)Y * w[k] + X]) > .3f) good[i] = 1;
        }
        if (s <= 0) { inv[i] = -1; rgb[3 * i] = rgb[3 * i + 1] = rgb[3 * i + 2] = 0; holes++; continue; }
        for (int k = 0; k < n; k++) if (wt[k] > .002f * s) {
            const float *m = map[k] + 4 * i; float o[4]; size_t at = (size_t)MIN(MAX((int)m[2], 0), h[k] - 1) * w[k] + MIN(MAX((int)m[1], 0), w[k] - 1); if (cf[k][at] < 0) careful(im[k], iv[k], cf[k], w[k], h[k], m[1], m[2], iv[k][at], o); else { float l = clampf(-log2f(MAX(m[3], .01f)), 0, 1); if (l < 1) cubic(im[k], w[k], h[k], m[1], m[2], o); if (l > .02f) { float p[4]; cubic(m1[k], w[k] / 2, h[k] / 2, m[1] * .5f, m[2] * .5f, p); if (l < 1) for (int q = 0; q < 3; q++) o[q] += l * (p[q] - o[q]); else memcpy(o, p, 16); } }
            float a = wt[k] / s; for (int q = 0; q < 3; q++) c[q] += a * o[q]; dz += a * m[0];
        }
        memcpy(rgb + 3 * i, c, 12); inv[i] = dz;
    }
    if (holes) {
        float *cp = malloc((size_t)W * H * 4); memcpy(cp, inv, (size_t)W * H * 4); static const int DX[8] = {1, -1, 0, 0, 1, 1, -1, -1}, DY[8] = {0, 0, 1, -1, 1, -1, 1, -1};
        #pragma omp parallel for schedule(dynamic, 16)
        for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) if (cp[(size_t)y * W + x] < 0) {
            float d[8], far = 1e9f, s = 0, c[3] = {0}, z = 0; size_t at[8];
            for (int k = 0; k < 8; k++) { d[k] = 0; for (int r = 1; r < 200; r++) { int X = x + DX[k] * r, Y = y + DY[k] * r; if (X < 0 || Y < 0 || X >= W || Y >= H) break; size_t j = (size_t)Y * W + X; if (cp[j] >= 0) { d[k] = 1.f / (r * (k > 3 ? 1.41f : 1)); at[k] = j; far = MIN(far, cp[j]); break; } } }
            for (int k = 0; k < 8; k++) if (d[k] > 0) { const float *p = rgb + 3 * at[k]; float q = d[k] * d[k] * (good[at[k]] ? 1 : .01f) / (.05f + p[0] + p[1] + p[2]) * expf(-(cp[at[k]] - far) / (.1f * far + 1e-3f)); s += q; for (int j = 0; j < 3; j++) c[j] += q * rgb[3 * at[k] + j]; z += q * cp[at[k]]; }
            size_t i = (size_t)y * W + x; if (s > 0) { for (int j = 0; j < 3; j++) rgb[3 * i + j] = c[j] / s; inv[i] = z / s; } else inv[i] = 0;
        }
        free(cp);
    }
    for (int k = 0; k < n; k++) free(lm[k]), free(mk[k]);
    free(good); return holes;
}
// Supersampled target to the final size with a Gaussian of sig output pixels. T: F, cx, cy of the supersampled view. mist: mean of distance / far, as the renderer's mist pass
void down(int W, int H, int ss, const float *rgb, const float *inv, const float *T, float far, float sig, float *o, float *depth, float *mist) {
    int w = W / ss, h = H / ss, R = (int)ceilf(3 * sig * ss), n = 2 * R + ss; float k[64], s = 0; for (int i = 0; i < n; i++) { float d = (i - R + .5f) / ss - .5f; k[i] = expf(-d * d / (2 * sig * sig)); s += k[i]; } for (int i = 0; i < n; i++) k[i] /= s;
    float *tmp = malloc((size_t)w * H * 12);
    #pragma omp parallel for schedule(static)
    for (int y = 0; y < H; y++) for (int x = 0; x < w; x++) { float c[3] = {0}; for (int i = 0; i < n; i++) { int X = MIN(MAX(x * ss - R + i, 0), W - 1); const float *p = rgb + ((size_t)y * W + X) * 3; for (int q = 0; q < 3; q++) c[q] += k[i] * p[q]; } memcpy(tmp + ((size_t)y * w + x) * 3, c, 12); }
    #pragma omp parallel for schedule(static)
    for (int y = 0; y < h; y++) {
        float *r = o + (size_t)y * w * 3; memset(r, 0, w * 12); for (int i = 0; i < n; i++) { const float *p = tmp + (size_t)MIN(MAX(y * ss - R + i, 0), H - 1) * w * 3; for (int x = 0; x < w * 3; x++) r[x] += k[i] * p[x]; }
        for (int x = 0; x < w; x++) { float m = 0, near = 0; for (int j = 0; j < ss; j++) for (int i = 0; i < ss; i++) { int X = x * ss + i, Y = y * ss + j; float v = inv[(size_t)Y * W + X], a = (X + .5f - T[1]) / T[0], b = (Y + .5f - T[2]) / T[0]; near = MAX(near, v); m += v > 0 ? MIN(1, sqrtf(1 + a * a + b * b) / (v * far)) : 1; } mist[(size_t)y * w + x] = m / (ss * ss); depth[(size_t)y * w + x] = near > 1e-8f ? 1 / near : 1e10f; }
    }
    free(tmp);
}
// Lens blur from depth. ap: aperture diameter in metres (focal length / f-number), F: focal length in pixels, focus in metres
void dof(int w, int h, const float *a, const float *depth, float F, float ap, float focus, float *o) {
    float *r = malloc((size_t)w * h * 4), mx = 0;
    #pragma omp parallel for reduction(max : mx)
    for (size_t i = 0; i < (size_t)w * h; i++) { r[i] = MIN(24, .5f * ap * F * fabsf(1 / MAX(depth[i], .1f) - 1 / focus)); mx = MAX(mx, r[i]); }
    int R = (int)ceilf(mx);
    #pragma omp parallel for schedule(dynamic, 8)
    for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) {
        size_t i = (size_t)y * w + x; float c[3] = {0}, s = 0;
        for (int q = MAX(0, y - R); q <= MIN(h - 1, y + R); q++) for (int p = MAX(0, x - R); p <= MIN(w - 1, x + R); p++) { size_t j = (size_t)q * w + p; float e = depth[j] > depth[i] * 1.02f ? MIN(r[j], r[i]) : r[j], d = sqrtf((float)((p - x) * (p - x) + (q - y) * (q - y))), k = clampf(e - d + .5f, 0, 1) / MAX(e * e, .25f); if (k <= 0) continue; s += k; for (int l = 0; l < 3; l++) c[l] += k * a[3 * j + l]; }
        for (int l = 0; l < 3; l++) o[3 * i + l] = s > 0 ? c[l] / s : a[3 * i + l];
    }
    free(r);
}
// Shutter blur of the still scene. K: F, cx, cy; M, t take this camera's space to the camera at the end of the exposure; the exposure is centred on the frame
void shutter(int w, int h, const float *a, const float *depth, const float *K, const float *M, const float *t, int taps, float *o) {
    float *v = malloc((size_t)w * h * 8);
    #pragma omp parallel for
    for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) { size_t i = (size_t)y * w + x; float u = (x + .5f - K[1]) / K[0], q = -(y + .5f - K[2]) / K[0], d = 1 / depth[i], A = M[0] * u + M[1] * q - M[2] + t[0] * d, B = M[3] * u + M[4] * q - M[5] + t[1] * d, C = -(M[6] * u + M[7] * q - M[8] + t[2] * d); if (C < .02f) C = .02f; v[2 * i] = clampf(K[1] + K[0] * A / C - x - .5f, -40, 40); v[2 * i + 1] = clampf(K[2] - K[0] * B / C - y - .5f, -40, 40); }
    #pragma omp parallel for schedule(dynamic, 8)
    for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) {
        size_t i = (size_t)y * w + x; float vx = v[2 * i], vy = v[2 * i + 1], c[3] = {0}; if (vx * vx + vy * vy < .04f) { memcpy(o + 3 * i, a + 3 * i, 12); continue; } int n = MIN(taps, 2 + (int)hypotf(vx, vy) * 2);
        for (int k = 0; k < n; k++) { float s = (k + .5f) / n - .5f, X = clampf(x + vx * s, 0, w - 1.001f), Y = clampf(y + vy * s, 0, h - 1.001f); int ix = X, iy = Y; float f = X - ix, g = Y - iy; const float *p = a + ((size_t)iy * w + ix) * 3; for (int l = 0; l < 3; l++) c[l] += (1 - g) * ((1 - f) * p[l] + f * p[l + 3]) + g * ((1 - f) * p[l + 3 * w] + f * p[l + 3 * w + 3]); }
        for (int l = 0; l < 3; l++) o[3 * i + l] = c[l] / n;
    }
    free(v);
}
