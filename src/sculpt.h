// Smooth distance-field sculpting: primitives and a surface-nets mesher.
#pragma once
#include "anim.h"
#include "mesh.h"
namespace sc {
inline float LOD = 1; // mesh coarseness
inline float smin(float a, float b, float k) { float h = std::max(k - fabsf(a - b), 0.f) / k; return std::min(a, b) - h * h * k * .25f; }
inline float smax(float a, float b, float k) { return -smin(-a, -b, k); }
inline float ell(V3 p, V3 c, V3 r) { p = p - c; V3 q{p.x / r.x, p.y / r.y, p.z / r.z}, w{q.x / r.x, q.y / r.y, q.z / r.z}; float a = len(q), b = len(w); return b < 1e-5f ? -std::min(r.x, std::min(r.y, r.z)) : a * (a - 1) / b; }
inline float cone(V3 p, V3 a, V3 b, float ra, float rb) { V3 d = b - a; float t = clampf(dot(p - a, d) / dot(d, d), 0, 1); return len(p - a - d * t) - mix(ra, rb, t); }
inline float rbox(V3 p, V3 c, V3 h, float r) { p = p - c; V3 q{fabsf(p.x) - h.x + r, fabsf(p.y) - h.y + r, fabsf(p.z) - h.z + r}; V3 o{std::max(q.x, 0.f), std::max(q.y, 0.f), std::max(q.z, 0.f)}; return len(o) + std::min(std::max(q.x, std::max(q.y, q.z)), 0.f) - r; }
inline float hash1(int n) { unsigned u = n * 374761393u; u = (u ^ (u >> 13)) * 1274126177u; return ((u ^ (u >> 16)) & 0xffff) / 65535.f; }
inline Col mulc(Col c, float k) { return {c.r * k, c.g * k, c.b * k}; }
inline Col mixc(Col a, Col b, float t) { return {mix(a.r, b.r, t), mix(a.g, b.g, t), mix(a.b, b.b, t)}; }
inline float ss(float a, float b, float x) { return smooth((x - a) / (b - a)); }

// shade(p, n, ao) sets paint and bones for one vertex and may move it
template <class F, class S> void nets(Mesh& m, V3 lo, V3 hi, float h, F f, S shade, float aoR = .012f) {
  h *= LOD; int nx = (int)((hi.x - lo.x) / h) + 2, ny = (int)((hi.y - lo.y) / h) + 2, nz = (int)((hi.z - lo.z) / h) + 2;
  std::vector<float> d(nx * ny * nz); std::vector<int> id(nx * ny * nz, -1); auto at = [&](int x, int y, int z) { return x + nx * (y + ny * z); };
  const int B = 4; float far = h * B * .87f * 1.7f + .008f; // blocks well away from the surface are filled from one sample
  for (int z = 0; z < nz; z += B) for (int y = 0; y < ny; y += B) for (int x = 0; x < nx; x += B) { float c = f(lo + V3{(x + 1.5f) * h, (y + 1.5f) * h, (z + 1.5f) * h}); bool skip = fabsf(c) > far; for (int k = z; k < std::min(z + B, nz); k++) for (int j = y; j < std::min(y + B, ny); j++) for (int i = x; i < std::min(x + B, nx); i++) d[at(i, j, k)] = skip ? c : f(lo + V3{i * h, j * h, k * h}); }
  auto grad = [&](V3 p) { float e = h * .5f; return norm({f(p + V3{e, 0, 0}) - f(p - V3{e, 0, 0}), f(p + V3{0, e, 0}) - f(p - V3{0, e, 0}), f(p + V3{0, 0, e}) - f(p - V3{0, 0, e})}); };
  std::vector<V3> N; int k0 = (int)m.v.size();
  for (int z = 0; z + 1 < nz; z++) for (int y = 0; y + 1 < ny; y++) for (int x = 0; x + 1 < nx; x++) {
    float c[8]; int in = 0; for (int k = 0; k < 8; k++) { c[k] = d[at(x + (k & 1), y + (k >> 1 & 1), z + (k >> 2))]; in += c[k] < 0; } if (!in || in == 8) continue;
    V3 s{}; int n = 0; for (int a = 0; a < 8; a++) for (int b : {1, 2, 4}) if (!(a & b) && (c[a] < 0) != (c[a | b] < 0)) { float t = c[a] / (c[a] - c[a | b]); V3 p{(float)(a & 1), (float)(a >> 1 & 1), (float)(a >> 2)}; (b == 1 ? p.x : b == 2 ? p.y : p.z) = t; s += p; n++; }
    V3 p = lo + (V3{(float)x, (float)y, (float)z} + s * (1.f / n)) * h, g = grad(p); p += g * -clampf(f(p), -h * .5f, h * .5f); g = grad(p);
    float ao = 1; for (int k = 1; k <= 4; k++) ao -= std::max(0.f, aoR * k - f(p + g * (aoR * k))) / (aoR * k) * .30f; shade(p, g, clampf(ao, .25f, 1)); id[at(x, y, z)] = m.vert(p); N.push_back(g);
  }
  for (int z = 1; z + 1 < nz; z++) for (int y = 1; y + 1 < ny; y++) for (int x = 1; x + 1 < nx; x++) for (int a = 0; a < 3; a++) {
    int o[3][3] = {{1, 0, 0}, {0, 1, 0}, {0, 0, 1}}; bool s0 = d[at(x, y, z)] < 0, s1 = d[at(x + o[a][0], y + o[a][1], z + o[a][2])] < 0; if (s0 == s1) continue;
    int* u = o[(a + 1) % 3]; int* v = o[(a + 2) % 3]; int q[4] = {id[at(x, y, z)], id[at(x - u[0], y - u[1], z - u[2])], id[at(x - u[0] - v[0], y - u[1] - v[1], z - u[2] - v[2])], id[at(x - v[0], y - v[1], z - v[2])]};
    if (q[0] < 0 || q[1] < 0 || q[2] < 0 || q[3] < 0) continue; if (!s0) std::swap(q[1], q[3]); m.tri(q[0], q[1], q[2]); m.tri(q[0], q[2], q[3]);
  }
  for (size_t k = 0; k < N.size(); k++) m.v[k0 + k].n = N[k];
}
}
