/* Laying the sleigh over the still town: vector motion blur and compositing. Built on first use by herolayer.py. */
#include <math.h>
#include <stdlib.h>
#include <string.h>
#define T 16
static inline float clampf(float x, float a, float b) { return x < a ? a : x > b ? b : x; }
static inline void take(const float *im, int H, int W, int C, float y, float x, float *o) {
    x = clampf(x, 0, W - 1.001f); y = clampf(y, 0, H - 1.001f); int i = (int)x, j = (int)y; float u = x - i, v = y - j; const float *a = im + (size_t)(j * W + i) * C, *b = a + W * C;
    for (int c = 0; c < C; c++) o[c] = (a[c] * (1 - u) + a[C + c] * u) * (1 - v) + (b[c] * (1 - u) + b[C + c] * u) * v;
}
/* q: premultiplied RGBA. m: motion during the open shutter in pixels, x right, y down. o: result.
   Every pixel gathers along the strongest motion near it. Samples that travel far enough to pass over the pixel add up;
   the share of the shutter time they leave free shows what stands still there. */
void hl_blur(int H, int W, const float *q, const float *m, float *o, int taps) {
    int th = (H + T - 1) / T, tw = (W + T - 1) / T; float *t = calloc(th * tw * 2, 4), *n = calloc(th * tw * 2, 4), *l = malloc((size_t)H * W * 4); memcpy(o, q, (size_t)H * W * 16);
    for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) {
        size_t i = (size_t)y * W + x; float a = m[2 * i], b = m[2 * i + 1]; if (q[4 * i + 3] < .02f) a = b = 0; l[i] = sqrtf(a * a + b * b); float *p = t + 2 * ((y / T) * tw + x / T); if (a * a + b * b > p[0] * p[0] + p[1] * p[1]) p[0] = a, p[1] = b; }
    for (int j = 0; j < th; j++) for (int i = 0; i < tw; i++) { float *p = n + 2 * (j * tw + i), best = 0;
        for (int dj = -2; dj <= 2; dj++) for (int di = -2; di <= 2; di++) { int J = j + dj, I = i + di; if (J < 0 || I < 0 || J >= th || I >= tw) continue; float *s = t + 2 * (J * tw + I), L = sqrtf(s[0] * s[0] + s[1] * s[1]);
            float gap = T * (float)fmax(0, fmax(abs(di), abs(dj)) - 1); if (L * .5f < gap) continue; if (L > best) best = L, p[0] = s[0], p[1] = s[1]; } }
    for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) {
        float fx = clampf((x + .5f) / T - .5f, 0, tw - 1.001f), fy = clampf((y + .5f) / T - .5f, 0, th - 1.001f); if (tw < 2 || th < 2) continue; int i = (int)fx, j = (int)fy; float u = fx - i, v = fy - j, dx = 0, dy = 0, rx = 0, ry = 0, rb = 0;
        for (int k = 0; k < 4; k++) { float *p = n + 2 * ((j + k / 2) * tw + i + k % 2), L = p[0] * p[0] + p[1] * p[1]; if (L > rb) rb = L, rx = p[0], ry = p[1]; }
        if (rb < .25f) continue;
        for (int k = 0; k < 4; k++) { float *p = n + 2 * ((j + k / 2) * tw + i + k % 2), w = (k % 2 ? u : 1 - u) * (k / 2 ? v : 1 - v); if (p[0] * rx + p[1] * ry < 0) w = -w; dx += w * p[0]; dy += w * p[1]; }   /* back and forth along a line blur alike */
        float L = sqrtf(dx * dx + dy * dy); if (L < .5f) continue; size_t I = (size_t)y * W + x; float jit = fmodf(x * .7548777f + y * .5698403f, 1.f) - .5f, acc[4] = {0}, rest[4] = {0}, ws = 0, c[4], lk;
        for (int k = 0; k < taps; k++) { float s = (k + .5f + jit * .9f) / taps - .5f, X = x + s * dx, Y = y + s * dy; if (X < 0 || Y < 0 || X > W - 1 || Y > H - 1) { X = x; Y = y; }
            take(l, H, W, 1, Y, X, &lk); take(q, H, W, 4, Y, X, c); float w = clampf(lk * .5f + .5f - fabsf(s) * L, 0, 1); ws += w; for (int z = 0; z < 4; z++) acc[z] += w * c[z], rest[z] += (1 - w) * c[z]; }
        float own = clampf(1 - l[I] / L, 0, 1), rw = taps - ws; for (int z = 0; z < 4; z++) { float bh = rw > .01f ? own * q[4 * I + z] + (1 - own) * rest[z] / rw : q[4 * I + z]; o[4 * I + z] = (acc[z] + rw * bh) / taps; } }
    free(t); free(n); free(l);
}
/* plate, out: H x W x 3 linear light. pd: distance of the plate or NULL. q: sleigh, premultiplied RGBA; qd its distance.
   r: h x w x 4, what the sleigh does to the light on the snow (RGB factor) and the distance of that snow; NULL for none. */
void hl_comp(int H, int W, const float *plate, const float *pd, const float *q, const float *qd, int h, int w, const float *r, float *out) {
    for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) {
        size_t i = (size_t)y * W + x; float f[3] = {1, 1, 1}, a = clampf(q[4 * i + 3], 0, 1), z[4], k = a;
        if (r) { take(r, h, w, 4, (y + .5f) * h / H - .5f, (x + .5f) * w / W - .5f, z); if (z[3] < 9e3f) { float on = 1; if (pd) { float e = fabsf(pd[i] - z[3]) - .04f * z[3] - .1f; if (e > 0) on = expf(-e * e * 16); } for (int c = 0; c < 3; c++) f[c] = fmaxf(0, 1 + (z[c] - 1) * on); } }
        float show = 1; if (pd && qd && a > 0) {      /* something of the town stands in front */
            float m = qd[i]; if (!(m < 1e6f)) for (int v = y > 2 ? y - 2 : 0; v <= y + 2 && v < H; v++) for (int u = x > 2 ? x - 2 : 0; u <= x + 2 && u < W; u++) m = fminf(m, qd[(size_t)v * W + u]);      /* a pixel at an edge can have colour and no distance: that of its neighbours, or the outline of a hidden leg shines through a snowbank */
            if (m < 1e6f && pd[i] < m - .35f) show = 0; }
        for (int c = 0; c < 3; c++) out[3 * i + c] = q[4 * i + c] * show + plate[3 * i + c] * f[c] * (1 - k * show); }
}
