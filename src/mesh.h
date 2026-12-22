// Procedural mesh building. Every model in the game is made here from code.
#pragma once
#include "math.h"
#include <concepts>
#include <cstdint>
#include <vector>
enum Mat { M_CLOTH, M_SKIN, M_METAL, M_GLOW, M_MASK, M_FLOOR, M_STONE, M_HAIR, M_LENS, M_LEATHER, M_FUR };
struct Col { float r, g, b; };
struct Vtx { V3 p, n; uint8_t c[4]; uint8_t b[4]; uint8_t w[4]; };  // c.a = material; four bones and weights. Static: b[1] = drops from above, w[1] = assembly delay
struct Ring { V3 c; float rx, rzf, rzb; int a = 0, b = 0; float w = 0; float e = 2; };
struct Mesh {
  std::vector<Vtx> v; std::vector<uint32_t> i;
  unsigned vao = 0, vbo = 0, ibo = 0; int count = 0;
  Col col{1, 1, 1}; int mat = 0, ba = 0, bb = 0; float bw = 0;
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
    V3 p[8];
    for (int k = 0; k < 8; k++) { float t = k & 2 ? 1.f : 0.f; p[k] = apply(X, {(k & 1 ? h.x : -h.x) * (t ? tx : 1), t ? h.y : -h.y, (k & 4 ? h.z : -h.z) * (t ? tz : 1)}); }
    quad(p[4], p[5], p[7], p[6]); quad(p[1], p[0], p[2], p[3]); quad(p[5], p[1], p[3], p[7]);
    quad(p[0], p[4], p[6], p[2]); quad(p[2], p[6], p[7], p[3]); quad(p[0], p[1], p[5], p[4]);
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
