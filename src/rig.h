// Character rig: quaternion poses, ozz-animation motion, simulated coat cloth and skinning matrices.
#pragma once
#include "anim.h"
#include "ozz/animation/runtime/animation.h"
#include "ozz/animation/runtime/blending_job.h"
#include "ozz/animation/runtime/local_to_model_job.h"
#include "ozz/animation/runtime/sampling_job.h"
#include "ozz/animation/runtime/skeleton.h"
#include "ozz/base/containers/vector.h"
#include "ozz/base/io/archive.h"
#include "ozz/base/io/stream.h"
#include "ozz/base/maths/simd_math.h"
#include "ozz/base/maths/soa_transform.h"
#include <cstdio>
struct Qt { float x = 0, y = 0, z = 0, w = 1; };
inline Qt operator*(Qt a, Qt b) { return {a.w * b.x + a.x * b.w + a.y * b.z - a.z * b.y, a.w * b.y - a.x * b.z + a.y * b.w + a.z * b.x, a.w * b.z + a.x * b.y - a.y * b.x + a.z * b.w, a.w * b.w - a.x * b.x - a.y * b.y - a.z * b.z}; }
inline Qt inv(Qt a) { return {-a.x, -a.y, -a.z, a.w}; }
inline Qt nq(Qt a) { float l = 1 / sqrtf(a.x * a.x + a.y * a.y + a.z * a.z + a.w * a.w + 1e-12f); return {a.x * l, a.y * l, a.z * l, a.w * l}; }
inline Qt mixq(Qt a, Qt b, float t) { float s = a.x * b.x + a.y * b.y + a.z * b.z + a.w * b.w < 0 ? -1.f : 1.f; return nq({mix(a.x, b.x * s, t), mix(a.y, b.y * s, t), mix(a.z, b.z * s, t), mix(a.w, b.w * s, t)}); }
inline Qt axq(V3 a, float deg) { float h = deg * D2R / 2, s = sinf(h); return {a.x * s, a.y * s, a.z * s, cosf(h)}; }
inline Qt eulq(float x, float y, float z) { return axq({0, 1, 0}, y) * axq({1, 0, 0}, x) * axq({0, 0, 1}, z); }
inline Xf qx(Qt q) { Xf r; float x = q.x, y = q.y, z = q.z, w = q.w; r.x = {1 - 2 * (y * y + z * z), 2 * (x * y + z * w), 2 * (x * z - y * w)}; r.y = {2 * (x * y - z * w), 1 - 2 * (x * x + z * z), 2 * (y * z + x * w)}; r.z = {2 * (x * z + y * w), 2 * (y * z - x * w), 1 - 2 * (x * x + y * y)}; return r; }
inline Qt xq(const Xf& m) { V3 a = norm(m.x), b = norm(m.y), c = norm(m.z); float t = a.x + b.y + c.z; Qt q; if (t > 0) { float s = sqrtf(t + 1) * 2; q = {(b.z - c.y) / s, (c.x - a.z) / s, (a.y - b.x) / s, s / 4}; } else if (a.x > b.y && a.x > c.z) { float s = sqrtf(1 + a.x - b.y - c.z) * 2; q = {s / 4, (b.x + a.y) / s, (c.x + a.z) / s, (b.z - c.y) / s}; } else if (b.y > c.z) { float s = sqrtf(1 + b.y - a.x - c.z) * 2; q = {(b.x + a.y) / s, s / 4, (c.y + b.z) / s, (c.x - a.z) / s}; } else { float s = sqrtf(1 + c.z - a.x - b.y) * 2; q = {(c.x + a.z) / s, (c.y + b.z) / s, s / 4, (a.y - b.x) / s}; } return nq(q); }
inline Xf arc(V3 a, V3 b) { a = norm(a); b = norm(b); V3 c = cross(a, b); float d = dot(a, b); if (d < -.9995f) return euler(180, 0, 0); return qx(nq({c.x, c.y, c.z, 1 + d})); }
struct QPose { Qt q[NB]; V3 hip; float spin = 0, flip = 0, roll = 0, free = 0; }; /* free: 1 = the hips keep their captured height, as in a roll or flip */
inline QPose toQ(const Pose& p) { QPose r; for (int b = 0; b < TAIL; b++) r.q[b] = eulq(p.v[b * 3], p.v[b * 3 + 1], p.v[b * 3 + 2]); r.hip = {p.v[P_HX], p.v[P_HY], p.v[P_HZ]}; r.spin = p.v[P_SPIN]; r.flip = p.v[P_FLIP]; return r; }
inline QPose mixP(const QPose& a, const QPose& b, float t) { QPose r; for (int k = 0; k < NB; k++) r.q[k] = mixq(a.q[k], b.q[k], t); r.hip = mix(a.hip, b.hip, t); r.spin = mix(a.spin, b.spin, t); r.flip = mix(a.flip, b.flip, t); r.roll = mix(a.roll, b.roll, t); r.free = mix(a.free, b.free, t); return r; }
// blend only the upper body of b onto a
inline QPose upper(const QPose& a, const QPose& b, float t, float spine = 1) { QPose r = a; for (int k : {CHEST, LA, LF, LH, RA, RF, RH}) r.q[k] = mixq(a.q[k], b.q[k], k == CHEST ? t * spine : t); return r; }

// ---- ozz: professional clips sampled, blended and retargeted to our skeleton ----
namespace mo {
enum Clip { IDLE, WALK, JOG, SPRINT, JSTART, JLOOP, JLAND, HITC, HITH, DEATH, ROLL, CROUCH, N };
inline ozz::animation::Skeleton skel; inline ozz::animation::Animation an[N]; inline bool ok = false; inline ozz::vector<ozz::math::Float4x4> model; inline Qt restInv[TAIL], corr[TAIL]; inline float hipY = .917f; inline V3 hipRest;
static const int MAP[TAIL] = {1, 2, 4, 6, 8, 9, 10, 27, 28, 29, 45, 46, 47, 49, 50, 51};
struct Layer { int clip; float ratio, w; };
inline ozz::animation::SamplingJob::Context ctx[4]; inline ozz::vector<ozz::math::SoaTransform> loc[4], outL;
inline Qt mq(const ozz::math::Float4x4& m) { float c[4]; Xf r; ozz::math::StorePtrU(m.cols[0], c); r.x = {c[0], c[1], c[2]}; ozz::math::StorePtrU(m.cols[1], c); r.y = {c[0], c[1], c[2]}; ozz::math::StorePtrU(m.cols[2], c); r.z = {c[0], c[1], c[2]}; Qt q = xq(r); return {-q.x, q.y, -q.z, q.w}; } // source rig faces -Z
inline V3 mp(const ozz::math::Float4x4& m) { float c[4]; ozz::math::StorePtrU(m.cols[3], c); return {-c[0], c[1], -c[2]}; }
template <class T> bool load(const char* f, T& t) { ozz::io::File file(f, "rb"); if (!file.opened()) { printf("missing %s\n", f); return false; } ozz::io::IArchive a(&file); if (!a.TestTag<T>()) return false; a >> t; return true; }
inline void init() {
  static const char* F[N] = {"Idle_Loop", "Walk_Loop", "Jog_Fwd_Loop", "Sprint_Loop", "Jump_Start", "Jump_Loop", "Jump_Land", "Hit_Chest", "Hit_Head", "Death01", "Roll", "Crouch_Fwd_Loop"}; ok = load("/anim/skeleton.ozz", skel); char b[64]; for (int i = 0; i < N; i++) { snprintf(b, 64, "/anim/%s.ozz", F[i]); ok &= load(b, an[i]); } if (!ok) return;
  model.resize(skel.num_joints()); for (int i = 0; i < 4; i++) { loc[i].resize(skel.num_soa_joints()); ctx[i].Resize(skel.num_joints()); } outL.resize(skel.num_soa_joints());
  ozz::animation::LocalToModelJob j; j.skeleton = &skel; j.input = skel.joint_rest_poses(); j.output = ozz::make_span(model); j.Run(); hipRest = mp(model[1]); hipY = hipRest.y;
  for (int b = 0; b < TAIL; b++) { restInv[b] = inv(mq(model[MAP[b]])); corr[b] = b >= LA && b <= LH ? axq({0, 0, 1}, 90) : b >= RA && b <= RH ? axq({0, 0, 1}, -90) : Qt{}; }
}
inline QPose pose(std::initializer_list<Layer> L) {
  QPose r; if (!ok) return r; ozz::animation::BlendingJob::Layer bl[4]; int n = 0; for (auto& l : L) { if (l.w < .005f || n == 4) continue; ozz::animation::SamplingJob s; s.animation = &an[l.clip]; s.context = &ctx[n]; s.ratio = clampf(l.ratio, 0, 1); s.output = ozz::make_span(loc[n]); s.Run(); bl[n].transform = ozz::make_span(loc[n]); bl[n].weight = l.w; n++; }
  ozz::animation::BlendingJob b; b.layers = ozz::span<const ozz::animation::BlendingJob::Layer>(bl, n); b.rest_pose = skel.joint_rest_poses(); b.output = ozz::make_span(outL); b.Run(); ozz::animation::LocalToModelJob j; j.skeleton = &skel; j.input = ozz::make_span(outL); j.output = ozz::make_span(model); j.Run();
  Qt w[TAIL]; for (int k = 0; k < TAIL; k++) { w[k] = nq(mq(model[MAP[k]]) * restInv[k] * corr[k]); r.q[k] = PAR[k] < 0 ? w[k] : nq(inv(w[PAR[k]]) * w[k]); } V3 h = mp(model[1]); r.hip = {h.x * .6f, 0, 0}; r.hip.y = 0; return r;
}
inline float dur(int c) { return an[c].duration(); }
}
// ---- coat cloth: eight strands of three segments, colliding with the legs ----
static const int NS = 17 + 24;
struct Cloth { V3 p[8][4], o[8][4]; bool live = false;
  void step(const Xf* w, const V3* B, const V3 (*J)[4], float sc, float dt, float floorY, V3 wind) {
    V3 rest[8][4]; for (int k = 0; k < 8; k++) for (int l = 0; l < 4; l++) rest[k][l] = apply(w[HIPS], J[k][l] - B[HIPS]);
    if (live && len(p[0][0] - rest[0][0]) > 2.5f) live = false; if (!live) { memcpy(p, rest, sizeof p); memcpy(o, rest, sizeof o); live = true; } if (dt <= 0) return; V3 mv = rest[0][0] - p[0][0];
    int n = dt > .02f ? 3 : 2; float h = dt / n; V3 a0[8]; for (int k = 0; k < 8; k++) a0[k] = p[k][0];
    for (int s = 1; s <= n; s++) {
      float fs = s / (float)n; for (int k = 0; k < 8; k++) { p[k][0] = mix(a0[k], rest[k][0], fs); for (int l = 1; l < 4; l++) { V3 v = (p[k][l] - o[k][l]) * powf(.10f, h); float sp = len(v); if (sp > .5f) v = v * (.5f / sp); o[k][l] = p[k][l]; p[k][l] += v + V3{wind.x, -11.f, wind.z} * (h * h); p[k][l] += (rest[k][l] - p[k][l]) * ((l == 1 ? .16f : l == 2 ? .045f : .02f)); } }
      for (int it = 0; it < 4; it++) {
        for (int k = 0; k < 8; k++) for (int l = 1; l < 4; l++) { float L = len(J[k][l] - J[k][l - 1]) * sc; V3 d = p[k][l] - p[k][l - 1]; float q = len(d) + 1e-5f, e = (q - L) / q; if (l == 1) p[k][l] += d * -e; else { p[k][l] += d * (-e * .7f); p[k][l - 1] += d * (e * .3f); } }
        for (int k = 0; k < 8; k++) { int j = (k + 1) & 7; for (int l = 1; l < 4; l++) { if (k == 7 || (k == 3 && l > 1)) continue; float L = len(J[k][l] - J[j][l]) * sc; V3 d = p[j][l] - p[k][l]; float q = len(d) + 1e-5f, e = q > L * 1.3f ? (q - L * 1.3f) / q : q < L * .55f ? (q - L * .55f) / q : 0; p[k][l] += d * (e * .4f); p[j][l] += d * (-e * .4f); } }
        for (int g = 0; g < 2; g++) { int T = g ? RT : LT; V3 A[3] = {w[T].t, w[T + 1].t, w[T + 2].t}; float R[2] = {.125f * sc, .100f * sc}; for (int c = 0; c < 2; c++) for (int k = 0; k < 8; k++) for (int l = 1; l < 4; l++) for (int m = 0; m < 2; m++) { V3 q = m ? (p[k][l] + p[k][l - 1]) * .5f : p[k][l], ab = A[c + 1] - A[c]; float t = clampf(dot(q - A[c], ab) / dot(ab, ab), 0, 1.05f); V3 d = q - A[c] - ab * t; float r = len(d); if (r < R[c]) { V3 out = rest[k][l] - w[HIPS].t; out.y = 0; V3 nrm = r > .02f ? d * (1 / r) : norm(out); if (dot(nrm, out) < 0) nrm = norm(nrm + norm(out) * 1.4f); V3 ps = nrm * (R[c] - r); p[k][l] += ps; if (m && l > 1) p[k][l - 1] += ps * .6f; } } }
        for (int k = 0; k < 8; k++) for (int l = 1; l < 4; l++) p[k][l].y = std::max(p[k][l].y, floorY + .03f);
      } }
  }
  void skin(const Xf* w, const V3* B, const V3 (*J)[4], float* out) { for (int k = 0; k < 8; k++) for (int l = 0; l < 3; l++) { V3 r = rotv(w[HIPS], J[k][l + 1] - J[k][l]); Xf a = arc(r, p[k][l + 1] - p[k][l]), m; m.x = rotv(a, w[HIPS].x); m.y = rotv(a, w[HIPS].y); m.z = rotv(a, w[HIPS].z); m.t = p[k][l] - rotv(m, J[k][l]); float* s = out + (k * 3 + l) * 12; s[0] = m.x.x; s[1] = m.y.x; s[2] = m.z.x; s[3] = m.t.x; s[4] = m.x.y; s[5] = m.y.y; s[6] = m.z.y; s[7] = m.t.y; s[8] = m.x.z; s[9] = m.y.z; s[10] = m.z.z; s[11] = m.t.z; } }
};
inline void put(float* s, const Xf& m) { s[0] = m.x.x; s[1] = m.y.x; s[2] = m.z.x; s[3] = m.t.x; s[4] = m.x.y; s[5] = m.y.y; s[6] = m.z.y; s[7] = m.t.y; s[8] = m.x.z; s[9] = m.y.z; s[10] = m.z.z; s[11] = m.t.z; }
struct Rig {
  Xf w[NB]; V3 pv[NB] = {}; /* pv: how fast each joint is moving */ float skin[NS * 12], wskin[NB * 12]; float low = 0, grip = -.40f; Cloth cloth;
  void solve(const QPose& P, const Xf& root, float scale, bool ground, bool twoHand, const V3* B) {
    Xf g[NB]; for (int b = 0; b < NB; b++) { Xf l = b == TAIL ? Xf() : qx(P.q[b]); l.t = PAR[b] < 0 ? B[b] : B[b] - B[PAR[b]]; g[b] = PAR[b] < 0 ? l : g[PAR[b]] * l; }
    if (twoHand) { // two-bone IK puts the left hand on the shaft
      Xf& h = g[RH]; V3 T = apply(h, {0, -.045f, grip}), A = g[LA].t; const float l1 = len(B[LF] - B[LA]), l2 = len(B[LH] - B[LF]) + .045f; V3 d = T - A; float D = clampf(len(d), .12f, l1 + l2 - .004f); d = norm(d); T = A + d * D;
      float ca = (l1 * l1 + D * D - l2 * l2) / (2 * l1 * D), sa = sqrtf(std::max(0.f, 1 - ca * ca)); V3 pole = rotv(g[CHEST], {.6f, -1, -.2f}); pole = norm(pole - d * dot(pole, d)); V3 E = A + d * (ca * l1) + pole * (sa * l1);
      auto basis = [&](V3 dir, V3 at) { Xf r; r.y = dir * -1; r.x = norm(cross(r.y, pole * -1)); if (dot(r.x, rotv(g[CHEST], {1, 0, 0})) < 0) r.x = r.x * -1; r.z = cross(r.x, r.y); r.t = at; return r; };
      g[LA] = basis(norm(E - A), A); g[LF] = basis(norm(T - E), E); g[LH] = g[LF]; g[LH].t = apply(g[LF], B[LH] - B[LF]); }
    float lo = 9; for (int b : {LFT, RFT}) for (float z : {-.06f, .16f}) lo = std::min(lo, apply(g[b], {0, -.085f, z}).y); low = lo;
    float piv = ground && fabsf(P.flip) > 1 ? mix(.95f, .16f, clampf(fabsf(P.flip) / 85, 0, 1)) : .95f; Xf R = root * scaleX(scale) * trans({0, piv, 0}) * euler(0, P.spin, 0) * euler(0, 0, P.roll) * euler(P.flip, 0, 0) * trans({0, -.95f, 0}) * trans({P.hip.x, P.hip.y - (ground ? lo * (1 - P.free) : 0.f), P.hip.z});
    for (int b = 0; b < NB; b++) w[b] = R * g[b];
  }
  void finish(const V3* B, const V3 (*J)[4], float sc, float dt, float floorY, V3 wind) { for (int b = 0; b < NB; b++) { put(skin + b * 12, w[b] * trans(B[b] * -1)); put(wskin + b * 12, w[b] * trans(BIND[b] * -1 + V3{0, B != BIND && (b == LH || b == RH) ? -.020f : 0, 0})); } cloth.step(w, B, J, sc, dt, floorY, wind); cloth.skin(w, B, J, skin + NB * 12); }
};
