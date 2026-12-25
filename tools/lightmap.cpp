// Offline light baker. Traces sky light, torchlight and one bounce for every static vertex and for a floor map.
// Built with the same compiler and level code as the game, so vertex order always matches. usage: node lightmap.js arena rays out.bin
#define PROP_DIR "assets/"
#include <cstdio>
#include "../src/mesh.h"
#include "../src/level.h"
#include <cstdio>
#include <cstring>
#include <numeric>
static V3 operator/(V3 a, float f) { return a * (1 / f); }
struct Tri { V3 a, e1, e2, n; Col c; int m; }; struct Node { V3 lo, hi; int l, n; };
static std::vector<Tri> tr; static std::vector<Node> nd; static std::vector<int> ix; static std::vector<V3> ce;
static float g(V3 v, int a) { return a == 0 ? v.x : a == 1 ? v.y : v.z; }
static V3 mn(V3 a, V3 b) { return {std::min(a.x, b.x), std::min(a.y, b.y), std::min(a.z, b.z)}; } static V3 mx(V3 a, V3 b) { return {std::max(a.x, b.x), std::max(a.y, b.y), std::max(a.z, b.z)}; }
static void build(int id, int b, int e) {
  V3 lo{1e9f, 1e9f, 1e9f}, hi = lo * -1, cl = lo, ch = hi; for (int k = b; k < e; k++) { auto& t = tr[ix[k]]; for (V3 p : {t.a, t.a + t.e1, t.a + t.e2}) { lo = mn(lo, p); hi = mx(hi, p); } cl = mn(cl, ce[ix[k]]); ch = mx(ch, ce[ix[k]]); }
  nd[id] = {lo, hi, b, e - b}; if (e - b <= 4) return; V3 d = ch - cl; int ax = d.x > d.y && d.x > d.z ? 0 : d.y > d.z ? 1 : 2; if (g(d, ax) < 1e-5f) return;
  const int BN = 12; int cnt[BN] = {}; V3 bl[BN], bh[BN]; for (int k = 0; k < BN; k++) { bl[k] = {1e9f, 1e9f, 1e9f}; bh[k] = bl[k] * -1; } auto bin = [&](int t) { return std::min(BN - 1, (int)((g(ce[t], ax) - g(cl, ax)) / g(d, ax) * BN)); };
  for (int k = b; k < e; k++) { int q = bin(ix[k]); cnt[q]++; auto& t = tr[ix[k]]; for (V3 p : {t.a, t.a + t.e1, t.a + t.e2}) { bl[q] = mn(bl[q], p); bh[q] = mx(bh[q], p); } } auto area = [](V3 l, V3 h) { V3 s = h - l; return s.x < 0 ? 0.f : s.x * s.y + s.y * s.z + s.z * s.x; };
  float best = 1e30f; int cut = -1; for (int s = 1; s < BN; s++) { V3 l1{1e9f, 1e9f, 1e9f}, h1 = l1 * -1, l2 = l1, h2 = h1; int n1 = 0, n2 = 0; for (int k = 0; k < BN; k++) if (cnt[k]) { if (k < s) { l1 = mn(l1, bl[k]); h1 = mx(h1, bh[k]); n1 += cnt[k]; } else { l2 = mn(l2, bl[k]); h2 = mx(h2, bh[k]); n2 += cnt[k]; } } if (!n1 || !n2) continue; float c = area(l1, h1) * n1 + area(l2, h2) * n2; if (c < best) { best = c; cut = s; } }
  if (cut < 0) return; int m = (int)(std::partition(ix.begin() + b, ix.begin() + e, [&](int t) { return bin(t) < cut; }) - ix.begin()); int l = (int)nd.size(); nd.push_back({}); nd.push_back({}); nd[id].l = l; nd[id].n = 0; build(l, b, m); build(l + 1, m, e);
}
static bool trace(V3 o, V3 d, float& t, int& hit, bool any) {
  V3 iv{1 / (fabsf(d.x) < 1e-7f ? 1e-7f : d.x), 1 / (fabsf(d.y) < 1e-7f ? 1e-7f : d.y), 1 / (fabsf(d.z) < 1e-7f ? 1e-7f : d.z)}; int st[64], sp = 0; st[sp++] = 0; hit = -1;
  auto box = [&](const Node& q) { float x0 = (q.lo.x - o.x) * iv.x, x1 = (q.hi.x - o.x) * iv.x, y0 = (q.lo.y - o.y) * iv.y, y1 = (q.hi.y - o.y) * iv.y, z0 = (q.lo.z - o.z) * iv.z, z1 = (q.hi.z - o.z) * iv.z; float a = std::max(std::max(std::min(x0, x1), std::min(y0, y1)), std::min(z0, z1)), b = std::min(std::min(std::max(x0, x1), std::max(y0, y1)), std::max(z0, z1)); return b >= std::max(a, 0.f) && a < t ? a : 1e30f; };
  while (sp) { const Node& q = nd[st[--sp]]; if (box(q) > 1e29f) continue; if (q.n) { for (int k = 0; k < q.n; k++) { int id = ix[q.l + k]; const Tri& T = tr[id]; V3 p = cross(d, T.e2); float de = dot(T.e1, p); if (fabsf(de) < 1e-9f) continue; float f = 1 / de; V3 s = o - T.a; float u = dot(s, p) * f; if (u < 0 || u > 1) continue; V3 r = cross(s, T.e1); float v = dot(d, r) * f; if (v < 0 || u + v > 1) continue; float w = dot(T.e2, r) * f; if (w > 1e-4f && w < t) { t = w; hit = id; if (any) return true; } } } else { float a = box(nd[q.l]), b = box(nd[q.l + 1]); if (a < b) { if (b < 1e29f) st[sp++] = q.l + 1; if (a < 1e29f) st[sp++] = q.l; } else { if (a < 1e29f) st[sp++] = q.l; if (b < 1e29f) st[sp++] = q.l + 1; } } }
  return hit >= 0;
}
static bool blocked(V3 o, V3 d, float t) { int h; return trace(o, d, t, h, true); }
static uint32_t rs = 1; static float rn() { rs ^= rs << 13; rs ^= rs >> 17; rs ^= rs << 5; return (rs & 0xffffff) / 16777216.f; }
static const V3 SUN = norm({.42f, .8f, .46f}), FIREC{1.f, .52f, .20f}; static V3 AMB, AUR, SUNC; static std::vector<V3> fires;
static V3 mul(V3 a, V3 b) { return {a.x * b.x, a.y * b.y, a.z * b.z}; }
static V3 sky(V3 d) { float y = std::max(d.y, 0.f); return AMB * (.55f + 1.15f * y) + AUR * (.55f * expf(-powf((y - .28f) / .22f, 2))); }
static V3 torch(V3 p, V3 n, int shadows) { V3 r{}; for (auto& f : fires) { V3 at = f + V3{0, .35f, 0}, d = at - p; float r2 = dot(d, d); if (r2 > 24 * 24) continue; float l = sqrtf(r2); d = d / std::max(l, 1e-4f); float k = dot(n, d); if (k <= 0) continue; float a = 7.5f / (1 + r2 * .42f) * k * (1 - smooth(clampf((l - 16) / 8, 0, 1))); if (a < .004f) continue; float v = 0; for (int s = 0; s < shadows; s++) { V3 j = at + V3{rn() - .5f, rn() - .2f, rn() - .5f} * .5f - p; float jl = len(j); if (!blocked(p, j / jl, jl - .55f)) v += 1.f / shadows; } r += FIREC * (a * v); } return r; }
static V3 lin(Col c) { return {powf(c.r, 2.2f), powf(c.g, 2.2f), powf(c.b, 2.2f)}; }
static V3 light(V3 p, V3 n, int rays) {
  V3 up = fabsf(n.y) < .9f ? V3{0, 1, 0} : V3{1, 0, 0}, x = norm(cross(up, n)), y = cross(n, x), o = p + n * .025f, s{}; float r0 = rn();
  for (int k = 0; k < rays; k++) { float u = (k + rn()) / rays, a = 2.39996f * k + r0 * 6.283f, r = sqrtf(u), z = sqrtf(std::max(0.f, 1 - u)); V3 d = norm(x * (cosf(a) * r) + y * (sinf(a) * r) + n * z); float t = 140; int h; if (!trace(o, d, t, h, false)) { s += d.y < -.02f ? AMB * .12f : sky(d); continue; }
    const Tri& T = tr[h]; if (T.m == M_GLOW) { s += lin(T.c) * 5.f; continue; } V3 q = o + d * t, m = T.n; if (dot(m, d) > 0) { if (t < .06f) { s += AMB * .15f; continue; } m = m * -1; } q += m * .02f; V3 e = AMB * .30f; float nl = dot(m, SUN); if (nl > 0 && !blocked(q, SUN, 120)) e += SUNC * nl; e += torch(q, m, 1); s += mul(lin(T.c) * 1.35f, e); }
  return s * (1.f / rays) + torch(o, n, 4);
}
int main(int c, char** v) {
  int id = atoi(v[1]), rays = atoi(v[2]); uint32_t part = c > 5 ? atoi(v[4]) : 0, parts = c > 5 ? atoi(v[5]) : 1; /* parts: work shared between processes, merged by lightmap.sh */ static const V3 A_[4] = {{.17f, .235f, .33f}, {.205f, .222f, .315f}, {.215f, .245f, .315f}, {.180f, .178f, .220f}}, U_[4] = {{.04f, .34f, .30f}, {.12f, .17f, .36f}, {.30f, .16f, .05f}, {.42f, .08f, .04f}}, K_[4] = {{.98f, 1.24f, 1.66f}, {1.20f, 1.18f, 1.58f}, {2.45f, 1.52f, .74f}, {1.70f, .98f, .66f}}; SUNC = K_[id]; AMB = A_[id]; AUR = U_[id];
  loadProps(); Mesh::plain = true; Mesh low = makeArena(id).body; Mesh::plain = false; Arena A = makeArena(id); fires = A.fires; rs = 77 + id;
  auto add = [&](Mesh& m, bool floor) { for (size_t k = 0; k + 2 < m.i.size(); k += 3) { auto &a = m.v[m.i[k]], &b = m.v[m.i[k + 1]], &q = m.v[m.i[k + 2]]; if (a.b[2]) continue; Tri t{a.p, b.p - a.p, q.p - a.p, {}, {a.c[0] / 255.f, a.c[1] / 255.f, a.c[2] / 255.f}, a.c[3]}; t.n = cross(t.e1, t.e2); if (len(t.n) < 1e-9f) continue; t.n = norm(t.n); if (dot(t.n, a.n) < 0) t.n = t.n * -1; if (floor) t.c = {.33f, .33f, .32f}; tr.push_back(t); } }; add(A.body, false); add(A.floor, true);
  ix.resize(tr.size()); std::iota(ix.begin(), ix.end(), 0); for (auto& t : tr) ce.push_back(t.a + (t.e1 + t.e2) * (1 / 3.f)); nd.reserve(tr.size() * 2 + 8); nd.push_back({}); build(0, 0, (int)tr.size());
  FILE* f = fopen(v[3], "wb"); auto enc = [](float e) { return clampf(sqrtf(std::max(e, 0.f) * .5f), 0, 1); };
  for (Mesh* m : {&A.body, &low}) { uint32_t n = (uint32_t)m->v.size(); fwrite(&n, 4, 1, f); std::vector<uint16_t> o(n); int R = m == &low ? rays * 2 / 3 : rays; for (uint32_t k = 0; k < n; k++) { if (k / 64 % parts != part) continue; auto& q = m->v[k]; bool far = len({q.p.x, 0, q.p.z}) > 104; V3 e = q.b[2] || q.c[3] == M_GLOW ? AMB * .8f : light(q.p, q.n, far ? 10 : R); o[k] = (uint16_t)((int)(enc(e.x) * 31 + .5f) << 11 | (int)(enc(e.y) * 63 + .5f) << 5 | (int)(enc(e.z) * 31 + .5f)); } fwrite(o.data(), 2, n, f); }
  const int W = LMW, H = LMH; std::vector<uint8_t> px(W * H * 3); for (int j = 0; j < H; j++) for (int i = 0; i < W; i++) { if (j % parts != part) continue; V3 e{}; for (int s = 0; s < 2; s++) { V3 p{-HX + (i + rn()) * 2 * HX / W, 0, -HZ + (j + rn()) * 2 * HZ / H}; e += light(p, {0, 1, 0}, rays * 2 / 3) * .5f; } px[(j * W + i) * 3] = (uint8_t)(enc(e.x) * 255 + .5f); px[(j * W + i) * 3 + 1] = (uint8_t)(enc(e.y) * 255 + .5f); px[(j * W + i) * 3 + 2] = (uint8_t)(enc(e.z) * 255 + .5f); }
  fwrite(px.data(), 1, px.size(), f); fclose(f); printf("arena %d: %zu + %zu vertices, %zu triangles, %zu nodes\n", id, A.body.v.size(), low.v.size(), tr.size(), nd.size()); return 0;
}
