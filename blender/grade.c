// The camera finish of grade.py: haze, falling snow, lens glow and film curve on one core. grade.py holds the meaning and the constants of the camera; this file only does the work on the pixels.
#include <math.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#define MIN(a, b) ((a) < (b) ? (a) : (b))
#define MAX(a, b) ((a) > (b) ? (a) : (b))
#define CL(x, a, b) ((x) < (a) ? (a) : (x) > (b) ? (b) : (x))
#define P3(y) ((size_t)(y) * W * 3)
static inline int refl(int i, int n) { while (i < 0 || i >= n) i = i < 0 ? -1 - i : 2 * n - 1 - i; return i; }     // edges as in scipy ("reflect")
// base 2 logarithm of a normal positive number, to 2e-6; written so that the compiler can do eight at a time
static inline float lg2(float x) {
    union { float f; int32_t i; } u = {x}; int32_t e = (u.i - 0x3f3504f3) >> 23; u.i -= e * (1 << 23); float m = u.f, t = (m - 1) / (m + 1), q = t * t;
    return e + t * (2.8853900818f + q * (.9617966939f + q * (.5770780164f + q * (.4121985831f + q * .3205988979f))));
}
// Gaussian blur of an H x W x 3 picture, the kernel of scipy (cut off at four sigma)
static void gauss(int W, int H, const float *a, float *out, double s) {
    int R = (int)(4 * s + .5), n = W * 3; float *k = malloc((R + 1) * 4), *row = malloc((size_t)(W + 2 * R) * 12); double sum = 1; for (int i = 1; i <= R; i++) sum += 2 * exp(-.5 * i * i / (s * s)); for (int i = 0; i <= R; i++) k[i] = exp(-.5 * i * i / (s * s)) / sum;
    for (int y = 0; y < H; y++) {
        float *r = row + 3 * R, *o = out + P3(y); const float *c = a + P3(y); for (int i = 0; i < n; i++) r[i] = k[0] * c[i];
        for (int j = 1; j <= R; j++) { const float *u = a + P3(refl(y - j, H)), *d = a + P3(refl(y + j, H)); float q = k[j]; for (int i = 0; i < n; i++) r[i] += q * (u[i] + d[i]); }
        for (int x = 1; x <= R; x++) for (int c = 0; c < 3; c++) r[-3 * x + c] = r[3 * refl(-x, W) + c], r[3 * (W - 1 + x) + c] = r[3 * refl(W - 1 + x, W) + c];
        for (int i0 = 0; i0 < n; i0 += 1536) { int m = MIN(1536, n - i0); const float *p = r + i0; float *q = o + i0; for (int i = 0; i < m; i++) q[i] = k[0] * p[i]; for (int j = 1; j <= R; j++) { float f = k[j]; const float *u = p - 3 * j, *d = p + 3 * j; for (int i = 0; i < m; i++) q[i] += f * (u[i] + d[i]); } }
    }
    free(k); free(row);
}
// A wide blur is made on a picture reduced n times and drawn up again row by row: the same to within a fraction of one step of the finished picture
typedef struct { int n, w, h; float *b; int *ix; float *fx; } Soft;
static Soft soft(int W, int H, const float *a, double s) {
    Soft q; int n = q.n = MAX(1, (int)(s / (s < 20 ? 4 : 5))); int w = q.w = (W + n - 1) / n, h = q.h = (H + n - 1) / n; float *t = calloc((size_t)w * h * 3, 4); q.b = malloc((size_t)w * h * 12); q.ix = malloc(W * 4); q.fx = malloc(W * 4);
    float f = 1.f / (n * n); if (n == 1) memcpy(t, a, (size_t)w * h * 12);
    else for (int y = 0; y < h * n; y++) { const float *r = a + P3(refl(y, H)); float *o = t + (size_t)(y / n) * w * 3; for (int X = 0; X < w; X++) { float s0 = 0, s1 = 0, s2 = 0; if ((X + 1) * n <= W) for (int i = X * n; i < X * n + n; i++) s0 += r[3 * i], s1 += r[3 * i + 1], s2 += r[3 * i + 2]; else for (int i = X * n; i < X * n + n; i++) { int j = refl(i, W); s0 += r[3 * j]; s1 += r[3 * j + 1]; s2 += r[3 * j + 2]; } o[3 * X] += f * s0; o[3 * X + 1] += f * s1; o[3 * X + 2] += f * s2; } }
    double v = n == 1 ? s : sqrt(MAX(s * s - (n * n - 1) / 12. - n * n / 6., 0)) / n; gauss(w, h, t, q.b, v); free(t);        // what averaging and drawing up blur by themselves is taken off
    for (int x = 0; x < W; x++) { float p = CL((x + .5f) / n - .5f, 0, w - 1); int i = MIN((int)p, MAX(w - 2, 0)); q.ix[x] = 3 * i; q.fx[x] = p - i; } return q;
}
static void row(const Soft *q, int W, int y, float *o, float *t) {        // row y of the blurred picture; t: room for one row
    if (q->n == 1) { memcpy(o, q->b + P3(y), W * 12); return; }
    float p = CL((y + .5f) / q->n - .5f, 0, q->h - 1); int i = MIN((int)p, MAX(q->h - 2, 0)); float f = p - i; const float *a = q->b + (size_t)i * q->w * 3, *b = a + (q->h > 1 ? q->w * 3 : 0); for (int j = 0; j < q->w * 3; j++) t[j] = a[j] * (1 - f) + b[j] * f;
    for (int x = 0; x < W; x++) { const float *c = t + q->ix[x]; float g = q->fx[x]; o[3 * x] = c[0] * (1 - g) + c[3] * g; o[3 * x + 1] = c[1] * (1 - g) + c[4] * g; o[3 * x + 2] = c[2] * (1 - g) + c[5] * g; }
}
static void drop(Soft *q) { free(q->b); free(q->ix); free(q->fx); }
// sums over 5 x 5 pixels of K channels, edges repeated. SUMS(K) { fill the K channels of row y } MADE(K) { use the means of row y } DONE
#define SUMS(K) { float *ring = malloc((size_t)5 * K * W * 4), *line = malloc((size_t)(W + 4) * K * 4), *sum = malloc((size_t)K * W * 4); \
    for (int yy = -2, made = -1; yy < H; yy++) { int need = MIN(yy + 2, H - 1); \
        while (made < need) { int y = ++made; float *L = line + 2;
#define MADE(K) for (int k = 0; k < K; k++) { float *l = L + (size_t)k * (W + 4), *o = ring + ((size_t)(y % 5) * K + k) * W; l[-1] = l[-2] = l[0]; l[W] = l[W + 1] = l[W - 1]; for (int x = 0; x < W; x++) o[x] = l[x - 2] + l[x - 1] + l[x] + l[x + 1] + l[x + 2]; } } \
        if (yy < 0) continue; int y = yy; { const float *r[5]; for (int j = 0; j < 5; j++) r[j] = ring + (size_t)(CL(y + j - 2, 0, H - 1) % 5) * K * W; for (size_t i = 0; i < (size_t)K * W; i++) sum[i] = (r[0][i] + r[1][i] + r[2][i] + r[3][i] + r[4][i]) * .04f; } float *M = sum;
#define DONE } \
    free(ring); free(line); free(sum); }
// haze per pixel from the distance, made to follow the edges of the picture (guided filter of He, Sun and Tang, radius 2, on the logarithm of the colours). fg: H*W
static void haze(int W, int H, const float *img, const float *dist, float *fg) {
    enum { N = 8192 }; const float top = 420, eps = 2e-4f; float *lut = malloc((N + 2) * 4); for (int i = 0; i < N + 2; i++) { double r = (double)i / N; lut[i] = .52 * (1 - exp(-pow(r * r * top / 135, 1.4))); }       // even steps in the square root of the distance
    size_t S = (size_t)W * H; float *raw = malloc(S * 4), *g = malloc(S * 12), *co = malloc(S * 16), *lo = malloc(S * 4), *hi = malloc(S * 4), *pad = malloc((W + 4) * 4);
    for (int y = 0; y < H; y++) { float *p = pad + 2; memcpy(p, dist + (size_t)y * W, W * 4); p[-1] = p[-2] = p[0]; p[W] = p[W + 1] = p[W - 1]; float *a = lo + (size_t)y * W, *b = hi + (size_t)y * W; for (int x = 0; x < W; x++) { float u = MIN(p[x - 2], p[x - 1]), v = MIN(p[x + 1], p[x + 2]), s = MAX(p[x - 2], p[x - 1]), t = MAX(p[x + 1], p[x + 2]); u = MIN(u, v); s = MAX(s, t); a[x] = MIN(u, p[x]); b[x] = MAX(s, p[x]); } }
    for (int y = 0; y < H; y++) {
        const float *a[5], *b[5], *d = dist + (size_t)y * W; float *o = raw + (size_t)y * W, *G = g + P3(y); const float *c = img + P3(y); for (int j = 0; j < 5; j++) { int q = CL(y + j - 2, 0, H - 1); a[j] = lo + (size_t)q * W; b[j] = hi + (size_t)q * W; }
        for (int x = 0; x < W; x++) {
            float l = a[0][x], h = b[0][x]; for (int j = 1; j < 5; j++) { l = MIN(l, a[j][x]); h = MAX(h, b[j][x]); } float k = (d[x] - l) / MAX(h - l, 1e-3f), p = sqrtf(CL(l, 0, top) / top) * N, q = sqrtf(CL(h, 0, top) / top) * N; int i = p, j = q; float f0 = lut[i] + (lut[i + 1] - lut[i]) * (p - i), f1 = lut[j] + (lut[j + 1] - lut[j]) * (q - j); o[x] = f0 * (1 - k) + f1 * k;
        }
        for (int i = 0; i < 3 * W; i++) G[i] = lg2(MAX(c[i], 1e-3f)) * (1 / 12.f);
    }
    #define C(k) (L + (size_t)(k) * (W + 4))[x]
    #define A(k) (M + (size_t)(k) * W)[x]
    SUMS(13) { const float *G = g + P3(y), *f = raw + (size_t)y * W; for (int x = 0; x < W; x++) { float r = G[3 * x], q = G[3 * x + 1], b = G[3 * x + 2], F = f[x]; C(0) = r; C(1) = q; C(2) = b; C(3) = F; C(4) = r * F; C(5) = q * F; C(6) = b * F; C(7) = r * r; C(8) = r * q; C(9) = r * b; C(10) = q * q; C(11) = q * b; C(12) = b * b; } }
    MADE(13) { float *o = co + (size_t)y * W * 4; for (int x = 0; x < W; x++) {        // the symmetric 3 x 3 system of every pixel, solved by its inverse
            float m0 = A(0), m1 = A(1), m2 = A(2), mf = A(3), c0 = A(4) - m0 * mf, c1 = A(5) - m1 * mf, c2 = A(6) - m2 * mf, p = A(7) - m0 * m0 + eps, q = A(8) - m0 * m1, r = A(9) - m0 * m2, s = A(10) - m1 * m1 + eps, t = A(11) - m1 * m2, v = A(12) - m2 * m2 + eps;
            float a = s * v - t * t, b = r * t - q * v, c = q * t - r * s, d = p * v - r * r, e = q * r - p * t, f = p * s - q * q, i = 1 / (p * a + q * b + r * c), a0 = (a * c0 + b * c1 + c * c2) * i, a1 = (b * c0 + d * c1 + e * c2) * i, a2 = (c * c0 + e * c1 + f * c2) * i;
            o[4 * x] = a0; o[4 * x + 1] = a1; o[4 * x + 2] = a2; o[4 * x + 3] = mf - a0 * m0 - a1 * m1 - a2 * m2; } }
    DONE
    SUMS(4) { const float *c = co + (size_t)y * W * 4; for (int x = 0; x < W; x++) { C(0) = c[4 * x]; C(1) = c[4 * x + 1]; C(2) = c[4 * x + 2]; C(3) = c[4 * x + 3]; } }
    MADE(4) { const float *G = g + P3(y); float *o = fg + (size_t)y * W; for (int x = 0; x < W; x++) { float v = A(0) * G[3 * x] + A(1) * G[3 * x + 1] + A(2) * G[3 * x + 2] + A(3); o[x] = CL(v, 0, .6f); } }
    DONE
    free(lut); free(raw); free(g); free(co); free(lo); free(hi); free(pad);
}
// A lamp gives its glow to the haze, the snow and the lens only while it is in the picture. So that the glow does not go out at once when the lamp leaves, what is brighter than .8 counts less and less towards the edge (.12 of the height)
static inline float fade(int W, int H, int x, int y) { float e = CL((MIN(MIN(x, W - 1 - x), MIN(y, H - 1 - y)) + .5f) / (.12f * H), 0, 1); return e * e * (3 - 2 * e); }
static Soft glow(int W, int H, const float *img, double s) {
    float *b = malloc((size_t)W * H * 12); memcpy(b, img, (size_t)W * H * 12); for (int y = 0; y < H; y++) { float *c = b + P3(y); for (int x = 0; x < W; x++, c += 3) { float m = MAX(MAX(c[0], c[1]), c[2]); if (m > .8f) { float k = (.8f + (m - .8f) * fade(W, H, x, y)) / m; c[0] *= k; c[1] *= k; c[2] *= k; } } }
    Soft q = soft(W, H, b, s); free(b); return q;
}
// img: linear H*W*3, is overwritten. dist: metres H*W. fl: n flakes of 7 (x, y, view depth, direction x, y, streak length, sharpness s) and their strength. gam: exposure and look are fixed here as in grade.py. out: display values 0..1, H*W*3, or with bytes set 0..255
void finish(int W, int H, float *img, const float *dist, int n, const float *fl, float gain, float *out, unsigned char *bytes) {
    size_t S = (size_t)W * H; float *fg = malloc(S * 4), *add = calloc(S, 4), *hot = malloc(S * 12), *t = malloc((W + 8) * 12), *r = malloc((W + 8) * 12), *acc = malloc((W + 8) * 12); static const float SKY[3] = {.030f, .046f, .090f}, SNOW[3] = {.10f, .13f, .20f};
    haze(W, H, img, dist, fg); Soft w = glow(W, H, img, H / 9.);
    for (int y = 0; y < H; y++) { row(&w, W, y, r, t); float *c = img + P3(y); const float *f = fg + (size_t)y * W; for (int x = 0; x < W; x++) { float k = f[x] * .82f; for (int q = 0; q < 3; q++) c[3 * x + q] = c[3 * x + q] * (1 - k) + (SKY[q] + r[3 * x + q] * .55f) * k; } }
    drop(&w);
    for (int i = 0; i < n; i++) {
        const float *f = fl + 8 * i; float X = f[0], Y = f[1], z = f[2], dx = f[3], dy = f[4], half = f[5] / 2, s = f[6], a = f[7], q = 1.2f / (s * s); int R = (int)(s * 2.2f + half + 2), cx = (int)X, cy = (int)Y, x0 = MAX(0, cx - R), x1 = MIN(W, cx + R + 1), y0 = MAX(0, cy - R), y1 = MIN(H, cy + R + 1);
        for (int y = y0; y < y1; y++) { float *o = add + (size_t)y * W; const float *d = dist + (size_t)y * W; float v = y - Y; for (int x = x0; x < x1; x++) { float u = x - X, e = fabsf(u * dx + v * dy) - half, p = v * dx - u * dy; e = MAX(e, 0); float g = d[x] > z ? a * expf(-(e * e + p * p) * q) : 0; o[x] = MAX(o[x], g); } }
    }
    w = glow(W, H, img, H / 14.);
    for (int y = 0; y < H; y++) {
        row(&w, W, y, r, t); float *c = img + P3(y), *h = hot + P3(y); const float *f = add + (size_t)y * W;
        for (int x = 0; x < W; x++) { float k = f[x]; for (int q = 0; q < 3; q++) c[3 * x + q] = c[3 * x + q] * (1 - k) + (r[3 * x + q] * 1.25f + SNOW[q]) * k; float a = MIN(c[3 * x], 30), b = MIN(c[3 * x + 1], 30), d = MIN(c[3 * x + 2], 30), m = MAX(a, b); m = (MAX(m, d) - .8f) / 1.2f; m = CL(m, 0, 1);
            if (b > 4 && b > d) { float g = CL(b / MAX(a, .01f) * .5f - 1, 0, 1); m *= 1 - g + g * 4 / b; }      // a green traffic light dyed half the sky and went out with a blink when it left the picture: it glows as if a fifth as bright
            if (m > 0) m *= fade(W, H, x, y); h[3 * x] = a * m; h[3 * x + 1] = b * m; h[3 * x + 2] = d * m; }
    }
    drop(&w); static const double SZ[4] = {.0025, .008, .025, .07}; static const float WT[4] = {.16f, .10f, .065f, .04f}; Soft g[4]; for (int i = 0; i < 4; i++) g[i] = soft(W, H, hot, H * SZ[i]);
    for (int y = 0; y < H; y++) {
        float *c = img + P3(y), vy = ((float)y / H - .5f) * .8f; memset(acc, 0, W * 12); for (int i = 0; i < 4; i++) { row(&g[i], W, y, r, t); for (int j = 0; j < 3 * W; j++) acc[j] += WT[i] * r[j]; }
        float *o = out ? out + P3(y) : 0; unsigned char *b8 = bytes ? bytes + P3(y) : 0; float D[3][256];
        for (int x0 = 0; x0 < W; x0 += 256) {
            int m = MIN(256, W - x0);
            for (int i = 0; i < m; i++) {
                int x = x0 + i; float vx = (float)x / W - .5f, v = (1 - .75f * (vx * vx + vy * vy)) * gain, R = (c[3 * x] + acc[3 * x]) * v, G = (c[3 * x + 1] + acc[3 * x + 1]) * v, B = (c[3 * x + 2] + acc[3 * x + 2]) * v;
                D[0][i] = R * .842479062253094f + G * .0784335999999992f + B * .0792237451477643f; D[1][i] = R * .0423282422610123f + G * .878468636469772f + B * .0791661274605434f; D[2][i] = R * .0423756549057051f + G * .0784336f + B * .879142973793104f;
            }
            for (int q = 0; q < 3; q++) for (int i = 0; i < m; i++) { float v = lg2(MAX(D[q][i], 1e-10f)); v = (CL(v, -12.47393f, 4.026069f) + 12.47393f) * (1 / 16.5f); D[q][i] = -.00232f + v * (.1191f + v * (.4298f + v * (-6.868f + v * (31.96f + v * (-40.14f + v * 15.5f))))); }
            for (int i = 0; i < m; i++) {
                float r_ = D[0][i], g_ = D[1][i], b_ = D[2][i], p[3] = {r_ * 1.19687900512017f - g_ * .0980208811401368f - b_ * .0990297440797205f, -r_ * .0528968517574562f + g_ * 1.15190312990417f - b_ * .0989611768448433f, -r_ * .0529716355144438f - g_ * .0980434501171241f + b_ * 1.15107367264116f};
                for (int q = 0; q < 3; q++) { float v = CL(p[q], 0, 1); p[q] = v + .55f * (v - .5f) * (1 - fabsf(2 * v - 1)); } float l = (p[0] + p[1] + p[2]) / 3; for (int q = 0; q < 3; q++) { float v = l + (p[q] - l) * 1.22f; r[3 * i + q] = CL(v, 0, 1); }
            }
            if (o) memcpy(o + 3 * x0, r, m * 12); if (b8) for (int i = 0; i < 3 * m; i++) b8[3 * x0 + i] = (int)(r[i] * 255 + .5f);
        }
    }
    for (int i = 0; i < 4; i++) drop(&g[i]); free(fg); free(add); free(hot); free(t); free(r); free(acc);
}
