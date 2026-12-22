// Viking, sculpted from smooth distance fields and meshed at start-up (surface nets).
// The jacket is sculpted with the arms held out, then folded down to the shared bind pose.
#pragma once
#include "anim.h"
#include "mesh.h"
namespace hero {
inline float LOD = 1; inline int noShades = 0; // mesh coarseness; index count before the glasses
inline float smin(float a, float b, float k) { float h = std::max(k - fabsf(a - b), 0.f) / k; return std::min(a, b) - h * h * k * .25f; }
inline float smax(float a, float b, float k) { return -smin(-a, -b, k); }
inline float ell(V3 p, V3 c, V3 r) { p = p - c; V3 q{p.x / r.x, p.y / r.y, p.z / r.z}, w{q.x / r.x, q.y / r.y, q.z / r.z}; float a = len(q), b = len(w); return b < 1e-5f ? -std::min(r.x, std::min(r.y, r.z)) : a * (a - 1) / b; }
inline float cone(V3 p, V3 a, V3 b, float ra, float rb) { V3 d = b - a; float t = clampf(dot(p - a, d) / dot(d, d), 0, 1); return len(p - a - d * t) - mix(ra, rb, t); }
inline float rbox(V3 p, V3 c, V3 h, float r) { p = p - c; V3 q{fabsf(p.x) - h.x + r, fabsf(p.y) - h.y + r, fabsf(p.z) - h.z + r}; V3 o{std::max(q.x, 0.f), std::max(q.y, 0.f), std::max(q.z, 0.f)}; return len(o) + std::min(std::max(q.x, std::max(q.y, q.z)), 0.f) - r; }
inline float hash1(int n) { unsigned u = n * 374761393u; u = (u ^ (u >> 13)) * 1274126177u; return ((u ^ (u >> 16)) & 0xffff) / 65535.f; }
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
// ---- jacket ----
static const float TH = 48 * D2R; static const V3 SH{.232f, 1.51f, 0}, AD{.7431f, -.6691f, 0};
inline float armD(V3 q) { float t = dot(q - SH, AD); V3 off = q - SH - AD * t; float ang = atan2f(off.z, off.x * .669f + off.y * .743f); V3 el = SH + AD * .29f, wr = SH + AD * .56f; float d = smin(cone(q, SH, el, .072f, .058f), cone(q, el, wr, .058f, .049f), .03f);
  d += .0042f * expf(-powf((t - .285f) / .075f, 2)) * sinf(t * 120 + ang * 2.2f) + .0022f * expf(-powf((t - .10f) / .08f, 2)) * sinf(t * 80 - ang * 3) + .0022f * expf(-powf((t - .49f) / .05f, 2)) * sinf(t * 150 + ang * 1.5f); return smax(d, t - .553f, .006f); }
inline float torsoD(V3 p) {
  V3 q{fabsf(p.x), p.y, p.z}; float d = ell(q, {0, 1.35f, -.004f}, {.186f, .21f, .128f});
  d = smin(d, ell(q, {.080f, 1.425f, .045f}, {.105f, .080f, .082f}), .05f); d = smin(d, ell(q, {.095f, 1.42f, -.055f}, {.105f, .13f, .070f}), .06f);
  d = smin(d, cone(q, {.05f, 1.525f, -.012f}, {.226f, 1.510f, -.004f}, .056f, .070f), .06f); d = smin(d, cone(q, {.035f, 1.592f, -.022f}, {.15f, 1.552f, -.016f}, .032f, .036f), .05f);
  d = smin(d, ell(q, {0, 1.10f, 0}, {.158f, .17f, .110f}), .09f);
  float t = clampf((1.10f - p.y) / .35f, 0, 1), rx = mix(.160f, .212f, t), rz = p.z > 0 ? mix(.112f, .160f, t) : mix(.112f, .182f, t); float sk = (sqrtf(q.x * q.x / (rx * rx) + p.z * p.z / (rz * rz)) - 1) * std::min(rx, rz) + .0025f * t * sinf(atan2f(p.z, p.x) * 9);
  sk = smax(sk, .745f - p.y, .008f); sk = smax(sk, p.y - 1.16f, .02f); d = smin(d, sk, .05f);
  if (p.y < 1.09f) d = smax(d, -std::max((q.x - (1.085f - p.y) * .36f) * .93f, .035f - p.z), .010f);
  if (p.z > 0) d += .0030f * expf(-powf((p.y - 1.13f) / .075f, 2)) * sinf(p.y * 95 + q.x * 60) * ss(.01f, .06f, q.x);
  else d += .0026f * expf(-powf((p.y - 1.16f) / .08f, 2)) * sinf(p.y * 90 - q.x * 22);
  return d;
}
inline float frontZ(float x, float y) { float z = .26f; for (int k = 0; k < 40; k++) { float d = torsoD({x, y, z}); if (d < .0004f) break; z -= d * .8f; if (z < -.1f) break; } return z; }
inline float backZ(float x, float y) { float z = -.28f; for (int k = 0; k < 40; k++) { float d = torsoD({x, y, z}); if (d < .0004f) break; z += d * .8f; } return z; }
inline void torsoBone(Mesh& m, V3 p) {
  float y = p.y; if (y > 1.36f) m.bone(CHEST); else if (y > 1.22f) m.bone(SPINE, CHEST, (y - 1.22f) / .14f); else if (y > 1.14f) m.bone(SPINE); else if (y > 1.03f) m.bone(HIPS, SPINE, (y - 1.03f) / .11f);
  else { float d = clampf((1.03f - y) / .20f, 0, 1); if (p.z < -.02f) m.bone(HIPS, TAIL, d * clampf((-.02f - p.z) / .05f, 0, 1)); else m.bone(HIPS, p.x > 0 ? LT : RT, d * .95f * clampf((p.z + .02f) / .03f, 0, 1) * clampf(fabsf(p.x) * 24, 0, 1)); }
}
static const Col SUIT{.098f, .102f, .112f}, SUITHI{.135f, .140f, .152f}, SHIRT{.030f, .031f, .036f}, SKIN{.695f, .470f, .365f}, HAIR{.105f, .078f, .062f}, GLD{1.f, .74f, .30f};
inline Col mulc(Col c, float k) { return {c.r * k, c.g * k, c.b * k}; }
inline Col mixc(Col a, Col b, float t) { return {mix(a.r, b.r, t), mix(a.g, b.g, t), mix(a.b, b.b, t)}; }
inline void jacket(Mesh& m) {
  size_t v0 = m.v.size(); std::vector<float> aw; std::vector<float> sd; // arm weight and side per vertex
  auto f = [](V3 p) { V3 q{fabsf(p.x), p.y, p.z}; return smin(torsoD(p), armD(q), .045f); };
  nets(m, {-.70f, .73f, -.21f}, {.70f, 1.66f, .21f}, .0085f, f, [&](V3& p, V3& n, float ao) {
    V3 q{fabsf(p.x), p.y, p.z}; float t = dot(q - SH, AD), da = armD(q), dt = torsoD(p); float w = ss(-.03f, .085f, t) * ss(.035f, -.015f, da - dt); m.paint(mulc(SUIT, .35f + .65f * ao), M_CLOTH);
    if (p.y < 1.07f && p.z < .05f && p.z > .02f && fabsf(n.z) > .8f && q.x < .13f) m.paint({.03f, .03f, .034f}, M_CLOTH);
    if (w > .002f) { int A = p.x > 0 ? LA : RA; if (t > .20f) m.bone(A, A + 1, ss(.235f, .345f, t)); else m.bone(CHEST, A, w); } else torsoBone(m, p); aw.push_back(w); sd.push_back(p.x > 0 ? 1.f : -1.f); }, .016f);
  for (size_t k = 0; k < aw.size(); k++) if (aw[k] > 0) { auto& v = m.v[v0 + k]; float s = sd[k], c = cosf(TH), n = -sinf(TH) * s; V3 S{SH.x * s, SH.y, 0}, d = v.p - S; V3 r{d.x * c - d.y * n, d.x * n + d.y * c, d.z}; v.p = mix(v.p, S + r, aw[k]); V3 g = v.n; v.n = norm(mix(g, V3{g.x * c - g.y * n, g.x * n + g.y * c, g.z}, aw[k])); }
}
// cloth panel laid on the chest: x = X(u, y), lifted by off, with a turned edge at u = 1
template <class X> void panel(Mesh& m, float s, X xf, float y0, float y1, float off, float puff, int ny = 40) {
  size_t i0 = m.i.size(); int nu = 9, k0 = (int)m.v.size(); for (int j = 0; j <= ny; j++) { float y = mix(y0, y1, j / (float)ny); for (int k = 0; k <= nu; k++) { float u = std::min(k / (nu - 1.f), 1.f), x = xf(u, y); float z = frontZ(x * s, y) + (k == nu ? -.004f : off + puff * sinf(u * PI)); torsoBone(m, {x * s, y, z}); m.vert({x * s, y, z}); } }
  for (int j = 0; j < ny; j++) for (int k = 0; k < nu; k++) { int a = k0 + j * (nu + 1) + k, b = a + nu + 1; if (s > 0) { m.tri(a, a + 1, b); m.tri(a + 1, b + 1, b); } else { m.tri(a, b, a + 1); m.tri(a + 1, b, b + 1); } } m.normals(i0);
}
inline void dress(Mesh& m) {
  auto vee = [](float y) { return y < 1.12f ? 0.f : .082f * powf(clampf((y - 1.12f) / .43f, 0, 1), .85f); };
  auto edge = [&](float y) { float t = (y - 1.12f) / .33f; float w = .088f * powf(clampf(t, 0, 1), .72f); if (y > 1.452f) w = y < 1.468f ? .058f : mix(.074f, .030f, clampf((y - 1.468f) / .10f, 0, 1)); return vee(y) + w; };
  for (float s : {-1.f, 1.f}) { m.paint(SHIRT, M_CLOTH); panel(m, s, [&](float u, float y) { return u * (vee(y) + .012f); }, 1.12f, 1.565f, .003f, 0); m.paint(SUITHI, M_CLOTH); panel(m, s, [&](float u, float y) { return mix(vee(y), edge(y), u); }, 1.122f, 1.572f, .0095f, .004f, 64);
    auto wrap = [&](float a0, float a1, int n, auto row) { size_t i0 = m.i.size(); int k0 = (int)m.v.size(); for (int j = 0; j <= n; j++) { float a = mix(a0, a1, j / (float)n); row(j / (float)n, cosf(a), sinf(a)); } for (int j = 0; j < n; j++) for (int q = 0; q < 2; q++) { int A = k0 + j * 3 + q; if (s > 0) { m.tri(A, A + 3, A + 1); m.tri(A + 1, A + 3, A + 4); } else { m.tri(A, A + 1, A + 3); m.tri(A + 1, A + 4, A + 3); } } m.normals(i0); };
    // shirt collar: a stand round the neck and a pointed leaf
    m.paint({.050f, .052f, .060f}, M_CLOTH); wrap(PI * .5f, -PI * .53f, 34, [&](float u, float c, float z) { V3 top{s * c * .076f, 1.628f - .044f * powf(clampf((z - .2f) / .8f, 0, 1), 1.2f), z * .078f - .014f}; float lf = powf(clampf(1 - fabsf(u - .13f) / .20f, 0, 1), 1.1f); V3 bot{s * (c * .098f + .006f + .012f * lf), 1.560f - .012f * ss(0, .4f, z) - .085f * lf, z * .100f - .010f + .020f * lf}; if (z > .2f) bot.z = std::max(bot.z, frontZ(bot.x, bot.y) + .010f); m.bone(CHEST, HEAD, .25f); m.vert(top); m.bone(CHEST); m.vert(mix(top, bot, .45f) + V3{s * c * .006f, 0, z * .006f}); m.vert(bot); });
    // jacket collar: rolls over behind the neck and meets the lapels in front
    m.paint(SUITHI, M_CLOTH); wrap(PI * .20f, -PI * .53f, 26, [&](float u, float c, float z) { float k = ss(0, .35f, u); V3 top{s * c * .092f, mix(1.578f, 1.606f, k), z * .099f - .012f}, bot{s * (c * .136f), mix(1.545f, 1.532f, k), z * .122f - .010f}; if (z < 0) bot.z = std::min(bot.z, backZ(bot.x, bot.y) - .004f); m.bone(CHEST); m.vert(top); m.vert(mix(top, bot, .35f) + V3{s * c * .010f, .010f, z * .010f}); m.vert(bot); });
    // cuff buttons
    
    m.bone(s > 0 ? LF : RF); m.paint(GLD, M_METAL); for (int q = 0; q < 3; q++) m.ball({s * .283f, .985f + q * .019f, -.012f}, {.0042f, .0055f, .0055f}, 8, 4); m.paint(SHIRT, M_CLOTH); m.loft({{{s * .232f, .944f, 0}, .043f, .045f, .043f, s > 0 ? LF : RF}, {{s * .232f, .975f, 0}, .043f, .045f, .043f, s > 0 ? LF : RF}}, 20, false); }
  m.paint({.10f, .105f, .12f}, M_METAL); for (float y : {1.225f, 1.315f, 1.405f, 1.495f}) { torsoBone(m, {0, y, .1f}); m.ball({0, y, frontZ(0, y) + .006f}, {.0066f, .0066f, .0036f}, 12, 5); }
  m.bone(HIPS, SPINE, .6f); m.paint(GLD, M_METAL); m.ball({.010f, 1.106f, frontZ(.01f, 1.106f) + .006f}, {.0125f, .0125f, .0055f}, 14, 5);
  m.bone(CHEST); m.paint(SUITHI, M_CLOTH); { float x = .128f, y = 1.352f; m.box(trans({x, y, frontZ(x, y)}) * euler(-2, 32, 7), {.042f, .0085f, .007f}, 1, .7f); }
  m.paint(GLD, M_METAL); for (int k = 0; k < 6; k++) { float x = .104f + (k % 3) * .0175f, y = 1.408f + (k / 3) * .0175f; m.box(trans({x, y, frontZ(x, y) + .0155f}) * euler(-6, 24, 0), {.0064f, .0064f, .0035f}, .82f, 1); }
  m.paint({1.f, .66f, .20f}, M_GLOW); for (int k = 0; k < 6; k++) { float x = -.058f + (k % 3) * .058f, y = 1.355f + (k / 3) * .058f; m.box(trans({x, y, backZ(x, y) - .001f}) * euler(0, x * 160, 0), {.0205f, .0205f, .004f}, .92f, 1); }
}
// tube through a smooth curve
inline void stube(Mesh& m, const std::vector<V3>& P, const std::vector<float>& r, int seg, float flat, V3 hint) { std::vector<V3> Q; std::vector<float> q; int n = (int)P.size(); for (int i = 0; i + 1 < n; i++) for (int k = 0; k < 5; k++) { float u = k / 5.f; V3 a = P[std::max(i - 1, 0)], b = P[i], c = P[i + 1], d = P[std::min(i + 2, n - 1)]; Q.push_back(b * (1.f + u * u * (-2.5f + 1.5f * u)) + a * (u * (-.5f + u * (1 - .5f * u))) + c * (u * (.5f + u * (2 - 1.5f * u))) + d * (u * u * (-.5f + .5f * u))); q.push_back(mix(r[i], r[i + 1], u)); } Q.push_back(P[n - 1]); q.push_back(r[n - 1]); m.tube(Q, q, seg, flat, hint); }
// ---- head ----
inline float jawLine(float z) { return z > -.014f ? mix(1.7040f, 1.6570f, clampf((z + .014f) / .080f, 0, 1)) : z > -.040f ? 1.7040f + (-.014f - z) * .9f : 1.7274f - (-.040f - z) * 9.f; }
inline float skull(V3 q) { // cranium, lean mid-face, squared mandible, then a clean cut along the lower edge of the jaw
  float d = ell(q, {0, 1.842f, -.016f}, {.0830f, .0980f, .1020f}); d = smin(d, ell(q, {0, 1.758f, .010f}, {.0755f, .0860f, .0800f}), .045f);
  d = smin(d, cone(q, {.0560f, 1.7220f, -.0120f}, {.0240f, 1.6770f, .0600f}, .0165f, .0180f), .038f); d = smin(d, cone(q, {.0560f, 1.7220f, -.0120f}, {.0620f, 1.7800f, -.0100f}, .0155f, .0150f), .038f);
  d = smin(d, ell(q, {0, 1.6750f, .0600f}, {.0340f, .0230f, .0300f}), .024f); return smax(d, (jawLine(q.z) - q.y) * .86f, .009f);
}
inline float faceD(V3 p) {
  V3 q{fabsf(p.x), p.y, p.z}; float d = skull(q);
  d = smin(d, ell(q, {.0520f, 1.7740f, .0410f}, {.0220f, .0170f, .0290f}), .042f);
  d = smin(d, cone(q, {.008f, 1.829f, .088f}, {.060f, 1.832f, .062f}, .0095f, .0090f), .020f); d = smax(d, -ell(q, {.036f, 1.808f, .103f}, {.018f, .010f, .016f}), .016f);
  d = smin(d, ell(q, {0, 1.728f, .072f}, {.040f, .027f, .025f}), .026f); d = smax(d, -cone(q, {.029f, 1.760f, .0985f}, {.046f, 1.722f, .0830f}, .0024f, .0014f), .012f);
  d = smin(d, cone(q, {0, 1.824f, .087f}, {0, 1.780f, .107f}, .0090f, .0125f), .016f); d = smin(d, ell(q, {0, 1.7710f, .1100f}, {.0160f, .0130f, .0130f}), .009f); d = smin(d, ell(q, {.0165f, 1.7665f, .0980f}, {.0095f, .0095f, .0120f}), .008f); d = smax(d, -ell(q, {.0088f, 1.7560f, .1045f}, {.0050f, .0046f, .0075f}), .004f);
  d = smin(d, cone(q, {.004f, 1.7310f, .0965f}, {.0325f, 1.7240f, .0820f}, .0058f, .0026f), .006f); d = smin(d, cone(q, {0, 1.7160f, .0935f}, {.0280f, 1.7200f, .0830f}, .0080f, .0036f), .006f); d = smax(d, -cone(q, {0, 1.7243f, .1052f}, {.0345f, 1.7225f, .0868f}, .0024f, .0016f), .005f);
  V3 e = q - V3{.0905f, 1.786f, -.012f}; e = {e.x * .90f + e.z * .44f, e.y * .985f - e.z * .17f, -e.x * .44f + e.z * .90f}; float ear = ell(e, {}, {.0090f, .0370f, .0225f}); ear = smin(ear, ell(e, {-.001f, -.030f, .007f}, {.0075f, .012f, .011f}), .008f); ear = smax(ear, -ell(e, {.0090f, .005f, .001f}, {.0070f, .0250f, .0140f}), .005f); ear = smin(ear, cone(e, {.001f, .016f, -.004f}, {.0015f, -.008f, -.008f}, .0032f, .0036f), .004f); ear = smin(ear, ell(e, {.0035f, -.004f, .014f}, {.0050f, .008f, .005f}), .005f); d = smin(d, ear, .010f);
  float nk = cone(q, {0, 1.50f, -.018f}, {0, 1.70f, -.030f}, .0740f, .0615f); nk = smin(nk, cone(q, {0, 1.66f, -.034f}, {0, 1.80f, -.046f}, .0600f, .0560f), .03f); nk = smin(nk, cone(q, {.018f, 1.53f, .040f}, {.050f, 1.70f, -.030f}, .0130f, .0140f), .022f); return smin(d, nk, mix(.010f, .045f, ss(-.020f, -.060f, q.z)));
}
inline float hairLine(V3 q) { return 1.9060f - .006f * ss(.0f, .045f, q.x) - .026f * ss(.045f, .078f, q.x) - .40f * std::max(0.f, .046f - q.z); }
inline float hairD(V3 p) { // short, wet-look curls combed straight back, close to the skull
  V3 q{fabsf(p.x), p.y, p.z}; float line = hairLine(q), lift = ss(0, .050f, p.y - line); float d = ell(q, {0, 1.846f, -.018f}, {.0850f, .1000f, .1050f}) - .0055f * lift;
  float u = atan2f(p.x, std::max(p.y - 1.845f, .004f)), wig = 1.2f * sinf(p.z * 105 + u * 6) + .6f * sinf(p.z * 210 - u * 9); d += .0034f * (fabsf(sinf(u * 13 + .45f * wig)) - .5f) * lift + .0010f * sinf(u * 52 + 2 * wig);
  return smax(d, (line - p.y) * .85f, .005f);
}
inline float beardD(V3 p) { // full, rounded chin beard
  V3 q{fabsf(p.x), p.y, p.z}; float a = atan2f(p.x, p.z - .045f); float w = .0032f * (fabsf(sinf(a * 7 + 1.5f * sinf(p.y * 62 + a * 2) + p.y * 22)) - .5f) + .0014f * sinf(a * 27 + p.y * 120 + 2 * sinf(p.y * 90));
  float d = ell(q, {0, 1.655f, .060f}, {.0520f, .0370f, .0480f}); d = smin(d, ell(q, {0, 1.612f, .078f}, {.0440f, .0480f, .0370f}), .025f); d = smin(d, cone(q, {0, 1.6780f, .0880f}, {0, 1.7020f, .0930f}, .0150f, .0040f), .016f); return d + w * ss(1.706f, 1.680f, p.y);
}
// ---- the parts below are drawn without an ink line: wire frames and loose hair ----
inline void shades(Mesh& m) {
  auto zc = [](float x) { return .1165f - 3.6f * x * x; }; const float CX = .0450f;
  for (float s : {-1.f, 1.f}) { const int n = 40; V3 P[n]; for (int k = 0; k < n; k++) { float a = k * 2 * PI / n, c = cosf(a), t = sinf(a), e = .50f; float x = CX + copysignf(powf(fabsf(c), e), c) * .0335f, y = 1.8030f + copysignf(powf(fabsf(t), e), t) * .0220f; if (t < 0) x += (x - CX) * -.09f; y += (x - CX) * .05f; P[k] = {s * x, y, zc(x) + (y - 1.80f) * .08f}; }
    m.paint({.01f, .02f, .018f}, M_LENS); size_t i0 = m.i.size(); int k0 = (int)m.v.size(); m.vert({s * CX, 1.8030f, zc(CX) + .0028f}); for (int r = 1; r <= 3; r++) for (int k = 0; k < n; k++) { V3 q = mix(V3{s * CX, 1.8030f, 0}, P[k], r / 3.f); q.z = zc(fabsf(q.x)) + (q.y - 1.80f) * .08f + .0028f * (1 - r * r / 9.f); m.vert(q); }
    for (int r = 0; r < 3; r++) for (int k = 0; k < n; k++) { int a = r ? k0 + 1 + (r - 1) * n + k : k0, b = r ? k0 + 1 + (r - 1) * n + (k + 1) % n : k0, c = k0 + 1 + r * n + k, d = k0 + 1 + r * n + (k + 1) % n; if (s > 0) { m.tri(a, c, d); if (r) m.tri(a, d, b); } else { m.tri(a, d, c); if (r) m.tri(a, b, d); } } m.normals(i0);
    m.paint(GLD, M_METAL); std::vector<V3> R(P, P + n); R.push_back(P[0]); R.push_back(P[1]); m.tube(R, std::vector<float>(R.size(), .00125f), 7, 1.3f, {0, 0, 1});
    m.box(trans({s * .0815f, 1.8150f, .0905f}) * euler(0, s * 50, 0), {.0060f, .0032f, .0014f}); stube(m, {{s * .0850f, 1.8150f, .0860f}, {s * .0935f, 1.8140f, .0500f}, {s * .0965f, 1.8110f, -.0040f}, {s * .0950f, 1.7980f, -.0290f}}, {.0014f, .0015f, .0014f, .0012f}, 7, 2.0f, {1, 0, 0}); }
  stube(m, {{-.0125f, 1.8090f, .1160f}, {0, 1.8120f, .1195f}, {.0125f, 1.8090f, .1160f}}, {.0013f, .0014f, .0013f}, 7, 1.3f, {0, 0, 1});
}
template <class F> V3 snap(F f, V3 p) { for (int k = 0; k < 6; k++) { float e = .0015f, d = f(p); V3 g = norm({f(p + V3{e, 0, 0}) - f(p - V3{e, 0, 0}), f(p + V3{0, e, 0}) - f(p - V3{0, e, 0}), f(p + V3{0, 0, e}) - f(p - V3{0, 0, e})}); p += g * -d; } return p; }
inline void wisps(Mesh& m) {
  int id = 0; auto R = [&]() { return hash1(++id * 7 + 5); }; const int thin = LOD > 1.5f ? 2 : 1; m.bone(HEAD);
  for (int k = 0; k < 200; k += thin) { float s = k & 1 ? 1.f : -1.f, u = R(), v = R(); float x = .0020f + .0450f * u, y = 1.7480f - .0225f * powf(u, 1.5f) + (v - .5f) * mix(.0110f, .0070f, u); V3 a = snap(faceD, {s * x, y, .095f - .4f * u * .05f}), d = norm({s * (.45f + .5f * u), -.75f, -.10f}); float L = .0050f + .0045f * R(); float g = .9f + .7f * R(); m.paint(mulc(Col{.23f, .165f, .125f}, g), M_HAIR); V3 o{0, 0, .0016f}; m.tube({a, a + d * (L * .55f) + o, snap(faceD, a + d * L) + o * .7f}, {.00042f, .00036f, .00010f}, 3, 1, {.2f, .1f, 1}); }
  for (int k = 0; k < 260; k += thin) { float a = (R() - .5f) * 3.0f, y = 1.578f + .100f * R(); V3 p = snap(beardD, {sinf(a) * .05f, y, .045f + cosf(a) * .05f}), n = norm({sinf(a), -.15f, cosf(a)}), d = norm(V3{(R() - .5f) * .9f, -1, (R() - .5f) * .5f} + n * (.10f + .5f * R())); float L = .013f + .017f * R(), w = .0026f * (R() - .5f) * 2; V3 sd = norm(cross(d, n)); m.paint(mulc(mixc(HAIR, {.26f, .16f, .10f}, .55f * R()), 1.05f), M_HAIR); stube(m, {p - n * .001f, p + d * (L * .35f) + n * .0022f + sd * w, p + d * (L * .7f) + n * .0020f - sd * w, p + d * L + n * .0010f + sd * w * 1.5f}, {.0006f, .00065f, .0005f, .00012f}, 3, 1, norm(n + V3{.01f, .02f, 0})); }
  for (int k = 0; k < 150; k += thin) { float x = (R() - .5f) * .140f, z = .070f - .165f * R(); V3 q{fabsf(x), 0, z}; float y = 1.95f; V3 p = snap(hairD, {x, y, z}); if (p.y < hairLine({fabsf(p.x), p.y, p.z}) + .004f) continue; float L = .013f + .012f * R(), w = .0022f * (R() < .5f ? -1 : 1); V3 b = snap(hairD, p + V3{x * .06f, .002f, -L * .5f}), c = snap(hairD, p + V3{x * .10f, .002f, -L}); m.paint(mulc(HAIR, .9f + .9f * R()), M_HAIR); stube(m, {p, b + V3{w, .0024f, 0}, c + V3{-w, .0016f, 0}, c + V3{w * .5f, .0002f, -.004f}}, {.0004f, .0010f, .0009f, .0002f}, 4, 1, {1, .1f, 0}); }
}
inline void head(Mesh& m) {
  size_t first = m.v.size();
  nets(m, {-.118f, 1.52f, -.145f}, {.118f, 1.955f, .135f}, .0031f, faceD, [&](V3& p, V3& n, float ao) {
    float ax = fabsf(p.x); auto G = [](float v, float c, float w) { v = (v - c) / w; return expf(-v * v); }; Col rose{.72f, .40f, .32f}, c = SKIN; c = mixc(c, rose, .34f * G(p.y, 1.769f, .016f) * G(ax, 0, .024f) * ss(.075f, .095f, p.z) + .22f * G(ax, .050f, .022f) * G(p.y, 1.762f, .022f) + (ax > .086f && p.y > 1.74f && p.y < 1.83f && p.z < .02f ? .30f : 0));
    if (p.z > .076f && ax < .036f) { float top = mix(1.7375f, 1.7255f, powf(ax / .035f, 1.3f)), bot = mix(1.7060f, 1.7190f, powf(ax / .035f, 1.5f)); c = mixc(c, {.56f, .315f, .270f}, .72f * ss(.0355f, .030f, ax) * ss(bot - .0015f, bot + .002f, p.y) * ss(top + .0015f, top - .002f, p.y)); }
    float mu = G(p.y, 1.7475f - .021f * powf(ax / .046f, 1.5f), .0068f) * ss(.050f, .036f, ax) * ss(.055f, .075f, p.z) * (ax < .003f ? .6f : 1); c = mixc(c, HAIR, .50f * mu);
    float jaw = ss(1.735f, 1.700f, p.y) * ss(1.63f, 1.66f, p.y) * ss(-.03f, .02f, p.z); c = mixc(c, {.36f, .27f, .22f}, .26f * jaw);
    float under = p.y - jawLine(p.z); if (under < .002f && p.z > -.036f) c = mulc(c, mix(.62f, 1.f, clampf(-under / .075f, 0, 1))); // shade falling on the throat
    // clipped sides: skin at the ear, thickening up to the hairline
    float line = hairLine({ax, p.y, p.z}), fd = ss(-.085f, -.004f, p.y - line) * ss(.040f, .022f, p.z - .25f * std::max(0.f, p.y - 1.85f)); fd = std::max(fd, ss(-.006f, .001f, p.y - line)); if (ax > .088f && p.y < 1.826f && p.z > -.04f && p.z < .014f) fd = 0; fd *= .84f + .16f * hash1((int)(p.x * 900) * 73 + (int)(p.y * 900) * 179 + (int)(p.z * 900) * 283); c = mixc(c, HAIR, fd * .88f);
    if (p.y < 1.590f && p.z > .0f) c = SHIRT; m.paint(mulc(c, .74f + .26f * ao), p.y < 1.590f && p.z > 0 ? M_CLOTH : M_SKIN); if (p.y < 1.60f) m.bone(CHEST, HEAD, clampf((p.y - 1.54f) / .06f, 0, 1)); else m.bone(HEAD); }, .009f);
  size_t skinEnd = m.v.size(); noShades = (int)m.i.size(); auto hs = [&](V3& p, V3& n, float ao) { m.bone(HEAD); m.paint(mulc(HAIR, .45f + .75f * ao), M_HAIR); };
  nets(m, {-.102f, 1.83f, -.140f}, {.102f, 1.970f, .105f}, .0027f, hairD, hs, .005f); nets(m, {-.064f, 1.545f, .000f}, {.064f, 1.715f, .130f}, .0029f, beardD, hs, .006f);
  m.bone(HEAD); // brows, straight and low over the frames
  for (float s : {-1.f, 1.f}) { m.paint(mulc(HAIR, .9f), M_HAIR); stube(m, {{s * .0110f, 1.8265f, .0985f}, {s * .030f, 1.8310f, .0955f}, {s * .053f, 1.8330f, .0805f}, {s * .071f, 1.8285f, .0600f}}, {.0044f, .0064f, .0052f, .0010f}, 8, .7f, {0, 1, 0}); }
  size_t g0 = m.v.size(); shades(m); size_t g1 = m.v.size(); wisps(m);
  // final proportions, measured against the reference: shorter mid-face and beard, higher forehead
  for (size_t k = first; k < m.v.size(); k++) { if (k >= g0 && k < g1) continue; auto& y = m.v[k].p.y; if (y > 1.83f) y += (y - 1.83f) * .10f; else if (y < 1.803f) { float d = 1.803f - y; if (k < skinEnd) y += y > 1.65f ? d * .11f : .01683f * ss(1.555f, 1.65f, y); else y += d * (y < 1.70f ? mix(.11f, .185f, ss(1.70f, 1.62f, y)) : .11f); } }
}
inline void hand(Mesh& m, float s) { // a fist closed round a shaft running along Z
  float X = .232f * s; auto P = [&](float a, float y, float z) { return V3{X + s * a, y, z}; };
  auto f = [&](V3 p) { float d = rbox(p, P(.014f, .922f, .001f), {.0145f, .030f, .040f}, .013f); d = smin(d, cone(p, P(0, .990f, 0), P(.006f, .940f, 0), .0265f, .024f), .020f); for (int k = 0; k < 4; k++) { float z = .0335f - k * .0215f, r = k == 3 ? .0098f : .0112f, y = k == 0 || k == 3 ? .003f : 0; float g = cone(p, P(.0185f, .912f, z), P(.0215f, .878f + y, z), .0120f, r + .0012f); g = smin(g, cone(p, P(.0215f, .878f + y, z), P(-.005f, .8655f + y, z), r + .0012f, r), .004f); g = smin(g, cone(p, P(-.005f, .8655f + y, z), P(-.0215f, .884f + y, z), r, r * .92f), .004f); d = smin(d, g, .0035f); } float t = cone(p, P(.006f, .942f, .034f), P(-.017f, .922f, .043f), .0145f, .0118f); t = smin(t, cone(p, P(-.017f, .922f, .043f), P(-.0290f, .898f, .026f), .0118f, .0100f), .005f); return smin(d, t, .007f); };
  nets(m, P(0, .84f, 0) + V3{-.052f, 0, -.055f}, P(0, .985f, 0) + V3{.052f, 0, .068f}, .0033f, f, [&](V3& p, V3& n, float ao) { m.bone(s > 0 ? LH : RH, s > 0 ? LF : RF, ss(.935f, .972f, p.y)); m.paint(mulc(mixc(SKIN, {.68f, .40f, .28f}, .5f * ss(.892f, .868f, p.y)), .36f + .64f * ao), M_SKIN); }, .006f);
}
inline void legs(Mesh& m) {
  for (float s : {-1.f, 1.f}) { int T = s > 0 ? LT : RT, S = T + 1, F = T + 2; float x = .10f * s;
    auto f = [&](V3 p) { float d = cone(p, {x * .95f, .98f, -.004f}, {x, .54f, .004f}, .108f, .068f); d = smin(d, cone(p, {x, .54f, .004f}, {x, .05f, -.006f}, .068f, .060f), .05f); d = smin(d, ell(p, {x, .36f, -.022f}, {.062f, .13f, .062f}), .05f); float a = atan2f(p.x - x, p.z); d -= .0055f * expf(-a * a / .035f); d += .0045f * expf(-powf((p.y - .53f) / .06f, 2)) * sinf(p.y * 105 + a * 1.5f) + .0050f * expf(-powf((p.y - .115f) / .045f, 2)) * sinf(p.y * 130 + a) + .003f * expf(-powf((p.y - .86f) / .06f, 2)) * sinf(p.y * 80 + a * 2); return smax(smax(d, .062f - p.y, .006f), p.y - 1.03f, .02f); };
    nets(m, {x - .13f, .045f, -.13f}, {x + .13f, 1.05f, .13f}, .0095f, f, [&](V3& p, V3& n, float ao) { if (p.y > .82f) m.bone(T, HIPS, ss(.86f, 1.0f, p.y) * .75f); else if (p.y > .47f) m.bone(T, S, ss(.60f, .47f, p.y)); else m.bone(S); m.paint(mulc({.070f, .073f, .082f}, .4f + .6f * ao), M_CLOTH); }, .016f);
    auto g = [&](V3 p) { float d = ell(p, {x, .052f, .045f}, {.047f, .040f, .125f}); d = smin(d, ell(p, {x, .075f, -.018f}, {.043f, .055f, .062f}), .035f); d = smin(d, ell(p, {x + s * .004f, .036f, .135f}, {.044f, .028f, .052f}), .025f); d = smax(d, .017f - p.y, .006f); float so = std::max(ell({p.x, .02f, p.z}, {x, .02f, .058f}, {.052f, .05f, .142f}), fabsf(p.y - .0125f) - .0085f); if (p.z < -.012f) so = std::min(so, std::max(ell({p.x, .02f, p.z}, {x, .02f, -.018f}, {.046f, .05f, .062f}), fabsf(p.y - .014f) - .013f)); return std::min(d, so); };
    nets(m, {x - .06f, -.006f, -.095f}, {x + .06f, .14f, .215f}, .0050f, g, [&](V3& p, V3& n, float ao) { m.bone(F, S, ss(.09f, .13f, p.y)); bool sole = p.y < .0225f; m.paint(sole ? Col{.02f, .02f, .022f} : mulc({.085f, .088f, .10f}, .4f + .6f * ao), sole ? M_CLOTH : M_LEATHER); }, .009f); }
}
inline Mesh build(float lod) { LOD = lod; Mesh m; jacket(m); dress(m); legs(m); hand(m, 1); hand(m, -1); head(m); m.bone(0); return m; }
}
