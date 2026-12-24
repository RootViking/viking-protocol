// Fighting moves captured from real people (CMU motion capture, tools/mocap.py), played on the strike table's timing.
#pragma once
#include "rig.h"
namespace mc {
enum Id { JAB, CROSS, HOOK, ROUND, BUTTERFLY, UPPER, CRESCENT, FLYSIDE, SIDE, FRONT, JAB2, CROSS2, OVERHAND, SWING, SWINGB, HEAVE, HEAVEB, LUNGE, SLASH, SLASHB, GUARD, GUARD2, CNT1, CNT2, PARRY, PARRYL, ROLL, DASH, BACKFLIP, SIDEL, SIDER, AERIAL, STOP, N };
struct Take { int n = 0, hit = 0; std::vector<Qt> q; std::vector<V3> p; }; inline Take T_[N]; inline bool ok = false;
inline void init() {
  FILE* f = fopen("/mocap.bin", "rb"); uint32_t c = 0; if (!f || fread(&c, 4, 1, f) != 1 || c != N) { printf("motion capture missing\n"); if (f) fclose(f); return; }
  for (auto& t : T_) { uint32_t h[2]; if (fread(h, 4, 2, f) != 2) { fclose(f); return; } t.n = h[0]; t.hit = h[1]; std::vector<int16_t> d(t.n * TAIL * 4), e(t.n * 3); if (fread(d.data(), 2, d.size(), f) != d.size() || fread(e.data(), 2, e.size(), f) != e.size()) { fclose(f); return; } t.q.resize(t.n * TAIL); t.p.resize(t.n); for (size_t k = 0; k < t.q.size(); k++) t.q[k] = nq({d[k * 4] / 32767.f, d[k * 4 + 1] / 32767.f, d[k * 4 + 2] / 32767.f, d[k * 4 + 3] / 32767.f}); for (int k = 0; k < t.n; k++) t.p[k] = {e[k * 3] * 1e-4f, e[k * 3 + 1] * 1e-4f, e[k * 3 + 2] * 1e-4f}; }
  fclose(f); ok = true;
}
inline QPose at(int id, float fr, bool wrap = false) { const Take& t = T_[id]; QPose r; if (wrap) { fr = fmodf(fr, (float)t.n); if (fr < 0) fr += t.n; } else fr = clampf(fr, 0, t.n - 1.001f); int a = (int)fr, b = wrap ? (a + 1) % t.n : std::min(a + 1, t.n - 1); float u = fr - a; for (int k = 0; k < TAIL; k++) r.q[k] = mixq(t.q[a * TAIL + k], t.q[b * TAIL + k], u); r.hip = mix(t.p[a], t.p[b], u); return r; }
// flips and rolls keep the performer's own height above the floor; travel() is how far they had come by that frame
inline QPose acro(int id, float fr) { QPose r = at(id, fr); r.hip = {0, r.hip.y, 0}; r.free = 1; return r; }
inline float travel(int id, float fr) { const Take& t = T_[id]; fr = clampf(fr, 0, t.n - 1.001f); int a = (int)fr; return 2 * mix(t.p[a].z, t.p[a + 1].z, fr - a); }
// real body, authored arms: the torso, hips and legs of the capture carry arms whose blade path stays exactly where it was drawn
inline QPose body(QPose m, const QPose& a) { Qt M = nq(m.q[HIPS] * m.q[SPINE] * m.q[CHEST]), A = nq(a.q[HIPS] * a.q[SPINE] * a.q[CHEST]), D = nq(inv(M) * A); m.q[LA] = nq(D * a.q[LA]); m.q[RA] = nq(D * a.q[RA]); for (int b : {LF, LH, RF, RH}) m.q[b] = a.q[b]; m.spin = a.spin; m.flip = a.flip; return m; }
// strike -> takes to pick from, frames of wind-up to use, playback rate after contact, whole body or body under authored arms
struct Use { int8_t t[3] = {-1, -1, -1}; float pre = 12, rate = 1.1f; bool whole = true; };
inline Use U[N_STRIKES];
inline void bindAll() {
  U[F1] = {{JAB, JAB2, -1}, 9, 1.1f}; U[F2] = {{CROSS, CROSS2, -1}, 10, 1.1f}; U[F3] = {{HOOK, OVERHAND, -1}, 13, 1.1f}; U[F4] = {{ROUND, SIDE, FRONT}, 16, 1.25f}; U[F5] = {{BUTTERFLY, -1, -1}, 21, 1.15f}; U[FH1] = {{UPPER, -1, -1}, 20, 1.1f}; U[FH2] = {{CRESCENT, -1, -1}, 26, 1.2f}; U[FAIR] = {{FLYSIDE, -1, -1}, 9, 1.3f};
  U[G1] = {{JAB, JAB2, -1}, 7, 1.3f}; U[G2] = {{CROSS, CROSS2, -1}, 8, 1.3f}; U[GH] = {{UPPER, -1, -1}, 18, 1.1f};
  auto W = [](int s, int a, int b, float pre, float rate) { U[s] = {{(int8_t)a, (int8_t)b, -1}, pre, rate, false}; };
  W(S1, SWING, -1, 15, 1.2f); W(S2, SWINGB, -1, 14, 1.2f); W(S3, LUNGE, -1, 16, 1.2f); W(SH1, HEAVE, -1, 22, 1.f); W(A1, SLASH, -1, 11, 1.2f); W(A2, SLASHB, -1, 11, 1.2f); W(THROW, HEAVE, -1, 18, 1.2f); W(H1, SWING, -1, 26, 1.f); W(H2, SWINGB, -1, 22, 1.f); W(HH, HEAVE, -1, 26, .8f); W(K1, SLASH, SWING, 10, 1.3f); W(K2, SLASHB, SWINGB, 10, 1.3f); W(K4, HEAVE, -1, 15, 1.2f);
  W(EJAB, LUNGE, OVERHAND, 18, .8f); W(EHEAVY, HEAVE, -1, 26, .7f); W(ESLASH1, SLASH, -1, 18, 1.f); W(ESLASH2, SLASHB, -1, 18, 1.f); W(ESWEEP, SWING, -1, 30, .8f); W(ETHRUST, LUNGE, -1, 30, .8f);
}
inline QPose strike(int id, float t, int var, const QPose& rest) {
  const Strike& s = ST[id]; QPose a = toQ(s.c.at(t)); const Use& u = U[id]; if (!ok || u.t[0] < 0 || !s.nh) return a;
  int nv = u.t[2] >= 0 ? 3 : u.t[1] >= 0 ? 2 : 1, c = u.t[(var & 0xffff) % nv]; float h = s.hit[0], D = s.c.dur(), fr = t < h ? T_[c].hit - u.pre * (1 - (t / h) * (.75f + .25f * t / h)) : T_[c].hit + (t - h) * 60 * u.rate;
  QPose m = at(c, fr); if (!u.whole) m = body(m, a); else m.hip.y = a.hip.y; float out = std::min(.20f, (D - h) * .55f), k = smooth(clampf((t - (D - out)) / out, 0, 1)); return k > 0 ? mixP(m, rest, k) : m;
}
}
