// Procedural mesh building. Every model in the game is made here from code.
#pragma once
#include "math.h"
#include <concepts>
#include <algorithm>
#include <cstdint>
#include <vector>
enum Mat { M_CLOTH, M_SKIN, M_METAL, M_GLOW, M_MASK, M_FLOOR, M_STONE, M_HAIR, M_LENS, M_LEATHER, M_FUR, M_FACE, M_WOOD };
struct Col { float r, g, b; };
struct Vtx { V3 p, n; uint8_t c[4]; uint8_t b[4]; uint8_t w[4]; };  // c.a = material; four bones and weights. Static: b[1] = drops from above, w[1] = assembly delay
struct Ring { V3 c; float rx, rzf, rzb; int a = 0, b = 0; float w = 0; float e = 2; };
struct Chunk { V3 c; float r; int i0, n; V3 cell; };
struct Mesh {
  std::vector<Vtx> v; std::vector<uint32_t> i;
  unsigned vao = 0, vbo = 0, ibo = 0; int count = 0, bk = 0; // bk: 1 + first layer of its baked skin, 0 = plain vertex colours
  Col col{1, 1, 1}; int mat = 0, ba = 0, bb = 0; float bw = 0;
  std::vector<Chunk> ch;
  // group triangles by place so that parts out of view can be skipped
  void chunk(float S) {
    struct K { int k; uint32_t t; }; std::vector<K> o(i.size() / 3); for (uint32_t t = 0; t < o.size(); t++) { V3 p = (v[i[t * 3]].p + v[i[t * 3 + 1]].p + v[i[t * 3 + 2]].p) * (1 / 3.f); auto q = [&](float x) { return std::clamp((int)floorf(x / S) + 8, 0, 15); }; o[t] = {q(p.x) * 32 + q(p.z) * 2 + (p.y > 11), t}; }
    std::stable_sort(o.begin(), o.end(), [](const K& a, const K& b) { return a.k < b.k; }); std::vector<uint32_t> n(i.size()); ch.clear();
    for (size_t a = 0; a < o.size();) { size_t b = a; V3 lo{1e9f, 1e9f, 1e9f}, hi = lo * -1; for (; b < o.size() && o[b].k == o[a].k; b++) for (int j = 0; j < 3; j++) { uint32_t x = i[o[b].t * 3 + j]; n[b * 3 + j] = x; V3 p = v[x].p; lo = {std::min(lo.x, p.x), std::min(lo.y, p.y), std::min(lo.z, p.z)}; hi = {std::max(hi.x, p.x), std::max(hi.y, p.y), std::max(hi.z, p.z)}; } ch.push_back({(lo + hi) * .5f, len(hi - lo) * .5f + .6f, (int)a * 3, (int)(b - a) * 3, V3{((o[a].k >> 5) - 7.5f) * S, 0, (((o[a].k >> 1) & 15) - 7.5f) * S}}); a = b; }
    i.swap(n);
  }
  void paint(Col c, int m) { col = c; mat = m; }
  void bone(int a, int b = 0, float w = 0) { ba = a; bb = b; bw = w; }
  int vert(V3 p) {
    Vtx q; q.p = p; q.n = {};
    auto u = [](float f) { return (uint8_t)(clampf(f, 0, 1) * 255); };
    q.c[0] = u(col.r); q.c[1] = u(col.g); q.c[2] = u(col.b); q.c[3] = mat;
    q.b[0] = ba; q.b[1] = bb; q.b[2] = q.b[3] = 0; q.w[1] = u(bw); q.w[0] = 255 - q.w[1]; q.w[2] = q.w[3] = 0;
    v.push_back(q); return (int)v.size() - 1;
  }
  void tri(int a, int b, int c) { i.push_back(a); i.push_back(b); i.push_back(c); }
  void normals(size_t i0) {
    for (size_t k = i0; k < i.size(); k += 3) {
      V3 a = v[i[k]].p, n = cross(v[i[k + 1]].p - a, v[i[k + 2]].p - a);
      for (int j = 0; j < 3; j++) v[i[k + j]].n += n;
    }
    for (size_t k = i0; k < i.size(); k++) v[i[k]].n = norm(v[i[k]].n);
  }
  void quad(V3 a, V3 b, V3 c, V3 d) { size_t s = i.size(); int k = vert(a); vert(b); vert(c); vert(d); tri(k, k + 1, k + 2); tri(k, k + 2, k + 3); normals(s); }
  // Oriented box: centre transform and half extents, optional taper of the +Y face.
  template <class X_> requires std::same_as<X_, Xf> void box(const X_& X, V3 h, float tx = 1, float tz = 1) {
    float mn = std::min(h.x, std::min(h.y, h.z)); if (!plain && ((mat == M_STONE && mn > .03f) || (mat == M_WOOD && mn > .015f) || (mat == M_METAL && mn > .010f))) { bool st = mat == M_STONE; worn(X, h, tx, tz, st ? std::min(.034f, mn * .16f) : std::min(.018f, mn * .25f), st ? .8f : .3f); return; }
    V3 p[8];
    for (int k = 0; k < 8; k++) { float t = k & 2 ? 1.f : 0.f; p[k] = apply(X, {(k & 1 ? h.x : -h.x) * (t ? tx : 1), t ? h.y : -h.y, (k & 4 ? h.z : -h.z) * (t ? tz : 1)}); }
    quad(p[4], p[5], p[7], p[6]); quad(p[1], p[0], p[2], p[3]); quad(p[5], p[1], p[3], p[7]);
    quad(p[0], p[4], p[6], p[2]); quad(p[2], p[6], p[7], p[3]); quad(p[0], p[1], p[5], p[4]);
  }
  // Worn block: every corner chipped by its own amount, edges bevelled and softly shaded. 24 vertices, 44 triangles.
  inline static bool plain = false; // plain boxes for shadow and reflection copies
  void worn(const Xf& X, V3 h, float tx, float tz, float bev, float chip) {
    int k0 = (int)v.size(); float H[3] = {h.x, h.y, h.z}; V3 ax[3] = {norm(X.x), norm(X.y), norm(X.z)}; int id[8][3];
    for (int k = 0; k < 8; k++) { float s[3] = {k & 1 ? 1.f : -1.f, k & 2 ? 1.f : -1.f, k & 4 ? 1.f : -1.f}; V3 q = apply(X, {s[0] * h.x, s[1] * h.y, s[2] * h.z}); float r = sinf(q.x * 12.99f + q.y * 78.23f + q.z * 37.71f) * 43758.5f; r -= floorf(r); float b = bev * (1 + chip * r * r * 2.2f);
      for (int a = 0; a < 3; a++) { float c[3]; for (int j = 0; j < 3; j++) c[j] = s[j] * (j == a ? H[j] - (chip > 0 ? b * .10f : 0) : H[j] - std::min(b, H[j] * .45f)); if (s[1] > 0) { c[0] *= tx; c[2] *= tz; } id[k][a] = vert(apply(X, {c[0], c[1], c[2]})); V3 n = ax[a] * s[a]; for (int j = 0; j < 3; j++) if (j != a) n += ax[j] * (s[j] * .30f); v.back().n = norm(n); } }
    V3 C = apply(X, {0, 0, 0}); auto T3 = [&](int a, int b, int c) { V3 p = v[a].p, n = cross(v[b].p - p, v[c].p - p); if (dot(n, p + v[b].p + v[c].p - C * 3) < 0) std::swap(b, c); tri(a, b, c); }; auto Q4 = [&](int a, int b, int c, int d) { T3(a, b, c); T3(a, c, d); };
    for (int a = 0; a < 3; a++) { int u = 1 << ((a + 1) % 3), w = 1 << ((a + 2) % 3), A = 1 << a; for (int s : {0, A}) { int q0 = id[s][a], q1 = id[s | u][a], q2 = id[s | u | w][a], q3 = id[s | w][a]; V3 A0 = v[q0].p, A1 = v[q1].p, A2 = v[q2].p, A3 = v[q3].p; int nu = std::min(24, (int)(len(A1 - A0) / 2.3f) + 1), nv = std::min(24, (int)(len(A3 - A0) / 2.3f) + 1);
        if (mat != M_STONE || nu * nv < 3 || fabsf(C.x) > 46 || fabsf(C.z) > 58) { Q4(q0, q1, q2, q3); continue; } // big faces are split so that baked light can vary across them
        V3 fn = norm(cross(A1 - A0, A3 - A0)); if (dot(fn, A0 - C) < 0) fn = fn * -1; std::vector<int> g((nu + 1) * (nv + 1)); for (int y = 0; y <= nv; y++) for (int x = 0; x <= nu; x++) { bool cx = x == 0 || x == nu, cy = y == 0 || y == nv; if (cx && cy) { g[y * (nu + 1) + x] = y ? (x ? q2 : q3) : (x ? q1 : q0); continue; } float fx = x / (float)nu, fy = y / (float)nv; V3 p = mix(mix(A0, A1, fx), mix(A3, A2, fx), fy); int k = vert(p); v[k].n = fn; g[y * (nu + 1) + x] = k; }
        for (int y = 0; y < nv; y++) for (int x = 0; x < nu; x++) { int k = y * (nu + 1) + x; Q4(g[k], g[k + 1], g[k + nu + 2], g[k + nu + 1]); } } int b = (a + 1) % 3, c = (a + 2) % 3; for (int e : {0, u, w, u | w}) Q4(id[e][b], id[e | A][b], id[e | A][c], id[e][c]); }
    for (int k = 0; k < 8; k++) T3(id[k][0], id[k][1], id[k][2]); (void)k0;
  }
  void box(V3 c, V3 h, float tx = 1, float tz = 1) { box(trans(c), h, tx, tz); }
  // Vertical-ish loft through superellipse rings, listed bottom to top.
  void loft(const std::vector<Ring>& R, int seg = 16, bool caps = true) {
    size_t s = i.size(); int k0 = (int)v.size(), n = (int)R.size();
    for (auto& r : R) {
      bone(r.a, r.b, r.w);
      for (int j = 0; j < seg; j++) {
        float a = j * 2 * PI / seg, c = cosf(a), z = sinf(a), e = 2 / r.e;
        vert(r.c + V3{copysignf(powf(fabsf(c), e), c) * r.rx, 0, copysignf(powf(fabsf(z), e), z) * (z > 0 ? r.rzf : r.rzb)});
      }
    }
    for (int q = 0; q + 1 < n; q++) for (int j = 0; j < seg; j++) {
      int a = k0 + q * seg + j, b = k0 + q * seg + (j + 1) % seg;
      tri(a, a + seg, b); tri(b, a + seg, b + seg);
    }
    if (caps) {
      bone(R[0].a, R[0].b, R[0].w); int c = vert(R[0].c); for (int j = 0; j < seg; j++) tri(c, k0 + j, k0 + (j + 1) % seg);
      auto& L = R[n - 1]; bone(L.a, L.b, L.w); c = vert(L.c); int o = k0 + (n - 1) * seg; for (int j = 0; j < seg; j++) tri(c, o + (j + 1) % seg, o + j);
    }
    normals(s);
  }
  // Tube along an arbitrary path (strands, hafts, trims).
  void tube(const std::vector<V3>& P, const std::vector<float>& r, int seg = 6, float flat = 1, V3 hint = {0, 0, 1}) {
    size_t s = i.size(); int k0 = (int)v.size(), n = (int)P.size();
    for (int q = 0; q < n; q++) {
      V3 d = norm(P[std::min(q + 1, n - 1)] - P[std::max(q - 1, 0)]), x = norm(cross(hint, d)), y = cross(d, x);
      for (int j = 0; j < seg; j++) { float a = j * 2 * PI / seg; vert(P[q] + x * (cosf(a) * r[q]) + y * (sinf(a) * r[q] * flat)); }
    }
    for (int q = 0; q + 1 < n; q++) for (int j = 0; j < seg; j++) { int a = k0 + q * seg + j, b = k0 + q * seg + (j + 1) % seg; tri(a, b, a + seg); tri(b, b + seg, a + seg); }
    int c = vert(P[0]); for (int j = 0; j < seg; j++) tri(c, k0 + (j + 1) % seg, k0 + j);
    c = vert(P[n - 1]); int o = k0 + (n - 1) * seg; for (int j = 0; j < seg; j++) tri(c, o + j, o + (j + 1) % seg);
    normals(s);
  }
  void ball(V3 c, V3 r, int seg = 12, int rows = 7) {
    std::vector<Ring> R; int a = ba, b = bb; float w = bw;
    for (int q = 0; q <= rows; q++) { float t = -PI / 2 + PI * q / rows, k = std::max(cosf(t), .02f); R.push_back({c + V3{0, sinf(t) * r.y, 0}, r.x * k, r.z * k, r.z * k, a, b, w}); }
    loft(R, seg); bone(a, b, w);
  }
  // Blade: polygon in the YZ plane with a bevelled edge.
  void blade(V3 o, const std::vector<V3>& P, float th) {
    size_t s = i.size(); V3 c{}; for (auto& p : P) c += p * (1.f / P.size());
    int n = (int)P.size();
    for (int side = -1; side <= 1; side += 2) for (int j = 0; j < n; j++) {
      V3 a = P[j], b = P[(j + 1) % n], ai = c + (a - c) * .72f, bi = c + (b - c) * .72f; V3 t{th * side, 0, 0};
      auto q = [&](V3 A, V3 B, V3 C) { V3 nn = cross(B - A, C - A); int x = vert(o + A), y = vert(o + B), z = vert(o + C); if (nn.x * side > 0) tri(x, y, z); else tri(x, z, y); };
      q(c + t, ai + t, bi + t); q(ai + t, a, b); q(ai + t, b, bi + t);
    }
    normals(s);
  }
};
