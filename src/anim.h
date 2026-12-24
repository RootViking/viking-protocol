// Skeleton, poses, keyframed clips and the strike table (all combat moves live here).
#pragma once
#include "math.h"
#include <cstring>
#include <vector>
enum Bone { HIPS, SPINE, CHEST, HEAD, LA, LF, LH, RA, RF, RH, LT, LS, LFT, RT, RS, RFT, TAIL, NB };
static const int PAR[NB] = {-1, HIPS, SPINE, CHEST, CHEST, LA, LF, CHEST, RA, RF, HIPS, LT, LS, HIPS, RT, RS, HIPS};
static const V3 BIND[NB] = {{0, 1.0f, 0}, {0, 1.14f, 0}, {0, 1.34f, 0}, {0, 1.60f, 0}, {.232f, 1.51f, 0}, {.232f, 1.22f, 0}, {.232f, .95f, 0}, {-.232f, 1.51f, 0}, {-.232f, 1.22f, 0}, {-.232f, .95f, 0}, {.10f, .97f, 0}, {.10f, .53f, 0}, {.10f, .09f, 0}, {-.10f, .97f, 0}, {-.10f, .53f, 0}, {-.10f, .09f, 0}, {0, 1.0f, -.06f}};
enum { P_HX = 48, P_HY, P_HZ, P_SPIN, P_FLIP, P_N };
struct Pose {
  float v[P_N] = {};
  Pose& s(int b, float x, float y = 0, float z = 0) { v[b * 3] = x; v[b * 3 + 1] = y; v[b * 3 + 2] = z; return *this; }
  Pose& hip(float x, float y, float z) { v[P_HX] = x; v[P_HY] = y; v[P_HZ] = z; return *this; }
  Pose& spin(float d) { v[P_SPIN] = d; return *this; }
  Pose& flip(float d) { v[P_FLIP] = d; return *this; }
  float yaw() const { return v[1] + v[4] + v[7]; }
  // torso yaw split over hips/spine/chest, head keeps looking ahead
  Pose& tw(float h, float s, float c, float lean = 6, float side = 0) { this->s(HIPS, 0, h); this->s(SPINE, lean, s, side); this->s(CHEST, lean * .6f, c, side * .5f); this->s(HEAD, -lean, clampf(-(h + s + c) * .85f, -70, 70), -side); return *this; }
  // arms aimed relative to the direction the body faces, undoing torso yaw
  Pose& armL(float pitch, float out, float roll, float elbow, float hand = 0) { s(LA, pitch, -yaw() + out, roll); s(LF, elbow, 0, 0); return s(LH, hand); }
  Pose& armR(float pitch, float out, float roll, float elbow, float hand = 0) { s(RA, pitch, -yaw() - out, -roll); s(RF, elbow, 0, 0); return s(RH, hand); }
  Pose& legL(float t, float sh, float out = 5, float y = 0) { s(LT, t, y, out); s(LS, sh); return s(LFT, -(t + sh) * .75f, 0, -out); }
  Pose& legR(float t, float sh, float out = 5, float y = 0) { s(RT, t, y, -out); s(RS, sh); return s(RFT, -(t + sh) * .75f, 0, out); }
};
inline Pose lerpP(const Pose& a, const Pose& b, float t) { Pose r; for (int k = 0; k < P_N; k++) r.v[k] = mix(a.v[k], b.v[k], t); return r; }
struct Key { float t; Pose p; int ease = 0; };  // ease into this key: 0 smooth, 1 accelerate, 2 decelerate
struct Clip {
  std::vector<Key> k; float dur() const { return k.back().t; }
  Pose at(float t) const {
    if (t <= k[0].t) return k[0].p;
    for (size_t i = 1; i < k.size(); i++) if (t < k[i].t) { float u = (t - k[i - 1].t) / (k[i].t - k[i - 1].t); u = k[i].ease == 1 ? u * u : k[i].ease == 2 ? 1 - (1 - u) * (1 - u) : smooth(u); return lerpP(k[i - 1].p, k[i].p, u); }
    return k.back().p;
  }
};
enum { TR_RH = 1, TR_LH = 2, TR_RF = 4, TR_LF = 8 };
struct Strike { Clip c; float hit[4]; int nh; float cancel, range, arc, dmg, knock, up, lunge; int trail; bool twoHand = false; float hop = 0; };
enum StrikeId {
  F1, F2, F3, F4, F5, FH1, FH2, FAIR, S1, S2, S3, S4, SH1, SH2, SAIR, A1, A2, A3, A4, AH1, AAIR, DIVE,
  H1, H2, H3, HH, G1, G2, G3, GH, EJAB, EHEAVY, ESLASH1, ESLASH2, ESHOOT, ESWEEP, ESLAM, ETHRUST, SLAMAB, THROW, B1, B2, B3, BH, BAIR, K1, K2, K3, K4, KH, KAIR, GUNH, N_STRIKES
};
static Strike ST[N_STRIKES];
static Pose P_guard, P_staff, P_axes, P_ham, P_glv, P_enemy, P_spear, P_shield, P_hero, P_air, P_airUp, P_hitA, P_hitB, P_tumble, P_down, P_dash, P_block, P_aim, P_bow, P_kat, P_gun, P_gunAim;
inline void initAnim() {
  // ---- stances ----
  P_guard.tw(-28, 6, 6, 7).armL(-52, -8, 12, -92).armR(-34, 6, 14, -116).legL(-26, 30, 7, 6).legR(16, 30, 8, -12).hip(0, 0, 0);
  P_staff = P_guard; P_staff.tw(-38, 0, 4, 5).armR(-22, 14, 22, -70, 38).armL(-60, 0, 10, -50, 0);
  P_axes = P_guard; P_axes.tw(-20, 4, 4, 9).armL(-28, 14, 24, -78, 10).armR(-18, 14, 26, -84, 14);
  P_ham = P_guard; P_ham.tw(-34, 0, 2, 8).armR(-12, 18, 20, -62, -30).armL(-50, 0, 10, -60);
  P_glv = P_guard; P_glv.tw(-22, 4, 4, 11).armL(-62, 2, 18, -70).armR(-48, 2, 20, -92);
  P_enemy = P_guard; P_enemy.tw(-16, 4, 4, 9).armL(-22, 4, 14, -58).armR(-14, 6, 16, -66, 14).legL(-18, 24, 7).legR(10, 26, 7);
  P_spear.tw(-40, 0, 4, 5).armR(-20, 10, 20, -72, 62).armL(-62, 0, 8, -40).legL(-22, 26, 7, 8).legR(14, 28, 8, -14);
  P_shield.tw(18, 0, 0, 12).armL(-62, -18, 12, -62).armR(0, 24, 24, -76, 20).legL(-26, 40, 10).legR(12, 38, 10);
  P_hero.tw(-10, 4, 2, 0).armL(5, 4, 5, -16).armR(5, 4, 5, -16).legL(-2, 3, 8, 8).legR(2, 3, 8, -10); P_hero.s(HEAD, -11, 4, 0);
  P_air.tw(-10, 4, 4, 10).armL(-28, 20, 46, -50).armR(-20, 20, 50, -55).legL(-58, 74, 6).legR(-6, 58, 6);
  P_airUp = P_air; P_airUp.tw(-14, 4, 4, 2).armL(-70, 10, 26, -60).armR(-10, 10, 30, -70).legL(-74, 82, 5).legR(10, 26, 5);
  P_hitA = P_guard; P_hitA.tw(20, 14, 16, -22, 10).armL(-10, 20, 40, -50).armR(-24, 30, 40, -70).legL(-30, 34, 8).legR(20, 34, 10); P_hitA.s(HEAD, -20, 34, 12);
  P_hitB = P_guard; P_hitB.tw(-30, -16, -18, -14, -14).armL(-30, 30, 38, -60).armR(-6, 24, 44, -40).legL(-34, 40, 8).legR(20, 30, 10); P_hitB.s(HEAD, -10, -36, -14);
  P_tumble.tw(0, 0, 0, -24).armL(-60, 30, 60, -30).armR(-80, 30, 50, -40).legL(-50, 50, 14).legR(-20, 60, 12).flip(-80);
  P_down.tw(0, 6, 4, -4).armL(-30, 10, 70, -30).armR(-10, 10, 60, -50).legL(-20, 34, 14).legR(-4, 10, 12).flip(-88);
  P_dash.tw(-30, -4, -4, 30).armL(30, 10, 20, -40).armR(24, 10, 26, -50).legL(-70, 60, 4).legR(36, 40, 4);
  P_block = P_guard; P_block.tw(-20, 0, 0, 10).armL(-78, -24, 8, -96).armR(-74, -20, 8, -100);
  P_aim.tw(-60, 0, 0, 2).armR(-86, 0, 2, -10, 88).armL(-78, -10, 6, -34).legL(-24, 24, 10, 20).legR(20, 26, 10, -20);

  P_bow = P_guard; P_bow.tw(-44, -4, 0, 4).armL(-44, 4, 10, -46, 20).armR(-26, 8, 18, -96);

  auto G = P_guard;
  auto mk = [&](int id, std::vector<Key> k, std::vector<float> h, float cancel, float range, float arc, float dmg, float knock, float up, float lunge, int tr) -> Strike& {
    Strike& s = ST[id]; s.c.k = k; s.nh = (int)h.size(); for (int i = 0; i < s.nh; i++) s.hit[i] = h[i];
    s.cancel = cancel; s.range = range; s.arc = arc; s.dmg = dmg; s.knock = knock; s.up = up; s.lunge = lunge; s.trail = tr; return s;
  };
  // ---- bare hands: jab, cross, hook, roundhouse, spinning heel ----
  Pose a, b, c, d;
  a = G; a.tw(-10, 6, 10, 8).armL(-40, 0, 14, -118).armR(-34, 6, 14, -116);
  b = G; b.tw(-46, -14, -12, 10).armL(-90, 0, 4, -4).armR(-34, 0, 10, -120).legL(-38, 34, 6, 10).legR(28, 18, 8, -18);
  mk(F1, {{0, G}, {.05f, a}, {.10f, b, 1}, {.16f, b}, {.32f, G}}, {.095f}, .15f, 2.1f, 70, 9, 3.f, 0, 4.5f, TR_LH);
  a = G; a.tw(-40, -12, -10, 8).armR(-24, 14, 20, -126).armL(-50, -8, 12, -92);
  b = G; b.tw(26, 20, 20, 13).armR(-91, 0, 4, -3).armL(-30, 4, 12, -118).legL(-42, 40, 6).legR(34, 20, 6, 22);
  mk(F2, {{0, a}, {.10f, b, 1}, {.17f, b}, {.34f, G}}, {.095f}, .16f, 2.2f, 70, 11, 3.5f, 0, 4.5f, TR_RH);
  a = G; a.tw(38, 16, 14, 10).armL(-62, 74, 10, -96).armR(-34, 0, 12, -118).legL(-20, 34, 8, 20);
  b = G; b.tw(-44, -24, -22, 10).armL(-84, -6, 14, -78).armR(-34, 0, 12, -118).legL(-24, 40, 8, -20).legR(20, 32, 8, -10);
  mk(F3, {{0, a}, {.06f, a}, {.15f, b, 1}, {.21f, b}, {.38f, G}}, {.14f}, .20f, 2.1f, 90, 13, 4.5f, 0, 4.f, TR_LH);
  a = G; a.tw(30, 6, 4, 0, -14).armL(-50, 0, 20, -90).armR(-10, 10, 20, -70).legR(-20, 110, 60);
  b = G; b.tw(94, -8, -8, -4, -32).armL(-50, -20, 24, -96).armR(24, 0, 40, -30).legL(4, 12, 4).s(RT, -8, 0, -100).s(RS, 6).s(RFT, 40);
  c = G; c.tw(110, -6, -6, 0, -14).legR(-30, 100, 60).armR(0, 10, 30, -50);
  mk(F4, {{0, G}, {.08f, a}, {.17f, b, 1}, {.24f, b}, {.32f, c}, {.46f, G}}, {.165f}, .27f, 2.6f, 120, 17, 7, 2.f, 5.f, TR_RF);
  a = G; a.tw(-10, -10, -10, 8).spin(-120).legL(-20, 40, 5); b = G; b.tw(-88, 0, 10, -4, 34).spin(-300).armL(20, 10, 40, -40).armR(-50, 0, 20, -80).legR(4, 14, 4).s(LT, -6, 0, 104).s(LS, 6).s(LFT, 40);
  c = b; c.spin(-345).legL(-40, 90, 50); d = G; d.spin(-360);
  { auto& s = mk(F5, {{0, G}, {.10f, a}, {.22f, b, 1}, {.29f, b}, {.38f, c}, {.60f, d}}, {.21f}, .40f, 2.8f, 200, 26, 12, 4.5f, 5.5f, TR_LF | TR_RF); s.hop = 3.2f; }
  a = G; a.tw(-34, -10, -8, 26).armR(24, 6, 12, -84).armL(-50, 0, 12, -90).legL(-58, 84, 10).legR(-22, 82, 10);
  b = G; b.tw(34, 16, 14, -14).armR(-168, 0, 4, -26).armL(-10, 6, 16, -80).legL(-4, 6, 6).legR(20, 10, 6);
  { auto& s = mk(FH1, {{0, G}, {.12f, a}, {.22f, b, 1}, {.36f, b}, {.56f, G}}, {.21f}, .34f, 2.3f, 90, 20, 2.5f, 11.5f, 4.5f, TR_RH); s.hop = 2.5f; }
  a = G; a.tw(0, 0, 0, -6).legR(-120, 60, 4).armL(-20, 20, 40, -60).armR(-20, 20, 40, -60); b = G; b.tw(0, 4, 4, 18).legR(-60, 4, 4).legL(-10, 26, 6).armL(10, 20, 40, -50).armR(10, 20, 40, -50);
  c = a; c.s(RS, 4); { auto& s = mk(FH2, {{0, G}, {.10f, a}, {.20f, c, 2}, {.29f, b, 1}, {.42f, b}, {.66f, G}}, {.28f}, .42f, 2.6f, 80, 32, 9, -14, 5, TR_LF); s.hop = 5; }
  a = P_air; a.tw(20, 0, 0, 0).legR(-60, 110, 10); b = P_air; b.tw(40, -10, -10, -14).legR(-92, 4, 4, -30).legL(-40, 110, 10);
  mk(FAIR, {{0, a}, {.10f, b, 1}, {.22f, b}, {.36f, P_air}}, {.09f}, .20f, 2.6f, 110, 14, 6, 5.5f, 6, TR_RF);
  // ---- staff ----
  auto S = P_staff;
  a = S; a.tw(-62, -18, -14, 8).armR(-60, 74, 6, -40, 80); b = S; b.tw(44, 20, 16, 12).armR(-78, -30, 6, -8, 84).legL(-40, 42, 8).legR(30, 20, 8, 14);
  c = b; c.tw(60, 24, 20, 12).armR(-74, -56, 6, -20, 84);
  mk(S1, {{0, S}, {.09f, a}, {.18f, b, 1}, {.26f, c, 2}, {.44f, S}}, {.16f}, .25f, 3.3f, 150, 14, 5, 0, 4.f, TR_RH).twoHand = true;
  a = c; b = S; b.tw(-40, -18, -14, 8).armR(-82, 26, 6, -6, 84); d = b; d.tw(-58, -22, -18, 8).armR(-76, 60, 6, -16, 84);
  mk(S2, {{0, a}, {.06f, a}, {.16f, b, 1}, {.24f, d, 2}, {.42f, S}}, {.14f}, .24f, 3.3f, 150, 14, 5, 0, 4.f, TR_RH).twoHand = true;
  a = S; a.tw(-60, -10, -8, 4).armR(10, 8, 10, -100, 84); b = S; b.tw(30, 14, 12, 18).armR(-90, 0, 2, -4, 90).legL(-58, 58, 6).legR(44, 14, 6);
  mk(S3, {{0, a}, {.08f, a}, {.16f, b, 1}, {.25f, b}, {.42f, S}}, {.15f}, .25f, 4.2f, 45, 19, 8, 0, 5.f, TR_RH).twoHand = true;
  a = S; a.tw(-20, -10, -10, 10).armR(-78, 20, 4, -8, 86); b = a; b.spin(400); c = S; c.spin(720); a.spin(-20);
  { auto& s = mk(S4, {{0, S}, {.08f, a}, {.40f, b, 0}, {.62f, c, 2}}, {.16f, .30f, .42f}, .48f, 3.5f, 360, 13, 9, 4, 3, TR_RH); s.twoHand = true; }
  a = S; a.tw(-20, -6, -4, -16).armR(-190, 6, 6, -40, 20).legL(-50, 60, 6).legR(4, 40, 6); b = S; b.tw(10, 6, 6, 36).armR(-62, -4, 4, -4, 84).legL(-66, 78, 8).legR(30, 40, 8);
  { auto& s = mk(SH1, {{0, S}, {.16f, a}, {.28f, b, 1}, {.42f, b}, {.64f, S}}, {.27f}, .42f, 3.8f, 90, 36, 7, 8, 5, TR_RH); s.twoHand = true; s.hop = 4.5f; }
  a = S; a.tw(-30, -20, -10, 20).armR(-40, 60, 10, -30, 110).legL(-60, 86, 8).legR(-10, 84, 8); b = a; b.tw(50, 20, 10, 20).armR(-46, -40, 6, -10, 110).spin(360); c = S; c.spin(360);
  mk(SH2, {{0, S}, {.12f, a}, {.34f, b, 1}, {.46f, b}, {.66f, c}}, {.26f}, .44f, 3.7f, 360, 26, 4, 10, 3, TR_RH).twoHand = true;
  a = P_air; a.tw(-50, -14, -14, 0).armR(-120, 50, 6, -30, 70); b = P_air; b.tw(40, 20, 20, 20).armR(-60, -30, 6, -6, 84);
  mk(SAIR, {{0, a}, {.13f, b, 1}, {.22f, b}, {.36f, P_air}}, {.11f}, .22f, 3.4f, 160, 16, 5, 5.5f, 5, TR_RH).twoHand = true;
  // ---- twin axes ----
  auto X = P_axes;
  a = X; a.tw(-54, -18, -14, 2).armR(-150, 30, 14, -50, 20).armL(-50, 0, 14, -70, 10); b = X; b.tw(40, 18, 16, 18).armR(-50, -34, 6, -8, 70).armL(-10, 30, 30, -60).legL(-40, 42, 8).legR(30, 24, 6);
  mk(A1, {{0, a}, {.05f, a}, {.13f, b, 1}, {.18f, b}, {.34f, X}}, {.115f}, .17f, 2.5f, 110, 13, 3.5f, 0, 4.5f, TR_RH);
  a = b; a.armL(-150, 30, 14, -50, 20); b = X; b.tw(-50, -18, -16, 18).armL(-50, -34, 6, -8, 70).armR(-10, 30, 30, -60, 10);
  mk(A2, {{0, a}, {.05f, a}, {.13f, b, 1}, {.18f, b}, {.34f, X}}, {.115f}, .17f, 2.5f, 110, 13, 3.5f, 0, 4.5f, TR_LH);
  a = X; a.tw(0, 0, 0, -10).armL(-90, 84, 10, -30, 80).armR(-90, 84, 10, -30, 80); b = X; b.tw(0, 0, 0, 22).armL(-76, -40, 4, -14, 84).armR(-70, -40, 4, -14, 84).legL(-50, 52, 6).legR(34, 24, 6);
  mk(A3, {{0, X}, {.09f, a}, {.18f, b, 1}, {.25f, b}, {.42f, X}}, {.16f}, .25f, 2.6f, 140, 22, 6, 0, 4.5f, TR_RH | TR_LH);
  a = X; a.tw(0, 0, 0, 14).armL(-86, 80, 8, -6, 84).armR(-86, 80, 8, -6, 84); b = a; b.spin(560); c = X; c.spin(720);
  { auto& s = mk(A4, {{0, X}, {.07f, a}, {.40f, b, 0}, {.60f, c, 2}}, {.13f, .22f, .31f, .40f}, .46f, 2.9f, 360, 11, 6, 3.5f, 4.5f, TR_RH | TR_LH); }
  a = X; a.tw(0, 0, 0, -26).armL(-196, 8, 10, -50, 10).armR(-196, 8, 10, -50, 10).legL(-60, 90, 6).legR(-20, 90, 6); b = X; b.tw(0, 0, 0, 44).armL(-56, -4, 6, -4, 76).armR(-56, -4, 6, -4, 76).legL(-74, 90, 12).legR(0, 80, 12);
  { auto& s = mk(AH1, {{0, X}, {.15f, a}, {.30f, a}, {.38f, b, 1}, {.50f, b}, {.70f, X}}, {.375f}, .50f, 3.0f, 160, 38, 9, 7, 6, TR_RH | TR_LH); s.hop = 6.5f; }
  a = P_air; a.tw(0, 0, 0, 0).armL(-150, 30, 14, -40, 20).armR(-150, 30, 14, -40, 20); b = P_air; b.tw(0, 0, 0, 26).armL(-40, -10, 6, -8, 70).armR(-40, -10, 6, -8, 70);
  mk(AAIR, {{0, a}, {.12f, b, 1}, {.20f, b}, {.34f, P_air}}, {.10f}, .20f, 2.7f, 140, 17, 5, 5.5f, 5, TR_RH | TR_LH);
  // axe throw
  a = X; a.tw(-50, -20, -14, -6).armR(-170, 20, 14, -70, 0); b = X; b.tw(36, 18, 16, 20).armR(-84, 0, 4, -4, 60);
  mk(THROW, {{0, X}, {.12f, a}, {.20f, b, 1}, {.30f, b}, {.46f, X}}, {.19f}, .32f, 0, 0, 24, 6, 3, 0, 0);
  // ---- war hammer: slow, enormous ----
  auto H = P_ham;
  a = H; a.tw(-72, -22, -18, 6).armR(-44, 84, 8, -30, 70); b = H; b.tw(50, 22, 18, 18).armR(-72, -34, 6, -6, 84).legL(-50, 50, 8).legR(36, 20, 8, 14); c = b; c.tw(70, 26, 22, 14).armR(-66, -60, 6, -20, 84);
  mk(H1, {{0, H}, {.17f, a}, {.29f, b, 1}, {.40f, c, 2}, {.62f, H}}, {.27f}, .39f, 3.2f, 170, 30, 11, 3, 4, TR_RH).twoHand = true;
  a = c; b = H; b.tw(-46, -20, -16, 10).armR(-80, 30, 6, -6, 84); d = b; d.tw(-66, -24, -20, 8).armR(-70, 66, 6, -16, 84);
  mk(H2, {{0, a}, {.10f, a}, {.23f, b, 1}, {.33f, d, 2}, {.56f, H}}, {.20f}, .33f, 3.2f, 170, 32, 11, 3, 4, TR_RH).twoHand = true;
  a = H; a.tw(-30, -10, -10, 14).armR(-76, 24, 4, -8, 86); b = a; b.spin(400); a.spin(-30); c = H; c.spin(360);
  mk(H3, {{0, H}, {.14f, a}, {.40f, b, 0}, {.62f, c, 2}}, {.28f}, .46f, 3.6f, 360, 38, 15, 7, 4, TR_RH).twoHand = true;
  a = H; a.tw(-10, -4, -4, -30).armR(-200, 6, 6, -50, 0).legL(-70, 80, 6).legR(-20, 84, 6); b = H; b.tw(6, 4, 4, 46).armR(-58, -4, 4, -4, 80).legL(-80, 96, 10).legR(6, 80, 10);
  { auto& s = mk(HH, {{0, H}, {.22f, a}, {.38f, a}, {.47f, b, 1}, {.66f, b}, {.90f, H}}, {.465f}, .66f, 4.2f, 360, 52, 13, 10, 6, TR_RH); s.twoHand = true; s.hop = 7.5f; }
  // ---- storm gauntlets: fastest, short range, chain lightning on finish ----
  auto V = P_glv;
  a = V; a.tw(-44, -14, -12, 12).armL(-90, 0, 4, -4).armR(-40, 0, 14, -118); mk(G1, {{0, V}, {.07f, a, 1}, {.11f, a}, {.24f, V}}, {.065f}, .10f, 2.2f, 80, 9, 2, 0, 5, TR_LH);
  a = V; a.tw(28, 18, 18, 14).armR(-90, 0, 4, -4).armL(-40, 0, 14, -118); mk(G2, {{0, V}, {.07f, a, 1}, {.11f, a}, {.24f, V}}, {.065f}, .10f, 2.2f, 80, 9, 2, 0, 5, TR_RH);
  a = V; a.tw(0, 0, 0, -10).armL(-60, 20, 14, -120).armR(-60, 20, 14, -120); b = V; b.tw(0, 0, 0, 20).armL(-88, -6, 4, -6).armR(-88, -6, 4, -6).legL(-56, 54, 6).legR(40, 16, 6);
  mk(G3, {{0, V}, {.08f, a}, {.16f, b, 1}, {.25f, b}, {.42f, V}}, {.15f}, .26f, 2.8f, 140, 24, 12, 3, 5, TR_RH | TR_LH);
  a = V; a.tw(-10, 0, 0, 30).armR(20, 10, 14, -80).armL(-40, 0, 14, -90).legL(-60, 90, 10).legR(-20, 88, 10); b = V; b.tw(20, 10, 10, -18).armR(-172, 0, 4, -10).armL(10, 20, 30, -40).legL(-60, 90, 6).legR(10, 14, 6).spin(360); c = V; c.spin(360);
  { auto& s = mk(GH, {{0, V}, {.10f, a}, {.28f, b, 1}, {.40f, b}, {.56f, c}}, {.18f, .28f}, .38f, 2.5f, 160, 16, 2, 11.5f, 5, TR_RH); s.hop = 9; }
  // ---- aerial dive and ground slam ----
  a = P_air; a.tw(0, 0, 0, -20).armL(-180, 10, 14, -50).armR(-180, 10, 14, -50).legL(-60, 100, 6).legR(-30, 100, 6); b = P_guard; b.tw(0, 0, 0, 46).armL(-44, -6, 8, -8).armR(-44, -6, 8, -8).legL(-90, 110, 16).legR(6, 96, 14);
  mk(DIVE, {{0, a}, {.10f, a}, {.18f, b, 1}, {.36f, b}, {.56f, G}}, {}, .4f, 4.5f, 360, 30, 8, 9, 0, TR_RH | TR_LH);
  mk(SLAMAB, {{0, G}, {.12f, a}, {.22f, b, 1}, {.40f, b}, {.60f, G}}, {}, .42f, 8.5f, 360, 28, 16, 9, 0, TR_RH | TR_LH);
  // ---- rune bow: draw, loose, recover ----
  auto W = P_bow; auto draw = [&](float lean, float pitch, float pull) { Pose p = W; p.tw(-62, -8, -4, lean); p.armL(-90 + pitch, 0, 2, -3, 0).armR(-84 + pitch, 38 * pull, 8, -146 * pull - 8); return p.legL(-30, 30, 10, 26).legR(26, 24, 10, -26); };
  a = draw(0, 0, 1); b = draw(-3, -2, .55f); b.s(RF, -70); 
  for (int id : {B1, B2}) mk(id, {{0, id == B1 ? W : b}, {.12f, a, 2}, {.15f, a}, {.19f, b, 1}, {.40f, W}}, {.155f}, .22f, 0, 0, 13, 4, 0, 0, 0);
  mk(B3, {{0, b}, {.14f, a, 2}, {.20f, a}, {.24f, b, 1}, {.50f, W}}, {.205f}, .30f, 0, 0, 12, 6, 2.6f, 0, 0);
  a = draw(-14, -10, 1); b = draw(-20, -12, .4f); b.s(RF, -60); { auto& s = mk(BH, {{0, W}, {.22f, a, 2}, {.40f, a}, {.45f, b, 1}, {.62f, b}, {.80f, W}}, {.41f}, .56f, 0, 0, 44, 10, 6, 0, 0); s.hop = 6.5f; }
  a = P_air; Pose q0 = draw(16, 22, 1); for (int k : {0, 1, 2, 3}) for (int x = 0; x < 3; x++) a.v[k * 3 + x] = q0.v[k * 3 + x]; for (int k = LA; k <= RH; k++) for (int x = 0; x < 3; x++) a.v[k * 3 + x] = q0.v[k * 3 + x]; mk(BAIR, {{0, P_air}, {.10f, a, 2}, {.20f, a}, {.34f, P_air}}, {.12f}, .19f, 0, 0, 13, 5, 0, 0, 0);
  // ---- katana: fast two-handed cuts and a drawing dash ----
  P_kat = P_guard; P_kat.tw(-34, 0, 4, 6).armR(-34, 10, 16, -66, 44).armL(-56, 0, 10, -56); auto J = P_kat;
  a = J; a.tw(-54, -18, -14, -4).armR(-152, 34, 10, -50, 30); b = J; b.tw(42, 18, 16, 20).armR(-56, -36, 6, -6, 84).legL(-46, 46, 8).legR(32, 20, 8); c = b; c.tw(54, 22, 18, 22).armR(-44, -52, 6, -14, 84);
  mk(K1, {{0, a}, {.04f, a}, {.115f, b, 1}, {.17f, c, 2}, {.32f, J}}, {.10f}, .16f, 3.0f, 130, 17, 4, 0, 5.f, TR_RH).twoHand = true;
  a = c; b = J; b.tw(-42, -18, -16, 2).armR(-122, 32, 6, -6, 84); d = b; d.tw(-56, -22, -18, 0).armR(-140, 54, 6, -12, 84);
  mk(K2, {{0, a}, {.03f, a}, {.11f, b, 1}, {.16f, d, 2}, {.31f, J}}, {.09f}, .155f, 3.0f, 130, 17, 4, 0, 5.f, TR_RH).twoHand = true;
  a = J; a.tw(-20, -10, -10, 14).armR(-80, 24, 4, -6, 86).legL(-50, 60, 8).legR(20, 40, 8); b = a; b.spin(380); c = J; c.spin(360);
  mk(K3, {{0, J}, {.06f, a}, {.24f, b, 0}, {.40f, c, 2}}, {.10f, .19f}, .27f, 3.2f, 360, 14, 6, 0, 4.f, TR_RH).twoHand = true;
  a = J; a.tw(-10, -4, -4, -20).armR(-196, 6, 6, -40, 20).legL(-56, 70, 6).legR(0, 50, 6); b = J; b.tw(8, 6, 6, 40).armR(-58, -4, 4, -4, 84).legL(-74, 86, 8).legR(22, 56, 8);
  mk(K4, {{0, a}, {.08f, a}, {.16f, b, 1}, {.27f, b}, {.46f, J}}, {.15f}, .28f, 3.3f, 80, 30, 9, 5, 5.f, TR_RH).twoHand = true;
  a = J; a.tw(-72, -22, -18, 26).armR(-14, -58, 10, -74, -40).armL(-20, 0, 12, -50).legL(-70, 84, 8).legR(20, 70, 8); b = J; b.tw(52, 22, 18, 12).armR(-84, 46, 4, -4, 84).legL(-60, 60, 8).legR(44, 16, 8);
  mk(KH, {{0, J}, {.14f, a}, {.22f, a}, {.29f, b, 1}, {.44f, b}, {.64f, J}}, {.25f, .31f}, .42f, 3.6f, 360, 34, 8, 4, 6, TR_RH);
  a = P_air; a.tw(-50, -14, -14, 0).armR(-140, 44, 6, -30, 60); b = P_air; b.tw(42, 20, 20, 20).armR(-58, -32, 6, -6, 84); mk(KAIR, {{0, a}, {.10f, b, 1}, {.19f, b}, {.32f, P_air}}, {.09f}, .19f, 3.1f, 150, 18, 5, 5.5f, 5, TR_RH).twoHand = true;
  // ---- twin pistols: aimed over any movement; heavy is a spinning volley ----
  P_gun = P_guard; P_gun.tw(-8, 2, 2, 5).armL(-40, -4, 8, -40).armR(-36, -4, 8, -42); P_gunAim.tw(0, 0, 0, 3).armL(-88, 3, 3, -4).armR(-88, 3, 3, -4);
  a = P_gun; a.tw(0, 0, 0, 12).armL(-86, 70, 6, -4).armR(-86, 70, 6, -4).legL(-40, 56, 10).legR(16, 44, 10); b = a; b.spin(560); c = P_gun; c.spin(720);
  mk(GUNH, {{0, P_gun}, {.08f, a}, {.50f, b, 0}, {.68f, c, 2}}, {.12f, .22f, .32f, .42f}, .54f, 2.2f, 360, 6, 5, 0, 0, 0);
  // ---- wardens ----
  auto E = P_enemy;
  a = E; a.tw(-52, -16, -12, 4).armR(-20, 40, 24, -118, 10); b = E; b.tw(34, 20, 18, 16).armR(-90, 0, 4, -4, 60).legL(-44, 42, 6).legR(34, 20, 6);
  mk(EJAB, {{0, E}, {.10f, a}, {.18f, b, 1}, {.32f, b}, {.60f, E}}, {.17f}, .6f, 2.0f, 80, 8, 4, 0, 3, TR_RH);
  a = E; a.tw(-70, -20, -14, -4).armR(-150, 40, 16, -60, 10); b = E; b.tw(40, 20, 16, 30).armR(-50, -20, 6, -6, 80).legL(-60, 66, 8).legR(30, 34, 8);
  mk(EHEAVY, {{0, E}, {.10f, a}, {.20f, b, 1}, {.44f, b}, {.80f, E}}, {.19f}, .8f, 2.6f, 120, 18, 10, 3, 4, TR_RH);
  mk(ESLASH1, {{0, X}, {.10f, a}, {.17f, b, 1}, {.24f, b}, {.42f, X}}, {.165f}, .42f, 2.2f, 100, 7, 3, 0, 6, TR_RH);
  a = b; a.armL(-150, 30, 14, -50, 20); b = X; b.tw(-50, -18, -16, 18).armL(-50, -34, 6, -8, 70);
  mk(ESLASH2, {{0, a}, {.10f, a}, {.17f, b, 1}, {.26f, b}, {.56f, X}}, {.165f}, .56f, 2.2f, 100, 9, 5, 0, 6, TR_LH);
  a = P_aim; b = P_aim; b.tw(-66, 0, 0, -8).armR(-96, 0, 2, -26, 92);
  mk(ESHOOT, {{0, P_spear}, {.10f, a}, {.14f, b, 1}, {.30f, a}, {.60f, P_spear}}, {.11f}, .6f, 0, 0, 12, 5, 0, 0, 0).twoHand = true;
  a = P_spear; a.tw(-70, -22, -16, 6).armR(-60, 80, 6, -30, 84); b = P_spear; b.tw(54, 24, 20, 16).armR(-76, -36, 6, -6, 86).legL(-46, 46, 10).legR(34, 20, 8);
  mk(ESWEEP, {{0, P_spear}, {.10f, a}, {.20f, b, 1}, {.40f, b}, {.74f, P_spear}}, {.18f}, .74f, 4.6f, 170, 18, 10, 3, 4, TR_RH).twoHand = true;
  a = P_spear; a.tw(-64, -10, -8, 0).armR(20, 8, 10, -104, 86); b = P_spear; b.tw(34, 16, 14, 22).armR(-90, 0, 2, -4, 90).legL(-66, 64, 6).legR(48, 12, 6);
  mk(ETHRUST, {{0, P_spear}, {.10f, a}, {.17f, b, 1}, {.34f, b}, {.66f, P_spear}}, {.16f}, .66f, 5.2f, 40, 20, 10, 0, 8, TR_RH).twoHand = true;
  a = P_spear; a.tw(0, 0, 0, -28).armR(-196, 8, 6, -40, 20).legL(-60, 90, 8).legR(-20, 90, 8); b = P_spear; b.tw(0, 0, 0, 44).armR(-58, -4, 4, -4, 84).legL(-86, 100, 14).legR(6, 86, 12);
  mk(ESLAM, {{0, P_spear}, {.10f, a}, {.22f, b, 1}, {.60f, b}, {1.0f, P_spear}}, {.21f}, 1.f, 4.0f, 360, 22, 12, 6, 0, TR_RH).twoHand = true;
  // long weapons: keep the shaft level even when the torso leans into the strike
  for (auto& s : ST) if (s.twoHand) for (auto& k : s.c.k) if (k.p.v[RH * 3] > 70 && k.p.v[3] > 0 && k.p.v[3] < 30) k.p.v[RH * 3] -= k.p.v[3] * 1.35f;
}
// Procedural locomotion. ph = stride phase, k = 0 walk .. 1 sprint, dir = leg yaw offset in degrees.
inline Pose runPose(const Pose& st, float ph, float k, float dir) {
  Pose p = st; float s = sinf(ph), c = cosf(ph), A = mix(20.f, 50.f, k), lean = mix(5.f, 17.f, k);
  p.tw(dir * .6f + s * 7 * k, -dir * .3f - s * 7, -dir * .3f - s * 9 * k, lean);
  auto leg = [&](float s, float c, float& t, float& sh) { t = -s * A - 10 - 8 * k; sh = 14 + mix(34.f, 86.f, k) * std::max(0.f, c) + 12 * std::max(0.f, -s); };
  float t, sh; leg(s, c, t, sh); p.legL(t, sh, 3); leg(-s, -c, t, sh); p.legR(t, sh, 3);
  p.v[P_HY] = fabsf(c) * .05f * k;
  Pose arms = p; arms.armL(s * 46 - 6, 4, 10, -74 + s * 14).armR(-s * 46 - 6, 4, 10, -74 - s * 14, 20);
  float w = k * .85f; for (int b = LA; b <= RH; b++) for (int q = 0; q < 3; q++) p.v[b * 3 + q] = mix(p.v[b * 3 + q], arms.v[b * 3 + q], w);
  return p;
}
