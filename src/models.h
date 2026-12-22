// Viking, the Wardens, the weapons and the three arenas, all generated from code.
#pragma once
#include "anim.h"
#include "mesh.h"
enum Kind { SENTRY, STALKER, LANCER, BULWARK, SHADE, ARCHON, HERO, N_KINDS };
struct Block { float x, z, hx, hz, y0, y1; };
static const Col GOLD{1.f, .74f, .30f}, INKC{.09f, .095f, .10f}, JADE{.15f, .95f, .68f}, EMBER{1.f, .26f, .12f};

inline void coatSkirt(Mesh& m, std::vector<Ring> R, float yTop, float yBot) { // cloth hangs from hips, follows both thighs and a tail bone
  size_t k = m.v.size(); m.loft(R, 24, false);
  for (; k < m.v.size(); k++) { auto& v = m.v[k]; float d = clampf((yTop - v.p.y) / (yTop - yBot), 0, 1); v.b[0] = HIPS;
    if (v.p.z < -.03f) { v.b[1] = TAIL; v.b[2] = (uint8_t)(255 * clampf(d * 1.3f, 0, 1)); } else { v.b[1] = v.p.x > 0 ? LT : RT; v.b[2] = (uint8_t)(255 * clampf((yTop + .02f - v.p.y) / .20f, 0, .96f) * clampf(fabsf(v.p.x) * 22, 0, 1)); } }
}
struct Look { Col coat, under, trim, plate; float wide = 1; float coatLen = .74f; bool hero = false; int kind = 0; };
inline Mesh humanoid(const Look& L) {
  Mesh m; float w = L.wide;
  // legs
  for (int s = -1; s <= 1; s += 2) {
    int T = s > 0 ? LT : RT, S = T + 1, F = T + 2; float x = .10f * s; m.paint(L.under, M_CLOTH);
    m.loft({{{x, .07f, -.005f}, .056f, .06f, .055f, S}, {{x, .18f, -.01f}, .058f, .058f, .066f, S}, {{x, .34f, -.012f}, .066f, .062f, .082f, S}, {{x, .47f, 0}, .062f, .066f, .064f, S, T, .25f}, {{x, .54f, .004f}, .066f, .072f, .062f, S, T, .5f}, {{x, .62f, 0}, .074f, .080f, .072f, T}, {{x, .80f, 0}, .094f, .100f, .092f, T}, {{x * .95f, .95f, 0}, .100f, .112f, .115f, T, HIPS, .4f}, {{x * .8f, 1.03f, 0}, .09f, .10f, .11f, HIPS}}, 14);
    m.paint({.05f, .052f, .056f}, M_CLOTH); m.bone(F); m.ball({x, .060f, .055f}, {.056f, .056f, .150f}, 12, 6); m.paint(L.hero ? Col{.02f, .02f, .02f} : L.plate, M_CLOTH); m.box(Xf(trans({x, .016f, .05f})), {.052f, .014f, .135f});
    if (!L.hero) { m.paint(L.plate, M_METAL); m.bone(S); m.box(trans({x, .53f, .066f}) * euler(-6, 0, 0), {.045f, .06f, .018f}, .6f, .6f); m.box(trans({x, .31f, .056f}), {.040f, .13f, .016f}, 1.15f, 1); }
  }
  // torso
  std::vector<Ring> TR = {{{0, .92f, 0}, .165f * w, .115f, .125f, HIPS, 0, 0, 2.5f}, {{0, 1.04f, 0}, .166f * w, .114f, .112f, HIPS, SPINE, .5f, 2.5f}, {{0, 1.15f, 0}, .168f * w, .118f, .112f, SPINE, 0, 0, 2.5f}, {{0, 1.28f, .004f}, .188f * w, .136f, .128f, SPINE, CHEST, .6f, 2.5f}, {{0, 1.40f, .006f}, .222f * w, .150f, .142f, CHEST, 0, 0, 2.6f}, {{0, 1.49f, 0}, .238f * w, .130f, .134f, CHEST, 0, 0, 2.6f}, {{0, 1.553f, -.005f}, .190f * w, .094f, .106f, CHEST, 0, 0, 2.3f}, {{0, 1.60f, -.008f}, .085f, .070f, .078f, CHEST, 0, 0, 2}};
  m.paint(L.coat, M_CLOTH); m.loft(TR, 26);
  auto front = [&](float x, float y) { for (size_t k = 0; k + 1 < TR.size(); k++) if (y <= TR[k + 1].c.y) { float t = clampf((y - TR[k].c.y) / (TR[k + 1].c.y - TR[k].c.y), 0, 1), rx = mix(TR[k].rx, TR[k + 1].rx, t), rz = mix(TR[k].rzf, TR[k + 1].rzf, t), e = mix(TR[k].e, TR[k + 1].e, t); return mix(TR[k].c.z, TR[k + 1].c.z, t) + rz * powf(std::max(0.f, 1 - powf(fabsf(x) / rx, e)), 1 / e); } return 0.f; };
  auto back = [&](float x, float y) { for (size_t k = 0; k + 1 < TR.size(); k++) if (y <= TR[k + 1].c.y) { float t = clampf((y - TR[k].c.y) / (TR[k + 1].c.y - TR[k].c.y), 0, 1), rx = mix(TR[k].rx, TR[k + 1].rx, t), rz = mix(TR[k].rzb, TR[k + 1].rzb, t), e = mix(TR[k].e, TR[k + 1].e, t); return mix(TR[k].c.z, TR[k + 1].c.z, t) - rz * powf(std::max(0.f, 1 - powf(fabsf(x) / rx, e)), 1 / e); } return 0.f; };
  auto bodyBone = [&](float y) { if (y > 1.36f) m.bone(CHEST); else if (y > 1.2f) m.bone(SPINE, CHEST, clampf((y - 1.2f) / .14f, 0, 1)); else if (y > 1.08f) m.bone(SPINE); else m.bone(HIPS, SPINE, .5f); };
  auto strip = [&](auto xa, auto xb, float y0, float y1, float off, bool bk) { // cloth panel hugging the torso
    size_t s = m.i.size(); int n = 14, k0 = (int)m.v.size(), nx = 5;
    for (int q = 0; q <= n; q++) { float y = mix(y0, y1, q / (float)n); bodyBone(y); for (int j = 0; j < nx; j++) { float x = mix(xa(y), xb(y), j / (nx - 1.f)); m.vert({x, y, bk ? back(x, y) - off : front(x, y) + off}); } }
    for (int q = 0; q < n; q++) for (int j = 0; j + 1 < nx; j++) { int a = k0 + q * nx + j; bool flip = (xb(y0 + .1f) < xa(y0 + .1f)) != bk; if (!flip) { m.tri(a, a + 1, a + nx); m.tri(a + 1, a + nx + 1, a + nx); } else { m.tri(a, a + nx, a + 1); m.tri(a + 1, a + nx, a + nx + 1); } }
    m.normals(s);
  };
  // arms
  for (int s = -1; s <= 1; s += 2) {
    int A = s > 0 ? LA : RA, F = A + 1, H = A + 2; float x = .232f * s * mix(1.f, w, .5f); m.paint(L.coat, M_CLOTH);
    m.loft({{{x, .965f, 0}, .050f, .054f, .050f, F}, {{x, 1.03f, 0}, .050f, .054f, .050f, F}, {{x, 1.15f, 0}, .055f, .058f, .056f, F, A, .15f}, {{x, 1.22f, -.004f}, .056f, .058f, .060f, F, A, .5f}, {{x, 1.30f, 0}, .062f, .066f, .064f, A}, {{x, 1.40f, 0}, .068f, .075f, .074f, A}, {{x * .97f, 1.48f, 0}, .067f, .080f, .080f, A, CHEST, .3f}, {{x * .88f, 1.535f, -.002f}, .052f, .066f, .070f, A, CHEST, .55f}, {{x * .74f, 1.560f, -.004f}, .025f, .035f, .04f, CHEST}}, 14);
    m.bone(H); m.paint(L.hero ? Col{.74f, .50f, .34f} : Col{.10f, .10f, .11f}, L.hero ? M_SKIN : M_CLOTH);
    m.ball({x, .905f, .006f}, {.038f, .056f, .050f}, 10, 6); m.ball({x - s * .026f, .915f, .040f}, {.016f, .034f, .018f}, 7, 4);
    for (int f = 0; f < 4; f++) m.ball({x + s * .008f, .872f + f * .001f, -.026f + f * .021f}, {.030f, .018f, .012f}, 7, 4);
    if (L.hero) { m.paint({.03f, .03f, .034f}, M_CLOTH); m.loft({{{x, .950f, 0}, .046f, .049f, .046f, F}, {{x, .972f, 0}, .046f, .049f, .046f, F}}, 14, false); m.paint(GOLD, M_METAL); m.bone(F); m.box({x + s * .050f, .985f, 0}, {.006f, .007f, .007f}); }
    else { m.paint(L.plate, M_METAL); m.bone(A, CHEST, .3f); float ps = L.kind == BULWARK || L.kind == ARCHON ? 1.5f : L.kind == STALKER ? .7f : 1;
      for (int q = 0; q < 3; q++) m.box(trans({x + s * (.012f + q * .014f) * ps, 1.545f - q * .052f * ps, 0}) * euler(0, 0, s * -(24.f + q * 16)), {.085f * ps, .014f, .092f * ps * (1 - q * .08f)}, .86f, .86f);
      m.bone(F); m.box({x + s * .050f, 1.09f, 0}, {.012f, .085f, .046f}, 1.1f, 1.1f); m.paint(L.trim, M_GLOW); m.box({x + s * .064f, 1.09f, 0}, {.003f, .06f, .006f}); }
  }
  // coat
  m.paint(L.coat, M_CLOTH); float cb = L.coatLen;
  coatSkirt(m, {{{0, cb, -.01f}, .196f * w + (1 - cb) * .10f, .168f + (1 - cb) * .10f, .185f + (1 - cb) * .14f, 0, 0, 0, 2.3f}, {{0, mix(cb, 1.05f, .33f), -.005f}, .190f * w + (1 - cb) * .05f, .162f + (1 - cb) * .06f, .165f + (1 - cb) * .07f, 0, 0, 0, 2.4f}, {{0, mix(cb, 1.05f, .7f), 0}, .184f * w, .148f, .142f, 0, 0, 0, 2.5f}, {{0, 1.07f, 0}, .172f * w, .120f, .120f, 0, 0, 0, 2.5f}}, 1.05f, cb);
  if (L.hero) {
    auto vee = [](float y) { return clampf((y - 1.13f) * .22f, 0, .078f); };
    m.paint({.028f, .029f, .033f}, M_CLOTH); strip([&](float y) { return -vee(y) - .006f; }, [&](float y) { return vee(y) + .006f; }, 1.13f, 1.565f, .006f, false);
    m.paint({.15f, .155f, .165f}, M_CLOTH);
    for (float s : {-1.f, 1.f}) strip([&](float y) { return s * vee(y); }, [&](float y) { return s * (vee(y) + .070f * smooth((y - 1.12f) / .30f) * (y > 1.47f ? 1 - (y - 1.47f) * 3.f : 1)); }, 1.13f, 1.56f, .013f, false);
    m.paint({.36f, .37f, .39f}, M_METAL); for (float y : {1.20f, 1.30f, 1.40f, 1.50f}) { bodyBone(y); m.ball({0, y, front(0, y) + .010f}, {.007f, .007f, .004f}, 6, 3); }
    m.paint(GOLD, M_METAL); m.bone(CHEST); for (int k = 0; k < 6; k++) { float x = .098f + (k % 3) * .019f, y = 1.425f + (k / 3) * .019f; m.box({x, y, front(x, y) + .018f}, {.0068f, .0068f, .004f}); }
    // the same six squares, large, across the back
    for (int k = 0; k < 6; k++) { float x = -.058f + (k % 3) * .058f, y = 1.335f + (k / 3) * .058f; m.paint({1.f, .66f, .20f}, M_GLOW); m.box(trans({x, y, back(x, y) - .002f}), {.021f, .021f, .004f}); }
    m.paint({.028f, .029f, .033f}, M_CLOTH); m.loft({{{0, 1.545f, 0}, .092f, .094f, .086f, CHEST}, {{0, 1.585f, .004f}, .080f, .088f, .076f, CHEST}, {{0, 1.625f, .000f}, .074f, .076f, .074f, CHEST, HEAD, .3f}}, 16, false);
    m.paint(GOLD, M_METAL); m.bone(HIPS); m.box({0, 1.055f, .122f}, {.022f, .016f, .006f});
    // ---- head ----
    Col skin{.74f, .50f, .34f}; size_t k0 = m.v.size(); m.paint(skin, M_SKIN);
    m.loft({{{0, 1.53f, -.004f}, .062f, .06f, .064f, CHEST}, {{0, 1.60f, 0}, .058f, .056f, .062f, CHEST, HEAD, .6f}, {{0, 1.68f, -.006f}, .056f, .05f, .062f, HEAD}}, 14, false);
    k0 = m.v.size();
    m.loft({{{0, 1.652f, .040f}, .034f, .046f, .03f, HEAD}, {{0, 1.668f, .030f}, .052f, .064f, .05f, HEAD}, {{0, 1.695f, .016f}, .071f, .079f, .075f, HEAD, 0, 0, 2.5f}, {{0, 1.735f, .004f}, .080f, .090f, .092f, HEAD, 0, 0, 2.5f}, {{0, 1.775f, 0}, .083f, .091f, .101f, HEAD, 0, 0, 2.4f}, {{0, 1.815f, 0}, .083f, .091f, .106f, HEAD, 0, 0, 2.4f}, {{0, 1.86f, -.002f}, .082f, .087f, .106f, HEAD, 0, 0, 2.3f}, {{0, 1.90f, -.006f}, .071f, .070f, .092f, HEAD}, {{0, 1.93f, -.01f}, .042f, .040f, .056f, HEAD}}, 26);
    for (; k0 < m.v.size(); k0++) { auto& v = m.v[k0]; float t = clampf((v.p.y - 1.745f) / .10f, 0, 1) * clampf((.040f - v.p.z) / .02f, 0, 1); v.c[0] *= 1 - t * .80f; v.c[1] *= 1 - t * .76f; v.c[2] *= 1 - t * .70f; }
    m.bone(HEAD); m.paint(skin, M_SKIN); m.tube({{0, 1.818f, .088f}, {0, 1.785f, .103f}, {0, 1.762f, .114f}, {0, 1.752f, .098f}}, {.009f, .011f, .0165f, .012f}, 8, 1, {1, 0, 0}); m.ball({.013f, 1.757f, .098f}, {.009f, .008f, .010f}, 7, 4); m.ball({-.013f, 1.757f, .098f}, {.009f, .008f, .010f}, 7, 4);
    for (float s : {-1.f, 1.f}) { m.ball({s * .088f, 1.778f, -.008f}, {.011f, .031f, .020f}, 9, 6); m.ball({s * .046f, 1.750f, .064f}, {.026f, .022f, .020f}, 10, 6); }
    m.paint({.42f, .22f, .17f}, M_SKIN); m.box({0, 1.716f, .0925f}, {.021f, .0035f, .004f});
    Col hair{.075f, .062f, .055f}; m.paint(hair, M_HAIR);
    m.loft({{{0, 1.858f, -.016f}, .086f, .074f, .098f, HEAD, 0, 0, 2.3f}, {{0, 1.900f, -.018f}, .083f, .078f, .094f, HEAD, 0, 0, 2.3f}, {{0, 1.940f, -.022f}, .066f, .066f, .080f, HEAD}, {{0, 1.962f, -.028f}, .034f, .036f, .046f, HEAD}}, 22);
    for (int k = 0; k < 11; k++) { float u = (k - 5) / 5.f, x = u * .068f, j = (k * 37 % 7) * .0016f, h = 1 - u * u * .55f; m.tube({{x * .92f, 1.876f + .012f * h, .070f - .030f * u * u}, {x, 1.918f + .026f * h + j, .052f - .03f * u * u}, {x * 1.06f, 1.932f + .034f * h, -.005f}, {x * 1.0f, 1.918f + .030f * h - j, -.062f}, {x * .9f, 1.872f + .010f * h, -.112f}, {x * .8f, 1.835f, -.120f}}, {.006f, .0125f, .0145f, .0135f, .010f, .003f}, 6, .75f, {1, 0, 0}); }
    for (float s : {-1.f, 1.f}) { m.tube({{s * .003f, 1.739f, .100f}, {s * .022f, 1.737f, .099f}, {s * .040f, 1.722f, .089f}, {s * .050f, 1.698f, .080f}}, {.005f, .0085f, .007f, .002f}, 6, 1, {0, 1, .1f}); m.tube({{s * .014f, 1.836f, .096f}, {s * .038f, 1.843f, .092f}, {s * .064f, 1.832f, .074f}}, {.005f, .0065f, .002f}, 6, 1, {0, 1, 0}); }
    m.tube({{0, 1.704f, .0955f}, {0, 1.690f, .098f}, {0, 1.672f, .096f}}, {.004f, .009f, .018f}, 7, .6f, {1, 0, 0});
    m.loft({{{0, 1.530f, .100f}, .004f, .004f, .004f, HEAD}, {{0, 1.562f, .096f}, .020f, .016f, .016f, HEAD}, {{0, 1.600f, .086f}, .035f, .028f, .026f, HEAD}, {{0, 1.640f, .076f}, .045f, .034f, .034f, HEAD}, {{0, 1.672f, .066f}, .043f, .034f, .032f, HEAD}, {{0, 1.692f, .062f}, .026f, .028f, .02f, HEAD}}, 14);
    for (int k = 0; k < 9; k++) { float u = (k - 4) / 4.f; float j = (k * 53 % 9) * .003f; m.tube({{u * .040f, 1.676f, .092f - .022f * u * u}, {u * .044f, 1.632f, .108f - .028f * u * u}, {u * .030f, 1.580f + j, .112f - .02f * u * u}, {u * .012f, 1.538f + j, .106f}}, {.004f, .0085f, .0075f, .0015f}, 5, .8f, {1, 0, 0}); }
    // shades
    for (float s : {-1.f, 1.f}) { Xf X = trans({s * .042f, 1.803f, .1005f}) * euler(-3, s * 13, 0); m.paint(GOLD, M_METAL); m.box(X * trans({0, 0, -.003f}), {.0385f, .0245f, .0035f}, 1.02f, 1); m.paint({.01f, .05f, .04f}, M_LENS); m.box(X * trans({0, 0, .001f}), {.0345f, .0205f, .0035f}, 1.02f, 1); m.paint(GOLD, M_METAL); m.box(trans({s * .0915f, 1.813f, .040f}) * euler(0, s * -5, 0), {.0032f, .0065f, .056f}); m.box({s * .088f, 1.812f, .091f}, {.007f, .009f, .006f}); }
    m.box({0, 1.813f, .106f}, {.011f, .0035f, .003f});
  } else {
    int K = L.kind; Col bone{.90f, .87f, .80f};
    m.paint(L.trim, M_GLOW); m.bone(CHEST); for (int q = 0; q < 3; q++) { float y = 1.28f + q * .07f; bodyBone(y); m.box({0, y, front(0, y) + .012f}, {.034f - q * .008f, .006f, .004f}); }
    m.paint(L.plate, M_METAL); m.bone(CHEST); for (float s : {-1.f, 1.f}) m.box(trans({s * .088f * w, 1.425f, front(.088f * w, 1.42f) + .008f}) * euler(-4, s * 20, s * 8), {.074f * w, .070f, .016f}, .9f, .7f);
    m.bone(HIPS); m.box({0, 1.055f, .122f}, {.05f, .022f, .010f}); m.paint(L.coat, M_CLOTH);
    m.loft({{{0, 1.54f, -.01f}, .125f, .110f, .112f, CHEST}, {{0, 1.60f, -.01f}, .098f, .094f, .095f, CHEST, HEAD, .3f}, {{0, 1.66f, -.01f}, .088f, .080f, .094f, HEAD, CHEST, .3f}}, 18, false);
    float hs = K == BULWARK || K == ARCHON ? 1.12f : 1; m.paint(K == SHADE ? Col{.16f, .15f, .17f} : L.coat, M_CLOTH);
    m.loft({{{0, 1.655f, -.015f}, .080f * hs, .060f, .088f, HEAD}, {{0, 1.72f, -.012f}, .096f * hs, .078f, .108f, HEAD}, {{0, 1.80f, -.010f}, .102f * hs, .084f, .118f, HEAD}, {{0, 1.88f, -.014f}, .092f * hs, .080f, .112f, HEAD}, {{0, 1.94f, -.026f}, .056f * hs, .052f, .078f, HEAD}, {{0, 1.965f, -.045f}, .016f, .016f, .024f, HEAD}}, 20);
    m.paint(bone, M_MASK); float nar = K == STALKER || K == SHADE ? .84f : K == BULWARK ? 1.12f : 1, chin = K == STALKER ? 1.615f : K == BULWARK ? 1.665f : 1.645f;
    m.loft({{{0, chin, .078f}, .016f * nar, .020f, .02f, HEAD}, {{0, 1.69f, .062f}, .050f * nar, .046f, .02f, HEAD}, {{0, 1.75f, .050f}, .068f * nar, .062f, .02f, HEAD}, {{0, 1.81f, .046f}, .073f * nar, .064f, .02f, HEAD}, {{0, 1.87f, .044f}, .062f * nar, .056f, .02f, HEAD}, {{0, 1.905f, .040f}, .034f * nar, .036f, .02f, HEAD}}, 22);
    m.bone(HEAD); m.paint(L.trim, M_GLOW);
    if (K == SENTRY) m.box({0, 1.795f, .1095f}, {.0045f, .046f, .005f});
    if (K == STALKER) for (float s : {-1.f, 1.f}) m.box(trans({s * .026f, 1.80f, .104f}) * euler(0, 0, s * 28), {.019f, .004f, .005f});
    if (K == LANCER) m.ball({0, 1.82f, .106f}, {.017f, .017f, .009f}, 10, 5);
    if (K == BULWARK) m.box({0, 1.80f, .108f}, {.054f, .0055f, .008f});
    if (K == SHADE) for (int q = -1; q <= 1; q++) m.box({q * .024f, 1.79f, .107f - abs(q) * .005f}, {.0035f, .030f, .005f});
    if (K == ARCHON) { m.box({0, 1.80f, .110f}, {.0045f, .060f, .005f}); m.box({0, 1.82f, .108f}, {.042f, .0045f, .006f}); }
    m.paint(L.plate, M_METAL);
    if (K == STALKER) for (float s : {-1.f, 1.f}) m.box(trans({s * .100f, 1.90f, -.05f}) * euler(-46, 0, s * -16), {.006f, .12f, .028f}, .5f, .15f);
    if (K == LANCER) m.box(trans({0, 1.98f, -.03f}) * euler(-14, 0, 0), {.008f, .11f, .075f}, .6f, .35f);
    if (K == BULWARK) { m.box({0, 1.905f, .02f}, {.094f, .034f, .095f}, .7f, .7f); m.box({0, 1.86f, .105f}, {.090f, .018f, .016f}); for (float s : {-1.f, 1.f}) m.box(trans({s * .105f, 1.78f, .03f}), {.014f, .09f, .05f}, 1, 1.2f); }
    if (K == ARCHON) for (int q = 0; q < 9; q++) { float a = (q - 4) * .42f; m.paint(q & 1 ? L.plate : GOLD, M_METAL); m.box(trans({sinf(a) * .135f, 1.97f + .06f * cosf(a * .9f), -.05f - .05f * cosf(a)}) * euler(-20, 0, -a * D2R * 0 - sinf(a) * 38), {.012f, .15f - fabsf(a) * .035f, .010f}, .1f, .3f); }
    // weapons are part of the body mesh, gripped along +Z at the hand
    float hx = .232f * mix(1.f, w, .5f), hy = .90f;
    if (K == SENTRY) { m.bone(RH); m.paint({.16f, .16f, .17f}, M_METAL); m.tube({{-hx, hy, -.12f}, {-hx, hy, .10f}, {-hx, hy, .62f}}, {.014f, .016f, .021f}, 8, 1, {0, 1, 0}); m.paint(L.trim, M_GLOW); for (float z : {.26f, .38f, .50f}) m.box({-hx, hy, z}, {.024f, .024f, .010f}); }
    if (K == STALKER || K == SHADE) for (int s : {-1, 1}) { m.bone(s < 0 ? RH : LH); m.paint({.50f, .53f, .56f}, M_METAL); m.blade({s * hx, hy, 0}, {{0, .022f, .06f}, {0, .030f, .34f}, {0, -.010f, .62f}, {0, -.026f, .34f}, {0, -.022f, .06f}}, .006f); m.paint(L.trim, M_GLOW); m.box({s * hx, hy, .052f}, {.010f, .042f, .008f}); m.paint({.10f, .10f, .11f}, M_CLOTH); m.tube({{s * hx, hy, -.10f}, {s * hx, hy, .05f}}, {.014f, .014f}, 7, 1, {0, 1, 0}); }
    if (K == LANCER || K == ARCHON) { float q = K == ARCHON ? 1.25f : 1; m.bone(RH); m.paint({.14f, .14f, .15f}, M_METAL); m.tube({{-hx, hy, -.95f}, {-hx, hy, 0}, {-hx, hy, 1.0f * q}}, {.014f, .017f, .017f}, 8, 1, {0, 1, 0});
      m.paint(K == ARCHON ? GOLD : L.plate, M_METAL); m.blade({-hx, hy, 1.0f * q}, K == ARCHON ? std::vector<V3>{{0, .02f, -.06f}, {0, .17f, .02f}, {0, .15f, .30f}, {0, .0f, .62f}, {0, -.05f, .28f}, {0, -.03f, -.06f}} : std::vector<V3>{{0, .03f, 0}, {0, .055f, .10f}, {0, 0, .36f}, {0, -.055f, .10f}, {0, -.03f, 0}}, .012f); m.paint(L.trim, M_GLOW); m.ball({-hx, hy, .97f * q}, {.034f, .034f, .034f}, 8, 5); m.ball({-hx, hy, -.95f}, {.024f, .024f, .024f}, 8, 5); }
    if (K == BULWARK) { m.bone(RH); m.paint({.15f, .15f, .16f}, M_METAL); m.tube({{-hx, hy, -.16f}, {-hx, hy, .62f}}, {.018f, .020f}, 8, 1, {0, 1, 0}); m.paint(L.plate, M_METAL); m.box({-hx, hy, .68f}, {.075f, .115f, .080f}); m.paint(L.trim, M_GLOW); m.box({-hx, hy, .68f}, {.078f, .018f, .055f});
      m.bone(LF); m.paint({.34f, .35f, .37f}, M_METAL); Xf X = trans({hx + .10f, 1.03f, 0}) * euler(0, 90, 0); // tower shield strapped to the forearm
      m.box(X, {.30f, .46f, .020f}, .86f, 1); m.paint(L.plate, M_METAL); for (float s : {-1.f, 1.f}) m.box(X * trans({s * .27f, 0, .022f}), {.024f, .45f, .012f}); m.box(X * trans({0, 0, .024f}), {.036f, .45f, .014f}); m.paint(L.trim, M_GLOW); m.box(X * trans({0, 0, .040f}) * euler(0, 0, 45), {.050f, .050f, .006f}); }
  }
  return m;
}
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
// ---- arenas. bone byte b=1 drops in from above, 0 rises from below; w = assembly delay ----
struct Arena { Mesh floor, body; std::vector<Block> blocks; std::vector<V3> pads, vents; bool spring = false; };
static const int N_ARENA = 4;
inline Arena makeArena(int id) {
  Arena A; Mesh &f = A.floor, &m = A.body; float HX = 20, HZ = 30;
  auto dl = [&](float r, int top = 0) { return [r, top](Mesh& q) { q.bone(0, top, clampf(r / 40, 0, 1)); }; };
  f.paint({.1f, .1f, .1f}, M_FLOOR);
  for (int i = -8; i < 8; i++) for (int j = -12; j < 12; j++) { float x = i * 2.5f + 1.25f, z = j * 2.5f + 1.25f; dl(sqrtf(x * x + z * z) + ((i * 7 + j * 13) & 3))(f); f.quad({x - 1.25f, 0, z + 1.25f}, {x + 1.25f, 0, z + 1.25f}, {x + 1.25f, 0, z - 1.25f}, {x - 1.25f, 0, z - 1.25f}); }
  Col st{.24f, .29f, .30f}, dk{.13f, .16f, .17f}, gl{1.f, .62f, .20f};
  // plinth edge
  dl(24)(m); m.paint(dk, M_STONE); for (float s : {-1.f, 1.f}) { m.box({s * (HX + .5f), -.6f, 0}, {.5f, .75f, HZ + 1}); m.box({0, -.6f, s * (HZ + .5f)}, {HX, .75f, .5f}); }
  auto block = [&](Block b) { A.blocks.push_back(b); dl(sqrtf(b.x * b.x + b.z * b.z) + 8, b.y0 > .1f)(m); float h = (b.y1 - b.y0) / 2, y = (b.y1 + b.y0) / 2; m.paint(st, M_STONE); m.box({b.x, y, b.z}, {b.hx, h, b.hz}); m.paint({.34f, .41f, .41f}, M_STONE); m.box({b.x, b.y1 - .05f, b.z}, {b.hx + .07f, .055f, b.hz + .07f});
    m.paint(gl, M_GLOW); float t = .022f; for (float s : {-1.f, 1.f}) { m.box({b.x + s * (b.hx + .06f), b.y1 - .15f, b.z}, {t, .022f, b.hz}); m.box({b.x, b.y1 - .15f, b.z + s * (b.hz + .06f)}, {b.hx, .022f, t}); } if (b.y0 > .1f) { m.paint(dk, M_STONE); m.box(trans({b.x, b.y0 - .35f, b.z}) * euler(180, 0, 0), {b.hx * .8f, .35f, b.hz * .8f}, .2f, .2f); } };
  if (id == 0) for (Block b : {Block{-11, 8, 2.5f, 2.5f, 0, 1.25f}, {-13.5f, 14.5f, 2, 3, 2.3f, 2.85f}, {12, -10, 3, 2.2f, 0, 1.4f}, {14, -16.5f, 2.2f, 2.4f, 2.5f, 3.05f}, {11, 14, 2, 2, 0, 1.1f}, {-10, -15, 2.4f, 2.4f, 0, 1.3f}, {0, -22, 4, 1.8f, 1.9f, 2.4f}}) block(b);
  if (id == 1) for (Block b : {Block{0, 0, 3.2f, 3.2f, 0, .9f}, {-12, 0, 1.6f, 5, 0, 1.3f}, {12, 0, 1.6f, 5, 0, 1.3f}, {0, 13, 5, 1.6f, 2.1f, 2.6f}, {0, -13, 5, 1.6f, 2.1f, 2.6f}, {-12, 18, 2.2f, 2.2f, 0, 1.4f}, {12, -18, 2.2f, 2.2f, 0, 1.4f}, {12, 18, 2.2f, 2.2f, 2.6f, 3.1f}, {-12, -18, 2.2f, 2.2f, 2.6f, 3.1f}}) block(b);
  if (id == 2) for (Block b : {Block{-9, 9, 1.1f, 1.1f, 0, 3.4f}, {9, 9, 1.1f, 1.1f, 0, 3.4f}, {-9, -9, 1.1f, 1.1f, 0, 3.4f}, {9, -9, 1.1f, 1.1f, 0, 3.4f}, {0, 17, 4, 2.4f, 0, 1.2f}, {0, -17, 4, 2.4f, 0, 1.2f}, {-14.5f, 0, 2, 3.4f, 2, 2.55f}, {14.5f, 0, 2, 3.4f, 2, 2.55f}}) block(b);
  if (id == 1) A.pads = {{7, 0, 9}, {-7, 0, 9}, {7, 0, -9}, {-7, 0, -9}};
  if (id == 0) A.pads = {{-7.5f, 0, 14}, {8.5f, 0, -16}};
  if (id == 2) A.spring = true;
  if (id == 3) { for (Block b : {Block{-10, 0, 2.4f, 2, 0, 1.15f}, {10, 0, 2.4f, 2, 0, 1.15f}, {0, 16, 3, 2, 0, 1.3f}, {0, -16, 3, 2, 0, 1.3f}, {-14, 15, 2.2f, 2.2f, 2.2f, 2.75f}, {14, -15, 2.2f, 2.2f, 2.2f, 2.75f}, {14, 15, 1.5f, 1.5f, 0, 2.4f}, {-14, -15, 1.5f, 1.5f, 0, 2.4f}}) block(b); A.vents = {{-5, 0, 7}, {5, 0, -7}, {5, 0, 8}, {-5, 0, -8}, {0, 0, 0}}; }
  for (auto& p : A.pads) { dl(20)(m); m.paint(st, M_STONE); for (int k = 0; k < 8; k++) { float a = k * PI / 4; m.box(trans(p + V3{sinf(a) * 1.0f, .03f, cosf(a) * 1.0f}) * euler(0, a / D2R, 0), {.36f, .05f, .10f}); } }
  for (auto& p : A.vents) { dl(20)(m); m.paint(dk, M_STONE); for (int k = 0; k < 12; k++) { float a = k * PI / 6; m.box(trans(p + V3{sinf(a) * 1.35f, .03f, cosf(a) * 1.35f}) * euler(0, a / D2R, 0), {.30f, .06f, .14f}); } m.paint({1.f, .30f, .08f}, M_GLOW); for (int k = -2; k <= 2; k++) m.box(p + V3{k * .42f, .012f, 0}, {.05f, .012f, sqrtf(1.3f - k * k * .1764f)}); }
  // braziers every 9 m
  for (int k = -3; k <= 3; k++) for (float s : {-1.f, 1.f}) { float x = s * 18.9f, z = k * 9.f; dl(fabsf(z) + 14)(m); m.paint(dk, M_STONE); m.box({x, .5f, z}, {.22f, .5f, .22f}, .6f, .6f); m.paint({.55f, .38f, .16f}, M_METAL); m.box({x, 1.12f, z}, {.26f, .13f, .26f}, 1.5f, 1.5f); m.paint({1.f, .55f, .15f}, M_GLOW); m.box({x, 1.24f, z}, {.32f, .02f, .32f}); }
  if (id == 0) { // the Longhouse: ribs of an overturned longship
    for (int k = -4; k <= 4; k++) for (float s : {-1.f, 1.f}) {
      float z = k * 7.5f; dl(10 + fabsf(z) * .7f, 1)(m); std::vector<V3> P, Q; std::vector<float> r, q; for (int j = 0; j <= 14; j++) { float t = j / 14.f, a = t * 1.5f; P.push_back({s * (22.8f * powf(cosf(a), .62f) + .0f), 23.5f * sinf(a) - .8f, z}); r.push_back(mix(1.05f, .5f, t)); Q.push_back(P.back() + V3{-s * mix(.98f, .42f, t) * cosf(a * .8f), -mix(.0f, .55f, t), 0}); q.push_back(.045f); }
      m.paint(st, M_STONE); m.tube(P, r, 4, 1, {0, 0, 1}); m.paint(gl, M_GLOW); m.tube(Q, q, 4, 1, {0, 0, 1});
    }
    m.paint(dk, M_STONE); for (float s : {-1.f, 1.f}) for (int j = 1; j < 6; j++) { float a = j * .235f; dl(26 + j * 2.f, 1)(m); m.box(trans({s * 23.2f * powf(cosf(a), .62f), 23.8f * sinf(a) - .8f, 0}) * euler(0, 0, s * a * 50), {.12f, .55f, 31}); }
    dl(38, 1)(m); m.paint(st, M_STONE); m.box({0, 23.2f, 0}, {.9f, .7f, 33});
  }
  if (id == 1) { // the Crossing: a rainbow-bridge ring of standing stones under open sky
    for (int k = 0; k < 26; k++) { float a = k * 2 * PI / 26, h = 5 + (k * 7 % 5) * 1.5f; V3 p{sinf(a) * 25.5f, 0, cosf(a) * 35.5f}; dl(12 + k * .8f)(m); m.paint(st, M_STONE); Xf X = trans({p.x, h - 1, p.z}) * euler(0, a / D2R, (k % 3 - 1) * 2.f); m.box(X, {1.3f, h, .6f}, .72f, .72f); m.paint(k & 1 ? gl : JADE, M_GLOW); m.box(X * trans({0, 0, -.63f}), {.05f, h * .7f, .02f}, 1, 1); for (int q = 0; q < 4; q++) m.box(X * trans({(q & 1 ? .2f : -.2f), -h * .45f + q * h * .3f, -.60f}) * euler(0, 0, q & 1 ? 40 : -40), {.24f, .035f, .02f}); }
    for (int r = 0; r < 3; r++) { dl(30 + r * 4.f, 1)(m); float R = 11 + r * 4.f; for (int k = 0; k < 24; k++) { float a = k * 2 * PI / 24; m.paint(r == 1 ? st : dk, M_STONE); Xf X = euler(12.f * (r - 1), 0, 10.f * (1 - r)) * trans({sinf(a) * R, 0, cosf(a) * R}) * euler(0, a / D2R, 0); X.t.y += 19 + r * 1.5f; m.box(X, {R * .122f, .35f, .5f}); if (k % 2) { m.paint(gl, M_GLOW); m.box(X * trans({0, -.36f, 0}), {R * .08f, .015f, .06f}); } } }
  }
  if (id == 2) { // the Root: a colossal tree growing through the hall
    for (float s : {-1.f, 1.f}) for (int k = 0; k < 7; k++) { dl(8 + k * 4.f, 0)(m); m.paint(Col{.22f, .19f, .16f}, M_STONE); float z = -27 + k * 9.f + s * 1.5f; std::vector<V3> P; std::vector<float> r; for (int j = 0; j <= 12; j++) { float t = j / 12.f; P.push_back({s * (24 - 17 * t * t + 1.3f * sinf(t * 7 + k)), -1 + 24 * powf(t, .75f), z + 3.f * sinf(t * 4.5f + k * 2)}); r.push_back(mix(1.7f, .30f, powf(t, .7f))); } m.tube(P, r, 8, 1, {0, 0, 1}); m.paint(k & 1 ? JADE : gl, M_GLOW); std::vector<V3> Q; std::vector<float> q; for (int j = 0; j <= 9; j++) { Q.push_back(P[j] + V3{-s * r[j] * .93f, 0, .25f * sinf(j * 1.4f)}); q.push_back(.05f); } m.tube(Q, q, 4, 1, {0, 0, 1}); }
    for (float s : {-1.f, 1.f}) { dl(34)(m); m.paint(Col{.20f, .175f, .15f}, M_STONE); std::vector<V3> P; std::vector<float> r; for (int j = 0; j <= 12; j++) { float t = j / 12.f; P.push_back({2.f * sinf(t * 5), -2 + 34 * t, s * (39 - 6 * t)}); r.push_back(7.5f - 4.2f * sinf(t * 2.6f)); } m.tube(P, r, 14, 1, {0, 0, 1}); }
  }
  if (id == 3) { // the Forge: hanging hammers, chains and a wheel over a furnace glow
    Col ir{.20f, .19f, .20f}, hot{1.f, .34f, .10f};
    for (int k = -3; k <= 3; k++) for (float s : {-1.f, 1.f}) { float z = k * 9.f + 4.5f, x = s * 23; dl(12 + fabsf(z) * .6f)(m); m.paint(ir, M_STONE); m.box({x, 8, z}, {1.5f, 9, 1.5f}, .8f, .8f); m.box({x, 17.6f, z}, {2.0f, .8f, 2.0f}); m.box({x, .8f, z}, {2.0f, 1.0f, 2.0f}); m.paint(hot, M_GLOW); for (int q = 0; q < 4; q++) m.box({x - s * 1.36f, 4.f + q * 3.f, z}, {.03f, .85f, .10f + q % 2 * .10f}); dl(26, 1)(m); m.paint(ir, M_STONE); m.box({s * 12, 18.3f, z}, {11, .4f, .5f}); }
    for (int k = 0; k < 6; k++) { float x = (k & 1 ? 1 : -1) * (6.5f + k % 3), z = -20 + k * 8.f, y = 11.5f + k % 3 * 1.6f; dl(32 + k, 1)(m); m.paint(ir, M_STONE); m.box({x, y, z}, {.9f, .85f, 1.7f}); m.box({x, y, z}, {.98f, .5f, .3f}); m.paint(hot, M_GLOW); m.box({x, y - .87f, z}, {.6f, .03f, 1.3f}); m.paint({.30f, .29f, .30f}, M_METAL); for (int q = 0; q < 14; q++) m.box(trans({x, y + 1.1f + q * .48f, z}) * euler(0, q & 1 ? 90 : 0, 0), {.16f, .26f, .05f}); }
    for (float s : {-1.f, 1.f}) { V3 c{0, 11, s * 36}; for (int r = 0; r < 2; r++) for (int k = 0; k < 24; k++) { float a = k * PI / 12, R = r ? 6.f : 10.5f; dl(34)(m); m.paint(r ? Col{.30f, .22f, .14f} : ir, M_STONE); m.box(trans(c + V3{sinf(a) * R, cosf(a) * R, 0}) * euler(0, 0, -a / D2R), {R * .135f, .7f, .8f}); if (!r && k % 2) m.box(trans(c + V3{sinf(a) * (R + 1), cosf(a) * (R + 1), 0}) * euler(0, 0, -a / D2R), {.6f, .8f, .7f}, .7f, 1); } for (int k = 0; k < 6; k++) { float a = k * PI / 6; m.paint(ir, M_STONE); m.box(trans(c) * euler(0, 0, a / D2R), {.35f, 10.2f, .4f}); } m.paint(hot, M_GLOW); m.ball(c, {2.2f, 2.2f, 1.0f}, 20, 9); }
  }
  // far silhouettes in the haze
  m.paint(dk, M_STONE); for (int k = 0; k < 34; k++) { float a = k * 2.4f, R = 58 + (k * 31 % 40), h = 12 + (k * 17 % 26); m.bone(0, 0, .5f); m.box(trans({sinf(a) * R, h - 18, cosf(a) * R}) * euler(0, k * 40.f, 0), {3.f + k % 4, h, 3.f + k % 3}, .55f, .55f); }
  return A;
}
