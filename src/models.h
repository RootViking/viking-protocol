// Weapon meshes, gripped along +Z at the hand.
#pragma once
#include "anim.h"
#include "mesh.h"
#include "warden.h"
enum Wpn { W_FISTS, W_STAFF, W_AXES, W_HAMMER, W_GAUNT, W_BOW, N_WPN };
inline Mesh axeMesh(int side) {
  Mesh m; float x = side * .232f, y = .90f; m.bone(side < 0 ? RH : LH); m.paint({.20f, .12f, .07f}, M_CLOTH); m.tube({{x, y, -.16f}, {x, y + .008f, .1f}, {x, y, .52f}}, {.015f, .014f, .015f}, 8, 1, {0, 1, 0});
  m.paint(GOLD, M_METAL); for (float z : {-.15f, .30f, .40f}) m.tube({{x, y, z}, {x, y, z + .02f}}, {.019f, .019f}, 8, 1, {0, 1, 0});
  m.paint({.66f, .72f, .74f}, M_METAL); m.blade({x, y, .47f}, {{0, .040f, -.030f}, {0, .040f, .040f}, {0, -.10f, .070f}, {0, -.215f, .085f}, {0, -.225f, -.03f}, {0, -.185f, -.16f}, {0, -.095f, -.050f}}, .011f);
  m.paint(JADE, M_GLOW); m.box({x, y - .065f, .475f}, {.0125f, .030f, .006f}); m.box({x, y - .065f, .455f}, {.0125f, .020f, .004f}); return m;
}
inline Mesh weaponMesh(int w) {
  Mesh m; float x = -.232f, y = .90f; m.bone(RH);
  if (w == W_STAFF) { m.paint({.10f, .085f, .075f}, M_CLOTH); m.tube({{x, y, -.82f}, {x, y, 0}, {x, y, 1.18f}}, {.016f, .018f, .016f}, 10, 1, {0, 1, 0}); m.paint(GOLD, M_METAL); for (float z : {-.80f, -.66f, -.12f, .12f, .96f, 1.10f}) m.tube({{x, y, z}, {x, y, z + .035f}}, {.024f, .024f}, 10, 1, {0, 1, 0}); m.paint(JADE, M_GLOW); m.tube({{x, y, 1.135f}, {x, y, 1.21f}, {x, y, 1.27f}}, {.022f, .026f, .004f}, 6, 1, {0, 1, 0}); m.tube({{x, y, -.91f}, {x, y, -.86f}, {x, y, -.80f}}, {.004f, .024f, .022f}, 6, 1, {0, 1, 0}); }
  if (w == W_AXES) { m = axeMesh(-1); Mesh l = axeMesh(1); int o = (int)m.v.size(); m.v.insert(m.v.end(), l.v.begin(), l.v.end()); for (auto q : l.i) m.i.push_back(q + o); }
  if (w == W_HAMMER) { m.paint({.17f, .11f, .07f}, M_CLOTH); m.tube({{x, y, -.52f}, {x, y, .84f}}, {.019f, .021f}, 10, 1, {0, 1, 0}); m.paint(GOLD, M_METAL); m.ball({x, y, -.54f}, {.034f, .034f, .034f}, 8, 5); for (float z : {-.10f, .20f, .62f}) m.tube({{x, y, z}, {x, y, z + .03f}}, {.028f, .028f}, 10, 1, {0, 1, 0}); m.paint({.36f, .39f, .41f}, M_METAL); Xf X = trans({x, y, .88f}); m.box(X, {.085f, .155f, .095f}); for (float s : {-1.f, 1.f}) { m.box(X * trans({0, s * .185f, 0}) * euler(s > 0 ? 0 : 180, 0, 0), {.100f, .036f, .110f}, .78f, .78f); m.paint(JADE, M_GLOW); m.box(X * trans({s * .086f, 0, 0}) * euler(45, 0, 0), {.004f, .045f, .045f}); m.paint({.36f, .39f, .41f}, M_METAL); } m.paint(GOLD, M_METAL); for (float s : {-1.f, 1.f}) m.box(X * trans({0, s * .135f, 0}), {.090f, .012f, .100f}); }
  if (w == W_BOW) { m.bone(LH); float X = .232f; for (float s : {-1.f, 1.f}) { std::vector<V3> P; std::vector<float> r; for (int k = 0; k <= 8; k++) { float t = k / 8.f; P.push_back({X, y - .02f - .12f * sinf(t * 2.4f) + .26f * t * t, s * (.06f + .70f * t)}); r.push_back(mix(.024f, .008f, t)); } m.paint({.13f, .10f, .09f}, M_CLOTH); m.tube(P, r, 7, 1.6f, {1, 0, 0}); m.paint(GOLD, M_METAL); for (int k : {1, 4, 7}) m.ball(P[k], {.026f, .022f, .018f}, 7, 4); m.paint(JADE, M_GLOW); m.tube({P[8], {X, y + .13f, 0}}, {.0035f, .0035f}, 4, 1, {1, 0, 0}); m.ball(P[8], {.016f, .016f, .022f}, 6, 4); } m.paint({.20f, .13f, .08f}, M_CLOTH); m.tube({{X, y - .015f, -.08f}, {X, y - .015f, .08f}}, {.027f, .027f}, 8, 1, {1, 0, 0}); }
  if (w == W_GAUNT) for (int s : {-1, 1}) { float X = s * .232f; m.bone(s < 0 ? RH : LH); m.paint({.42f, .45f, .47f}, M_METAL); m.box({X, .895f, .004f}, {.052f, .060f, .060f}, 1.1f, 1.1f); m.paint(GOLD, M_METAL); for (int k = 0; k < 3; k++) m.box(trans({X, .828f, -.036f + k * .038f}) * euler(180, 0, 0), {.014f, .024f, .014f}, .2f, .2f); m.bone(s < 0 ? RF : LF); m.paint({.30f, .32f, .34f}, M_METAL); m.box({X, 1.055f, 0}, {.064f, .080f, .066f}, 1.08f, 1.08f); m.paint({.45f, .85f, 1.f}, M_GLOW); m.box({X + s * .069f, 1.055f, 0}, {.004f, .058f, .009f}); m.box({X, 1.055f, .069f}, {.009f, .058f, .004f}); }
  return m;
}
