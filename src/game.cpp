// VIKING PROTOCOL: game simulation, camera, effects and the exported interface used by index.html.
#include "models.h"
#include "hero.h"
#include "render.h"
#include <emscripten.h>
#include <cstring>
EM_JS(void, ev, (int id, float a, float b), { if (globalThis.onGameEvent) globalThis.onGameEvent(id, a, b); });
enum Snd { WHOOSH, HIT, HITBIG, SHATTER, DODGE, JUMP, LAND, SLAM, SLOWON, SLOWOFF, ALERT, BOLT, HURT, CLANG, PERFECT, STEP, SPAWN, RAGE, PICKUP, ZAP, ROAR };
enum Ev { WAVE = 100, CLEAR, RUNES, OVER, UNLOCK, ARENA, BOSSNAME, REVIVE, KILLWORD };
enum Btn { B_LIGHT, B_HEAVY, B_JUMP, B_DODGE, B_SLOW, B_SHOCK, B_RAGE, B_NEXT, B_W0 = 10 };
enum Mode { TITLE, PLAY, RUNE, DEAD };
enum Rune { R_FURY, R_VIGOR, R_SWIFT, R_LEECH, R_STORM, R_HOURGLASS, R_QUAKE, R_EMBER, R_WARD, R_RISE, N_RUNES };
enum PState { P_MOVE, P_ATK, P_DODGE, P_HURT, P_DIVE, P_SLAMMING, P_DEADS };
enum EState { E_NONE, E_DROP, E_MOVE, E_ATK, E_HURT, E_AIR, E_DOWN, E_RISE, E_DYING };

struct Trail { V3 a[20], b[20]; float age[20]; int n = 0; };
struct Fighter {
  V3 p, v; float yaw = 0, hp = 0, maxhp = 1, t = 0, ph = 0, flash = 0, scale = 1, cd = 0, poise = 0, atkRate = 1, wind = .5f, tailX = 0, tailV = 0, tailZ = 0, lastYaw = 0, side = 1, bar = 0; bool splat = false; int st = 0, kind = 0, strike = -1, hitI = 0, chain = 0; bool ground = true, token = false, warned = false; V3 lunge;
  Pose cur, from; float bt = 1, bd = 1; Rig rig; Trail tr[4]; float shake = 0;
  void blend(float d) { from = cur; from.v[P_SPIN] = remainderf(from.v[P_SPIN], 360); from.v[P_FLIP] = remainderf(from.v[P_FLIP], 360); bt = 0; bd = d; }
  void setPose(const Pose& tgt, float dt) { bt += dt; cur = bt < bd ? lerpP(from, tgt, smooth(bt / bd)) : tgt; }
};
struct Part { V3 p, v; float life, max, size, grav, drag; Col c; int type; };
struct Shard { V3 p, v, ax; float a, av, size, life; Col c; int mat; };
struct Ringfx { V3 p; float r, vr, life, max, w; Col c; };
struct Bolt { V3 p, v; float life; bool mine; float dmg; bool big = false; };
struct Thrown { V3 p, v; float t = -1, a = 0; int back = 0; float hitCd[16] = {}; } thr;
struct Wave { V3 p; float r, max; bool live, hit; float dmg; };
struct Orb { V3 p; float t; };

static const int NE = 14;
static Renderer R; static Frame F; static Fighter pl, en[NE]; static Mesh heroLow; static int heroCast = 0, heroFull = 0; static Mesh body[N_KINDS], wpn[N_WPN], axe1, shardM; static Arena arenas[N_ARENA];
static std::vector<Part> parts; static std::vector<Shard> shards; static std::vector<Ringfx> rings; static std::vector<Bolt> bolts; static std::vector<Wave> bossW; static std::vector<Orb> orbs;
static float hud[32]; static int mode = TITLE, arena = 0, wave = 0, toSpawn = 0, weapon = 0, unlocks = 7, kills = 0, combo = 0, bestCombo = 0, queue[40], qn = 0, qi = 0, runes[N_RUNES], offer[3];
static float T = 0, asmT = 0, camYaw = PI, camPitch = .22f, camDist = 5.4f, shake = 0, stopT = 0, slowMo = 0, focus = 60, rage = 0, berserk = 0, shockCd = 0, comboT = 0, inter = 0, spawnT = 0, bufL = 0, bufH = 0, bufJ = 0, bufD = 0, iframes = 0, dodgeT = 0, coyote = 0, hurtV = 0, punch = 0, slowV = 0, fade = 1, fadeTo = 1, waveR = -1, waveK = 0, overT = 0, frameMs = 16, stepD = 0, lastLook = 9; static double score = 0;
static bool slowOn = false, paused = false, djump = false, touch = false, revived = false, bossWave = false, autoQ = true; static V3 mv, camAt, camEye, wavePos, dodgeDir; static int jumps = 0; static float titleA = 0; static int nextArena = -1; static float dbgY = 1.2f, dbgCam = 0, dbgPose = -1; static int dbgKind = -1;

static void light(V3 p, Col c, float i, float decay = 9) { int b = 0; for (int k = 1; k < 4; k++) if (F.L[k].i < F.L[b].i) b = k; F.L[b] = {p, c, i, decay}; }
static void part(V3 p, V3 v, float life, float size, Col c, int type = 0, float grav = 0, float drag = 1) { if (parts.size() < 900) parts.push_back({p, v, life, life, size, grav, drag, c, type}); }
static void ring(V3 p, float r, float vr, float life, float w, Col c) { rings.push_back({p, r, vr, life, life, w, c}); }
static void sparks(V3 p, V3 dir, int n, Col c, float sp) { for (int i = 0; i < n; i++) part(p, (dir * .8f + rndDir()) * rnd(sp * .3f, sp), rnd(.16f, .42f), rnd(.018f, .04f), c, 1, 13, 3); }
static void beam(V3 p, float h, float w, Col c, float a) { V3 r = norm(cross({0, 1, 0}, p - camEye)) * w; R.fxq.quad(p - r + V3{0, h, 0}, p + r + V3{0, h, 0}, p + r, p - r, c, a, 0, 3); }
static float groundAt(V3 p, float rad = .25f) { float g = 0; for (auto& b : arenas[arena].blocks) if (fabsf(p.x - b.x) < b.hx + rad && fabsf(p.z - b.z) < b.hz + rad && p.y > b.y1 - .45f) g = std::max(g, b.y1); return g; }
static bool collide(V3& p, float rad, float h) {
  bool hit = false; p.x = clampf(p.x, -18.2f, 18.2f); p.z = clampf(p.z, -28.6f, 28.6f);
  for (auto& b : arenas[arena].blocks) { float dx = p.x - b.x, dz = p.z - b.z, ox = b.hx + rad - fabsf(dx), oz = b.hz + rad - fabsf(dz); if (ox > 0 && oz > 0 && p.y < b.y1 - .45f && p.y + h > b.y0) { hit = true; if (ox < oz) p.x += dx > 0 ? ox : -ox; else p.z += dz > 0 ? oz : -oz; } }
  return hit;
}
static float dmgMul() { return (1 + .15f * runes[R_FURY]) * (berserk > 0 ? 1.7f : 1); }
static float spdMul() { return (1 + .08f * runes[R_SWIFT]) * (berserk > 0 ? 1.18f : 1); }
static Col wCol() { static const Col c[] = {{.55f, 1.f, .85f}, {.25f, 1.f, .7f}, {.5f, 1.f, .8f}, {1.f, .7f, .25f}, {.4f, .8f, 1.f}, {.45f, 1.f, .6f}}; return berserk > 0 ? Col{1.f, .62f, .18f} : c[weapon]; }
static V3 mid(const Fighter& f) { return f.p + V3{0, 1.15f * f.scale, 0}; }
static bool alive(const Fighter& e) { return e.st > E_NONE && e.st != E_DYING; }

static void shatter(Fighter& e, V3 imp) {
  static const Col cs[] = {{.72f, .70f, .65f}, {.38f, .39f, .41f}, {.20f, .20f, .22f}, {1.f, .26f, .12f}}; int n = e.kind == ARCHON ? 150 : 46;
  for (int i = 0; i < n && shards.size() < 420; i++) { int b = i % NB; V3 p = e.rig.w[b].t + rndDir() * (.12f * e.scale); int c = rand() % 10; c = c < 3 ? 0 : c < 6 ? 1 : c < 9 ? 2 : 3; shards.push_back({p, imp * rnd(.3f, 1.f) + rndDir() * rnd(1, 5) + V3{0, rnd(1, 5), 0}, rndDir(), rnd(0, 6), rnd(-14, 14), rnd(.05f, .15f) * e.scale, rnd(1.3f, 2.6f), cs[c], c == 3 ? M_GLOW : M_STONE}); }
  V3 m = mid(e); for (int i = 0; i < 26; i++) part(m + rndDir() * .4f, rndDir() * rnd(1, 5), rnd(.3f, .8f), rnd(.05f, .12f), i & 1 ? EMBER : GOLD, 0, -2, 2);
  part(m, {}, .22f, 1.9f * e.scale, EMBER); ring(m, .2f, 9, .3f, .1f, EMBER); light(m, EMBER, 9); ev(SHATTER, e.kind == ARCHON ? 1.5f : 1, 0); e.st = E_NONE;
  float ch = rnd(); if (e.kind == ARCHON || ch < .13f + (pl.hp < pl.maxhp * .4f ? .13f : 0)) orbs.push_back({m, 0});
}
static void addCombo() { combo++; comboT = 3.2f; bestCombo = std::max(bestCombo, combo); }
static bool boltFrom(V3 a, int skip, float dmg);
static void hitEnemy(int i, float dmg, V3 dir, float knock, float up, bool heavy, bool quiet = false) {
  Fighter& e = en[i]; if (!alive(e) || e.st == E_DROP) return; V3 c = mid(e);
  bool front = dot(fwd(e.yaw), dir) < -.25f;
  if (e.kind == BULWARK && front && !heavy && (e.st == E_MOVE || (e.st == E_ATK && e.t < .1f))) { ev(CLANG, 1, 0); sparks(c + dir * -.55f, dir * -1, 12, GOLD, 7); e.shake = .12f; stopT = std::max(stopT, .03f); e.v += dir * 1.5f; e.bar = 2; dmg *= .12f; e.hp -= dmg; if (e.hp > 0) return; }
  dmg *= dmgMul() * rnd(.92f, 1.08f); e.hp -= dmg; e.flash = 1; e.bar = 3; e.shake = .14f; score += dmg * (1 + combo * .05f); if (!quiet) addCombo(); focus = std::min(100.f, focus + (slowOn ? 0 : 1.6f)); if (berserk <= 0) rage = std::min(100.f, rage + dmg * .16f);
  V3 hp = c + dir * -.25f + rndDir() * .12f; sparks(hp, dir, heavy ? 22 : 12, wCol(), heavy ? 12 : 8); part(hp, {}, .11f, heavy ? 1.05f : .62f, wCol()); part(hp, {}, .07f, heavy ? .5f : .3f, {1, 1, 1}); if (heavy) ring(hp, .15f, 7, .2f, .06f, wCol());
  light(hp, wCol(), heavy ? 6 : 3.2f, 14); if (!quiet) { ev(heavy ? HITBIG : HIT, rnd(.92f, 1.1f), 0); stopT = std::max(stopT, heavy ? .085f : .045f); shake = std::max(shake, heavy ? .30f : .12f); punch = std::max(punch, heavy ? .8f : .3f); }
  if (runes[R_STORM] && !quiet && combo % std::max(4, 10 - 2 * runes[R_STORM]) == 0) boltFrom(c, i, 16 + 8 * runes[R_STORM]);
  bool boss = e.kind == ARCHON;
  if (e.hp <= 0) {
    e.token = false; kills++; score += (boss ? 2500 : 100) * (1 + combo * .05f); if (runes[R_LEECH]) pl.hp = std::min(pl.maxhp, pl.hp + 3.f * runes[R_LEECH]);
    bool last = qi >= qn; for (int k = 0; k < NE; k++) if (k != i && alive(en[k])) last = false;
    if (last || boss) { slowMo = std::max(slowMo, boss ? 1.6f : .9f); punch = 1.4f; }
    e.blend(.08f); e.st = E_DYING; e.t = heavy || boss ? .02f : .2f; if (boss) e.t = .5f; e.v = dir * (knock * .9f + 3) + V3{0, std::max(up * .6f, 3.5f), 0}; e.ground = false; stopT = std::max(stopT, heavy ? .11f : .07f); return;
  }
  float wt = boss ? 0 : e.kind == BULWARK ? .55f : 1; e.poise += dmg * (heavy ? 1.6f : 1);
  if (boss) { if (e.poise > e.maxhp * .16f) { e.poise = 0; e.blend(.06f); e.st = E_HURT; e.t = .9f; e.token = false; e.v = dir * 4; ev(ROAR, 1.3f, 0); } return; }
  if (e.kind == BULWARK && e.st == E_ATK && !heavy && e.poise < 40) return;
  e.poise = 0; e.token = false; e.v = dir * (knock * wt); if (up != 0) e.v.y = up * (wt < 1 ? .75f : 1);
  if (up > 2.5f || !e.ground) { if (up < 2.5f && up >= 0) e.v.y = 4.2f; e.blend(.07f); e.st = E_AIR; e.ground = false; e.t = 0; }
  else { e.blend(.05f); e.st = E_HURT; e.t = heavy ? .62f : .42f; e.side = -e.side; }
}
static bool boltFrom(V3 a, int skip, float dmg) { // chain lightning
  bool any = false; V3 from = a; bool used[NE] = {}; if (skip >= 0) used[skip] = true;
  for (int hop = 0; hop < 3 + runes[R_STORM]; hop++) {
    int b = -1; float bd = 6.5f; for (int k = 0; k < NE; k++) if (alive(en[k]) && !used[k]) { float d = len(mid(en[k]) - from); if (d < bd) { bd = d; b = k; } }
    if (b < 0) break; used[b] = true; V3 to = mid(en[b]), p = from; for (int s = 1; s <= 7; s++) { V3 q = mix(from, to, s / 7.f) + (s < 7 ? rndDir() * .28f : V3{}); V3 d = (q - p); part((p + q) * .5f, d * 7.f, .16f, .05f, {.45f, .85f, 1.f}, 5); p = q; }
    hitEnemy(b, dmg, norm(to - from + V3{0, .01f, 0}), 3, 0, false, true); light(to, {.4f, .8f, 1.f}, 5); from = to; any = true;
  }
  if (any) ev(ZAP, 1, 0); return any;
}
static void blast(V3 p, float rad, float dmg, float knock, float up, Col c, bool big) {
  for (int k = 0; k < NE; k++) if (alive(en[k])) { V3 d = en[k].p - p; float r = lenXZ(d); if (r < rad && fabsf(d.y) < 3) { d.y = 0; hitEnemy(k, dmg * (1 - .4f * r / rad), norm(d + V3{.001f, 0, 0}), knock, up, true, true); addCombo(); } }
  for (size_t k = 0; k < bolts.size(); k++) if (!bolts[k].mine && len(bolts[k].p - p) < rad) { bolts[k].mine = true; bolts[k].v = bolts[k].v * -1.4f; }
  V3 g = p; g.y = groundAt(p + V3{0, .3f, 0}) + .04f; ring(g, .3f, rad * 2.6f, .42f, .5f, c); ring(g, .1f, rad * 1.5f, .5f, .25f, {1, 1, 1}); part(p + V3{0, .4f, 0}, {}, .16f, std::min(rad * .32f, 1.9f), c); light(p + V3{0, 1, 0}, c, big ? 9 : 5, 7);
  for (int k = 0; k < (big ? 46 : 22); k++) { float a = rnd(0, 6.28f); V3 d{sinf(a), 0, cosf(a)}; part(g + d * rnd(.2f, rad * .4f), d * rnd(3, rad * 2) + V3{0, rnd(1, 7), 0}, rnd(.25f, .7f), rnd(.03f, .06f), k & 1 ? c : GOLD, 1, 14, 2); }
  for (int k = 0; k < (big ? 16 : 8); k++) { float a = rnd(0, 6.28f); V3 d{sinf(a), 0, cosf(a)}; if (shards.size() < 420) shards.push_back({g + d * rnd(.3f, 1.5f), d * rnd(2, 6) + V3{0, rnd(3, 8), 0}, rndDir(), 0, rnd(-10, 10), rnd(.05f, .13f), 1.4f, {.2f, .26f, .27f}, M_STONE}); }
  wavePos = p; waveR = 0; waveK = big ? 1.3f : .8f; shake = std::max(shake, big ? .7f : .4f); punch = std::max(punch, 1.f); stopT = std::max(stopT, .07f); ev(SLAM, big ? 1 : 1.25f, 0);
}
static void hurtPlayer(float d, V3 from, float knock) {
  if (mode != PLAY || pl.st == P_DEADS) return;
  if (iframes > 0) { if (pl.st == P_DODGE && dodgeT < .30f && slowMo < .1f) { slowMo = .55f; focus = std::min(100.f, focus + 22); rage = std::min(100.f, rage + 8); score += 150; ev(PERFECT, 1, 0); ring(mid(pl), .3f, 7, .4f, .08f, JADE); if (runes[R_WARD]) blast(pl.p, 4.f + runes[R_WARD], 14 * runes[R_WARD], 9, 5, JADE, false); iframes = std::max(iframes, .4f); } return; }
  d *= 1 + .045f * (wave - 1); if (berserk > 0) d *= .6f; pl.hp -= d; hurtV = 1; shake = std::max(shake, .45f); stopT = std::max(stopT, .06f); punch = 1; pl.flash = .8f; combo = 0; ev(HURT, 1, d); V3 k = pl.p - from; k.y = 0; k = norm(k + V3{.001f, 0, 0}); sparks(mid(pl), k, 14, EMBER, 8); light(mid(pl), EMBER, 5);
  if (pl.hp <= 0) {
    if (runes[R_RISE] > 0) { runes[R_RISE]--; pl.hp = pl.maxhp * .5f; iframes = 2; ev(REVIVE, 0, 0); blast(pl.p, 9, 40, 16, 9, GOLD, true); slowMo = 1; return; }
    pl.hp = 0; pl.blend(.12f); pl.st = P_DEADS; pl.t = 0; pl.v = k * 5 + V3{0, 5, 0}; pl.ground = false; slowMo = 1.6f; slowOn = false; overT = 0; return; }
  iframes = .55f; if (d >= 11 && pl.st != P_DIVE && pl.st != P_SLAMMING && berserk <= 0) { pl.blend(.05f); pl.st = P_HURT; pl.t = 0; pl.v = k * knock; pl.strike = -1; }
}
static int pickTarget(V3 dir, float maxD) {
  int b = -1; float bs = 1e9f; for (int k = 0; k < NE; k++) { auto& e = en[k]; if (!alive(e) || e.st == E_DROP) continue; V3 d = e.p - pl.p; float r = lenXZ(d); if (r > maxD || fabsf(d.y) > 3.4f) continue; float al = r > .1f ? (d.x * dir.x + d.z * dir.z) / r : 1; float s = r - al * 2.6f + (e.st == E_DOWN ? 2.5f : 0); if (s < bs) { bs = s; b = k; } } return b;
}
static void startStrike(int id) {
  Strike& s = ST[id]; V3 dir = lenXZ(mv) > .2f ? norm(mv) : fwd(pl.yaw); int t = pickTarget(dir, id == THROW ? 16 : id >= B1 && id <= BAIR ? 26 : 6.2f); pl.blend(.045f); pl.st = P_ATK; pl.strike = id; pl.t = 0; pl.hitI = 0; pl.lunge = {}; bufL = bufH = 0; for (auto& q : pl.tr) q.n = 0;
  float h = s.nh ? s.hit[0] : .15f; if (t >= 0) { V3 d = en[t].p - pl.p; float r = lenXZ(d); pl.yaw = atan2f(d.x, d.z); float want = std::max(1.05f, s.range * .55f) * (en[t].scale > 1.2f ? 1.3f : 1), gap = r - want; if (s.lunge > 0) pl.lunge = fwd(pl.yaw) * clampf(gap / h, -2.5f, 32); if (!pl.ground) pl.v.y = std::max(pl.v.y, clampf((en[t].p.y - pl.p.y) / h, -4, 9)); }
  else { pl.yaw = atan2f(dir.x, dir.z); pl.lunge = dir * s.lunge; }
  if (s.hop > 0 && pl.ground) { pl.v.y = s.hop; pl.ground = false; } if (!pl.ground && s.hop == 0) pl.v.y = std::max(pl.v.y, 1.5f); ev(WHOOSH, weapon == W_HAMMER ? .65f : weapon == W_STAFF ? .9f : rnd(1.05f, 1.25f), 0);
}
static void nextStrike(bool heavy) {
  static const int LI[N_WPN][6] = {{F1, F2, F3, F4, F5, -1}, {S1, S2, S3, S4, -1}, {A1, A2, A3, A4, -1}, {H1, H2, H3, -1}, {G1, G2, G1, G2, G3, -1}, {B1, B2, B3, -1}}; static const int AI[] = {FAIR, SAIR, AAIR, SAIR, FAIR, BAIR};
  int c = pl.st == P_ATK ? pl.chain : 0;
  if (!pl.ground && pl.p.y - groundAt(pl.p) > .5f) { if (heavy) { pl.blend(.08f); pl.st = P_DIVE; pl.t = 0; pl.v = fwd(pl.yaw) * 4 + V3{0, 4, 0}; bufH = 0; ev(WHOOSH, .6f, 0); int t = pickTarget(fwd(pl.yaw), 7); if (t >= 0) { V3 d = en[t].p - pl.p; pl.yaw = atan2f(d.x, d.z); pl.v = V3{d.x, 0, d.z} * 2.6f + V3{0, 4, 0}; } } else { startStrike(AI[weapon]); pl.chain = 0; } return; }
  if (heavy) { int id; if (weapon == W_FISTS) id = c >= 2 ? FH2 : FH1; else if (weapon == W_STAFF) id = c >= 2 ? SH2 : SH1; else if (weapon == W_AXES) { int t = pickTarget(lenXZ(mv) > .2f ? norm(mv) : fwd(pl.yaw), 16); id = c < 2 && thr.t < 0 && (t < 0 || lenXZ(en[t].p - pl.p) > 4) ? THROW : AH1; } else id = weapon == W_HAMMER ? HH : weapon == W_BOW ? BH : GH; startStrike(id); pl.chain = 0; return; }
  int id = LI[weapon][c]; if (id < 0) { c = 0; id = LI[weapon][0]; } startStrike(id); pl.chain = c + 1;
}
static void playerHits(const Strike& s) {
  bool heavy = s.dmg >= 20 || s.up >= 4; bool any = false; V3 f = fwd(pl.yaw); float ex = runes[R_EMBER] && heavy ? 1 : 0;
  for (int k = 0; k < NE; k++) { auto& e = en[k]; if (!alive(e)) continue; V3 d = e.p - pl.p; float r = lenXZ(d) - .35f * (e.scale - 1); if (r > s.range || d.y > 2.4f || d.y < -2.2f * e.scale) continue; float a = r < .5f ? 0 : acosf(clampf(dot(norm({d.x, 0, d.z}), f), -1, 1)) / D2R; if (a > s.arc * .5f + 8) continue; V3 dir = s.arc >= 300 ? norm(V3{d.x, 0, d.z} + f * .3f) : norm(V3{d.x, 0, d.z} * .5f + f); hitEnemy(k, s.dmg, dir, s.knock, s.up, heavy); any = true; }
  for (auto& b : bolts) if (!b.mine && len(b.p - mid(pl)) < s.range + .8f) { b.mine = true; int t = pickTarget(f, 30); V3 to = t >= 0 ? mid(en[t]) : b.p + f; b.v = norm(to - b.p) * 26; b.dmg = 40; ev(CLANG, 1.4f, 0); sparks(b.p, f, 12, JADE, 8); stopT = .06f; score += 100; }
  if (any && ex > 0) { blast(pl.p + f * 1.4f, 2.8f + .4f * runes[R_EMBER], 9.f * runes[R_EMBER], 5, 3, EMBER, false); }
  if (any && weapon == W_GAUNT && s.dmg > 12) { int t = pickTarget(f, 4); if (t >= 0) boltFrom(mid(en[t]), t, 14); }
  if (pl.strike == HH || pl.strike == AH1 || pl.strike == SH1) blast(pl.p + f * (pl.strike == HH ? 1.5f : 1.2f), pl.strike == HH ? 4.4f : 2.4f, pl.strike == HH ? 18 : 6, 8, 7, wCol(), pl.strike == HH);
}
static void shootBow(int id) { // light arrows, a fan of three, or one explosive shot
  const Strike& s = ST[id]; V3 o = apply(pl.rig.w[LH], {0, -.10f, 0}); int t = pickTarget(fwd(pl.yaw), 26), n = id == B3 ? 3 : 1; V3 d = fwd(pl.yaw); if (t >= 0) { V3 q = mid(en[t]) + en[t].v * .1f - o; d = norm(q); }
  for (int k = 0; k < n; k++) { float a = (k - (n - 1) / 2.f) * .17f; bolts.push_back({o, V3{d.x * cosf(a) + d.z * sinf(a), d.y, -d.x * sinf(a) + d.z * cosf(a)} * (id == BH ? 40.f : 34.f), 1.4f, true, s.dmg, id == BH}); }
  ev(BOLT, id == BH ? .7f : 1.4f, 0); part(o, {}, .1f, id == BH ? .9f : .45f, wCol()); sparks(o, d, 6, wCol(), 7); light(o, wCol(), 3); if (id == BH) { shake = .3f; punch = .8f; pl.v += d * -4; }
}
static void tail(Fighter& f, float dt) { if (dt <= 0) return; V3 fw = fwd(f.yaw); float s = f.v.x * fw.x + f.v.z * fw.z, sd = f.v.x * fw.z - f.v.z * fw.x, yr = wrapA(f.yaw - f.lastYaw) / dt; f.lastYaw = f.yaw; float tg = clampf(s * 7.5f - f.v.y * 3 + 3 + 3 * sinf(T * 2.1f + f.ph) + fabsf(f.cur.v[P_SPIN] - f.from.v[P_SPIN]) * .08f, -18, 78); f.tailV += ((tg - f.tailX) * 95 - f.tailV * 9) * dt; f.tailX = clampf(f.tailX + f.tailV * dt, -25, 88); f.tailZ = damp(f.tailZ, clampf(-sd * 4 + yr * 2.5f, -32, 32), 9, dt); }
static void solve(Fighter& f, bool two, float dt) { tail(f, dt); V3 p = f.p; if (f.shake > 0) p += rndDir() * (f.shake * .35f); f.rig.solve(f.cur, trans(p) * euler(0, f.yaw / D2R, 0), f.scale, f.ground, f.tailX, f.tailZ, two); }
static void trails(Fighter& f, float dt, bool on, int mask, float z0, float z1, Col) {
  static const int BN[] = {RH, LH, RFT, LFT}; for (int k = 0; k < 4; k++) { Trail& t = f.tr[k]; for (int i = 0; i < t.n; i++) t.age[i] += dt; while (t.n && t.age[t.n - 1] > .13f) t.n--; if (!on || !(mask >> k & 1) || dt <= 0) continue; if (t.n == 20) t.n--; for (int i = t.n; i > 0; i--) { t.a[i] = t.a[i - 1]; t.b[i] = t.b[i - 1]; t.age[i] = t.age[i - 1]; } const Xf& w = f.rig.w[BN[k]]; if (k < 2) { t.a[0] = apply(w, {0, -.05f, z0}); t.b[0] = apply(w, {0, z1 < .7f ? -.12f : -.05f, z1}); } else { t.a[0] = apply(w, {0, .12f, .02f}); t.b[0] = apply(w, {0, -.10f, .12f}); } t.age[0] = 0; t.n++; }
}
static void drawTrails(Fighter& f, Col c, float g) { for (auto& t : f.tr) for (int i = 0; i + 1 < t.n; i++) for (int s = 0; s < 4; s++) { auto cr = [&](V3* p, float u) { V3 a = p[std::max(i - 1, 0)], b = p[i], c = p[i + 1], d = p[std::min(i + 2, t.n - 1)]; return b * (1.f + u * u * (-2.5f + 1.5f * u)) + a * (u * (-.5f + u * (1 - .5f * u))) + c * (u * (.5f + u * (2 - 1.5f * u))) + d * (u * u * (-.5f + .5f * u)); }; float u = s / 4.f, w = (s + 1) / 4.f, k = 1 - mix(t.age[i], t.age[i + 1], u) / .13f; if (k > 0) R.fxq.quad(cr(t.a, u), cr(t.a, w), cr(t.b, w), cr(t.b, u), c, g * k * k, 0, 5); } }

static void updatePlayer(float dt) {
  Fighter& p = pl; for (float* b : {&bufL, &bufH, &bufJ, &bufD, &iframes, &shockCd}) *b = std::max(0.f, *b - dt); p.flash = std::max(0.f, p.flash - dt * 6); p.t += dt * (p.st == P_ATK ? spdMul() * (weapon == W_HAMMER ? .95f : 1.06f) : 1); V3 wish = mv; float wl = std::min(1.f, lenXZ(wish)); float g = groundAt(p.p); bool atk = p.st == P_ATK; const Strike* s = atk ? &ST[p.strike] : nullptr;
  bool free = p.st == P_MOVE || (atk && p.t > s->cancel), canDodge = p.st != P_HURT && p.st != P_DEADS && p.st != P_DIVE && p.st != P_SLAMMING && !(p.st == P_DODGE && p.t < .30f);
  if (bufD > 0 && canDodge) { bufD = 0; p.blend(.05f); p.st = P_DODGE; p.t = 0; dodgeT = 0; iframes = .32f; dodgeDir = wl > .2f ? norm(wish) : fwd(p.yaw); p.yaw = atan2f(dodgeDir.x, dodgeDir.z); if (!p.ground) p.v.y = 1.5f; ev(DODGE, 1, 0); for (int b = 0; b < NB; b++) for (int k = 0; k < 2; k++) part(p.rig.w[b].t, dodgeDir * -rnd(.5f, 2.5f), rnd(.2f, .4f), .10f, wCol(), 0, 0, 3); }
  else if (bufJ > 0 && free && (p.ground || coyote > 0 || jumps < 2)) { bufJ = 0; jumps = p.ground || coyote > 0 ? 1 : 2; coyote = 0; p.v.y = jumps == 1 ? 9.6f : 8.8f; p.ground = false; p.blend(.08f); p.st = P_MOVE; p.t = 0; djump = jumps == 2; ev(JUMP, djump ? 1.25f : 1, 0); if (djump) ring(p.p, .2f, 4, .3f, .08f, JADE); }
  else if (free && bufH > 0) nextStrike(true); else if (free && bufL > 0) nextStrike(false);
  if (p.st == P_ATK) { atk = true; s = &ST[p.strike]; } else atk = false;
  Pose tgt; float speed = 7.4f * (1 + .06f * runes[R_SWIFT]) * (berserk > 0 ? 1.12f : 1);
  switch (p.st) {
    case P_MOVE: {
      V3 v{p.v.x, 0, p.v.z}; v = damp(v, wish * speed, p.ground ? 14.f : 5.f, dt); p.v.x = v.x; p.v.z = v.z; if (wl > .1f) p.yaw += wrapA(atan2f(wish.x, wish.z) - p.yaw) * (1 - expf(-16 * dt)); float sp = lenXZ(v), k = clampf(sp / speed, 0, 1.1f);
      static const Pose* stn[] = {&P_guard, &P_staff, &P_axes, &P_ham, &P_glv, &P_bow}; Pose idle = *stn[weapon]; float br = sinf(T * 2.6f); idle.v[SPINE * 3] += br * 1.3f; idle.v[LA * 3] += br * 2; idle.v[RA * 3] -= br * 2; idle.v[P_HY] += 0;
      if (p.ground) { float op = p.ph; p.ph += sp * dt * mix(2.2f, 1.62f, k); if (sp > .4f && floorf(op / PI) != floorf(p.ph / PI)) { ev(STEP, rnd(.9f, 1.1f), k); for (int i = 0; i < 2; i++) part(p.p + V3{rnd(-.1f, .1f), .04f, rnd(-.1f, .1f)}, {rnd(-.6f, .6f), rnd(.3f, .8f), rnd(-.6f, .6f)}, .35f, .09f, {.05f, .16f, .13f}); } tgt = lerpP(idle, runPose(*stn[weapon], p.ph, k, 0), smooth(k * 2.2f)); }
      else { tgt = p.v.y > 0 ? P_airUp : P_air; if (djump) { float u = clampf(p.t / .42f, 0, 1); tgt.v[P_FLIP] = 360 * smooth(u); if (u >= 1) djump = false; } }
    } break;
    case P_ATK: {
      tgt = s->c.at(p.t); float h0 = s->nh ? s->hit[0] : .1f; V3 v = p.t < h0 ? p.lunge : p.lunge * 0.f; if (p.t < h0) { p.v.x = v.x; p.v.z = v.z; } else { p.v.x = damp(p.v.x, fwd(p.yaw).x * (s->arc >= 300 ? 2.5f : .5f), 16, dt); p.v.z = damp(p.v.z, fwd(p.yaw).z * (s->arc >= 300 ? 2.5f : .5f), 16, dt); }
      while (p.hitI < s->nh && p.t >= s->hit[p.hitI]) { p.hitI++; if (p.strike == THROW) { thr.t = 0; thr.back = 0; thr.p = p.rig.w[RH].t; int t = pickTarget(fwd(p.yaw), 16); V3 to = t >= 0 ? norm(mid(en[t]) - thr.p) : fwd(p.yaw); thr.v = to * 25; memset(thr.hitCd, 0, sizeof thr.hitCd); ev(WHOOSH, .8f, 0); } else if (p.strike >= B1 && p.strike <= BAIR) shootBow(p.strike); else playerHits(*s); }
      if (p.t > s->cancel + .05f && wl > .3f && p.ground) { p.blend(.12f); p.st = P_MOVE; p.t = 0; } else if (p.t >= s->c.dur()) { p.blend(.12f); p.st = P_MOVE; p.t = 0; p.chain = 0; }
    } break;
    case P_DODGE: { dodgeT += dt; float u = p.t / .34f; V3 v = dodgeDir * mix(19.f, 7.f, clampf(u, 0, 1)); p.v.x = v.x; p.v.z = v.z; tgt = P_dash; tgt.v[P_SPIN] = 360 * smooth(u); tgt.v[SPINE * 3] = 22; if (rnd() < dt * 80) part(p.rig.w[rand() % NB].t, dodgeDir * -1, .3f, .12f, wCol()); if (u >= 1) { p.blend(.14f); p.st = P_MOVE; p.t = 0; } } break;
    case P_HURT: tgt = p.side > 0 ? P_hitA : P_hitB; p.v.x = damp(p.v.x, 0, 7, dt); p.v.z = damp(p.v.z, 0, 7, dt); if (p.t > .34f) { p.side = -p.side; p.blend(.12f); p.st = P_MOVE; p.t = 0; } break;
    case P_DIVE: tgt = ST[DIVE].c.at(std::min(p.t, .10f)); if (p.t > .14f) { p.v.y = std::min(p.v.y, -30.f); p.v.x = damp(p.v.x, 0, 4, dt); p.v.z = damp(p.v.z, 0, 4, dt); } iframes = std::max(iframes, .05f); break;
    case P_SLAMMING: tgt = ST[SLAMAB].c.at(p.t); p.v.x = damp(p.v.x, 0, 10, dt); p.v.z = damp(p.v.z, 0, 10, dt); iframes = std::max(iframes, .05f); if (p.hitI == 0 && p.t > .21f) { p.hitI = 1; blast(p.p, 8 + 1.2f * runes[R_QUAKE], 30 * (1 + .3f * runes[R_QUAKE]), 16, 9, JADE, true); } if (p.t > .55f) { p.blend(.12f); p.st = P_MOVE; p.t = 0; } break;
    case P_DEADS: tgt = P_tumble; if (p.ground) { tgt = P_down; p.v.x = damp(p.v.x, 0, 5, dt); p.v.z = damp(p.v.z, 0, 5, dt); if (p.t > .1f && p.t < 9) { p.blend(.2f); p.t = 10; } } break;
  }
  if (!p.ground) { float gr = p.v.y > 0 ? 25 : 31; if (atk) gr *= .55f; p.v.y -= gr * dt; coyote -= dt; } else coyote = .1f;
  float oy = p.p.y; p.p += p.v * dt; collide(p.p, .34f, 1.7f); for (auto& e : en) if (alive(e) && e.st != E_DROP && e.st != E_DOWN && p.st != P_DODGE) { V3 d = p.p - e.p; float r = lenXZ(d), m = .52f + .36f * e.scale - .1f; if (r < m && fabsf(d.y) < 1.6f && r > .001f) { V3 q = V3{d.x, 0, d.z} * ((m - r) / r); p.p += q * .5f; e.p += q * -.5f; } }
  g = groundAt({p.p.x, std::max(oy, p.p.y), p.p.z}); if (p.v.y <= 0 && p.p.y <= g + .02f) { bool was = !p.ground; float vy = p.v.y; p.p.y = g; p.v.y = 0; p.ground = true; jumps = 0; djump = false; if (was) { if (p.st == P_DIVE) { blast(p.p, 4.8f, 32, 9, 9, wCol(), true); p.blend(.03f); p.st = P_ATK; p.strike = DIVE; p.t = .18f; p.hitI = 9; p.lunge = {}; p.chain = 0; } else { ev(LAND, clampf(-vy / 14, .3f, 1), 0); if (p.st == P_MOVE) p.blend(.09f); for (int i = 0; i < 6; i++) { float a = rnd(0, 6.28f); part(p.p + V3{0, .05f, 0}, {sinf(a) * 2, .5f, cosf(a) * 2}, .3f, .1f, {.05f, .16f, .13f}); } } } } else if (p.p.y > g + .06f) p.ground = false;
  p.setPose(tgt, dt); bool two = (weapon == W_STAFF || weapon == W_HAMMER) && p.st != P_HURT && p.st != P_DEADS && !(p.st == P_DIVE || p.st == P_SLAMMING || (atk && p.strike == DIVE)) && (p.st != P_MOVE || p.ground) && p.st != P_DODGE; solve(p, two, dt);
  static const float Z[N_WPN][2] = {{-.10f, .12f}, {.45f, 1.26f}, {.22f, .60f}, {.62f, 1.05f}, {-.12f, .14f}, {-.1f, .1f}}; bool on = atk && s && p.t < s->cancel + .04f; int mask = on ? s->trail : 0; if (weapon == W_STAFF && on) mask = TR_RH; trails(p, dt, on || p.st == P_DIVE, p.st == P_DIVE ? 3 : mask, Z[weapon][0], Z[weapon][1], wCol());
  if (weapon == W_GAUNT && rnd() < dt * 14) { V3 q = p.rig.w[rnd() < .5f ? RH : LH].t + rndDir() * .08f; part(q, rndDir() * 1.5f, .12f, .03f, {.4f, .85f, 1}, 1); }
  if (berserk > 0 && rnd() < dt * 60) part(p.rig.w[rand() % NB].t + rndDir() * .1f, {0, rnd(1, 2.5f), 0}, .45f, .07f, {1.f, .5f, .12f});
}
static void updateThrown(float dt) {
  if (thr.t < 0) return; thr.t += dt; thr.a += dt * 26; for (float& h : thr.hitCd) h -= dt; if (thr.t > .42f || thr.back) { thr.back = 1; V3 to = mid(pl) - thr.p; float d = len(to); thr.v = damp(thr.v, norm(to) * 30, 9, dt); if (d < .9f) { thr.t = -1; ev(CLANG, 1.8f, 0); return; } } thr.p += thr.v * dt; thr.p.y = std::max(thr.p.y, .3f);
  for (int k = 0; k < NE; k++) if (alive(en[k]) && thr.hitCd[k] <= 0 && len(mid(en[k]) - thr.p) < 1.1f * en[k].scale) { thr.hitCd[k] = .3f; hitEnemy(k, 24, norm(V3{thr.v.x, 0, thr.v.z}), 6, 3, true); }
  part(thr.p, {}, .14f, .22f, wCol()); if (thr.t > 4) thr.t = -1;
}
struct KD { float hp, spd, scale, wind, cd; int score; }; static const KD KDEF[] = {{44, 3.7f, 1.0f, .52f, 1.7f}, {34, 5.6f, .97f, .36f, 1.3f}, {40, 3.4f, 1.03f, .85f, 2.6f}, {120, 2.7f, 1.2f, .75f, 2.2f}, {56, 6.2f, 1.0f, .32f, 1.1f}, {720, 4.2f, 1.62f, .62f, 1.0f}};
static void spawn(int kind) {
  for (auto& e : en) if (e.st == E_NONE) { float r = rnd(6, 11), a = rnd(0, 6.28f); V3 p = pl.p * .6f + V3{sinf(a) * r, 0, cosf(a) * r}; if (kind == ARCHON) p = {0, 0, pl.p.z > 0 ? -9.f : 9.f}; collide(p, .6f, 30); p.y = 13; e = Fighter(); auto& d = KDEF[kind]; e.p = p; e.v = {0, -9, 0}; e.kind = kind; e.scale = d.scale * rnd(.97f, 1.03f); e.hp = e.maxhp = d.hp * (1 + .075f * (wave - 1)) * (kind == ARCHON ? .75f + .05f * wave : 1); e.st = E_DROP; e.ground = false; e.cd = rnd(.5f, 1.8f); e.side = rnd() < .5f ? -1 : 1; e.ph = rnd(0, 6); V3 to = pl.p - p; e.yaw = atan2f(to.x, to.z); e.cur = P_air; ev(SPAWN, kind == ARCHON ? .6f : 1, 0); return; }
}
static void updateEnemy(Fighter& e, float dt) {
  if (e.st == E_NONE) return; Fighter& p = pl; auto& D = KDEF[e.kind]; e.flash = std::max(0.f, e.flash - dt * 9); e.shake = std::max(0.f, e.shake - dt); e.bar = std::max(0.f, e.bar - dt); V3 to = p.p - e.p; float dist = lenXZ(to); V3 dir = norm(V3{to.x, .0f, to.z} + V3{.001f, 0, 0}); float face = atan2f(to.x, to.z); Pose st = e.kind == LANCER || e.kind == ARCHON ? P_spear : e.kind == BULWARK ? P_shield : e.kind == STALKER || e.kind == SHADE ? P_axes : P_enemy, tgt = st; bool two = false, boss = e.kind == ARCHON; int id = (int)(&e - en); float enr = boss && e.hp < e.maxhp * .5f ? 1.35f : 1; bool pdead = pl.st == P_DEADS;
  switch (e.st) {
    case E_DROP: tgt = P_air; e.v.y -= 26 * dt; break;
    case E_MOVE: {
      e.cd -= dt * enr; e.poise = std::max(0.f, e.poise - dt * 8); int tk = 0; for (auto& o : en) if (o.st != E_NONE && o.token) tk++; int maxT = 2 + wave / 5; float want = e.kind == LANCER ? 9.f : e.token ? 1.5f * e.scale : 4.2f + (id % 3) * .9f; bool ranged = e.kind == LANCER;
      if (!e.token && !pdead && e.cd <= 0 && (boss || tk < std::min(maxT, 4))) e.token = true;
      if (boss) want = 3.2f; V3 w = dir * clampf((dist - want) * 1.2f, -1, 1); V3 sd = cross({0, 1, 0}, dir) * e.side; if (!e.token || ranged) w += sd * .55f; if (rnd() < dt * .35f) e.side = -e.side;
      for (auto& o : en) if (&o != &e && alive(o)) { V3 q = e.p - o.p; float r = lenXZ(q); if (r < 1.7f && r > .01f) w += V3{q.x, 0, q.z} * ((1.7f - r) / r * .9f); } if (lenXZ(w) > 1) w = norm({w.x, 0, w.z}); if (pdead) w = {};
      float sp = D.spd * (e.token && !ranged ? 1.35f : dist > 9 ? 1.3f : .62f) * enr; if (e.ground) { V3 v = damp(V3{e.v.x, 0, e.v.z}, w * sp, 9, dt); e.v.x = v.x; e.v.z = v.z; } e.yaw += wrapA(face - e.yaw) * (1 - expf(-10 * dt)); float s = lenXZ(e.v), fw = e.v.x * sinf(e.yaw) + e.v.z * cosf(e.yaw), sr = e.v.x * cosf(e.yaw) - e.v.z * sinf(e.yaw); float k = clampf(s / 5.5f, 0, 1); e.ph += (fw < -.4f ? -1 : 1) * s * dt * 1.9f / e.scale; float ld = s > .3f ? clampf(atan2f(sr * (fw < -.4f ? -1 : 1), fabsf(fw) + .01f) / D2R, -62, 62) : 0; tgt = e.ground ? lerpP(st, runPose(st, e.ph, k * .85f, ld), smooth(k * 3)) : P_air;
      if (e.ground && p.p.y > e.p.y + 1 && p.ground && dist < 6 && dist > .8f && e.token && !ranged) { float h = p.p.y - e.p.y + 1.2f, vy = sqrtf(2 * 26 * h), tt = vy / 26 + sqrtf(2 * 1.2f / 26); e.v = dir * (std::max(dist - .8f, 0.f) / tt) + V3{0, vy, 0}; e.ground = false; ev(JUMP, .8f, 0); }
      bool go = e.token && e.ground && !pdead && fabsf(to.y) < 1.4f; if (go && ranged && dist < 17) { e.strike = ESHOOT; } else if (go && boss && (dist < 11)) { float r = rnd(); e.strike = dist > 5.5f ? (r < .5f ? ESLAM : r < .8f ? ESHOOT : ETHRUST) : (r < .42f ? ESWEEP : r < .72f ? ETHRUST : ESLAM); } else if (go && !ranged && !boss && dist < 2.5f * e.scale) e.strike = e.kind == STALKER || e.kind == SHADE ? ESLASH1 : e.kind == BULWARK ? EHEAVY : rnd() < .3f ? EHEAVY : EJAB; else go = false;
      if (go) { e.blend(.14f); e.st = E_ATK; e.t = 0; e.hitI = 0; e.warned = false; e.wind = D.wind * (e.strike == EHEAVY && e.kind == SENTRY ? 1.35f : 1) / enr * std::max(.72f, 1 - wave * .012f); if (e.strike == ESLAM) { e.wind = .78f / enr; e.lunge = p.p; } for (auto& q : e.tr) q.n = 0; }
    } break;
    case E_ATK: {
      const Strike& s = ST[e.strike]; float h0 = s.hit[0]; bool pre = e.hitI == 0; float mid0 = .10f; // stretch the wind-up so attacks can be read
      e.t += dt * (e.t < mid0 ? mid0 / e.wind : 1); tgt = s.c.at(e.t); two = s.twoHand; if (e.t < mid0 * .8f) e.yaw += wrapA(face - e.yaw) * (1 - expf(-9 * dt));
      if (!e.warned && e.t > mid0 * .35f) { e.warned = true; ev(ALERT, boss ? .7f : 1, 0); V3 h = apply(e.rig.w[HEAD], {0, .2f, .16f}); part(h, {}, .28f, .55f, EMBER); part(h, {}, .2f, .2f, {1, 1, 1}); }
      if (e.strike == ESLAM) { if (e.ground && pre && e.t > .05f && e.t < mid0) { V3 d = e.lunge - e.p; d.y = 0; float left = (mid0 - e.t) * e.wind / mid0 + (h0 - mid0); e.v = d * (.92f / std::max(left, .1f)); e.v.y = 26 * left * .5f; e.ground = false; } if (!pre) { e.v.x = damp(e.v.x, 0, 12, dt); e.v.z = damp(e.v.z, 0, 12, dt); } }
      else { float L = e.t > mid0 && e.t < h0 ? clampf((dist - s.range * .5f) / (h0 - mid0), 0, 14 + s.lunge) : 0; if (e.strike == ESHOOT) L = 0; V3 v = damp(V3{e.v.x, 0, e.v.z}, fwd(e.yaw) * L, L > 0 ? 40 : 10, dt); e.v.x = v.x; e.v.z = v.z; }
      if (e.strike == ESHOOT && pre && rnd() < dt * 90) { V3 tip = apply(e.rig.w[RH], {0, -.05f, 1.1f}); V3 o = rndDir() * .5f; part(tip + o, o * -4, .13f, .035f, EMBER); }
      if (pre && e.t >= h0 && (e.strike != ESLAM || e.ground)) { e.hitI = 1; if (e.strike == ESHOOT) { V3 tip = apply(e.rig.w[RH], {0, -.05f, 1.3f}), d = norm(mid(p) + p.v * .12f - tip); int n = boss ? 5 : 1; for (int k = 0; k < n; k++) { float a = (k - (n - 1) / 2.f) * .2f; V3 q{d.x * cosf(a) + d.z * sinf(a), d.y, -d.x * sinf(a) + d.z * cosf(a)}; bolts.push_back({tip, q * (boss ? 15.f : 17.f), 3, false, s.dmg}); } ev(BOLT, 1, 0); light(tip, EMBER, 6); part(tip, {}, .12f, .8f, EMBER); }
        else if (e.strike == ESLAM) { bossW.push_back({e.p, .5f, 13, true, false, 18}); V3 g = e.p + V3{0, .05f, 0}; ring(g, .4f, 14, .5f, .6f, EMBER); light(e.p + V3{0, 1, 0}, EMBER, 14, 5); shake = std::max(shake, .7f); ev(SLAM, .8f, 0); for (int k = 0; k < 24; k++) { float a = rnd(0, 6.28f); if (shards.size() < 420) shards.push_back({g, {sinf(a) * rnd(2, 8), rnd(3, 9), cosf(a) * rnd(2, 8)}, rndDir(), 0, rnd(-10, 10), rnd(.06f, .18f), 1.5f, {.2f, .26f, .27f}, M_STONE}); } if (dist < 3 && fabsf(to.y) < 1.5f) hurtPlayer(s.dmg, e.p, s.knock); }
        else { ev(WHOOSH, boss ? .6f : .85f, 0); V3 f = fwd(e.yaw); float r = dist; float a = r < .4f ? 0 : acosf(clampf(dot(dir, f), -1, 1)) / D2R; if (r < s.range * (boss ? 1.f : e.scale) + .25f && a < s.arc * .5f && fabsf(to.y) < 1.5f * e.scale) hurtPlayer(s.dmg * (e.kind == BULWARK ? 1.25f : 1), e.p, s.knock); } }
      if (e.t >= s.c.dur() * (enr > 1 ? .8f : 1)) { if (e.strike == ESLASH1 && dist < 4) { e.strike = ESLASH2; e.t = .06f; e.hitI = 0; e.wind = .3f; e.blend(.08f); } else if (boss && enr > 1 && e.strike == ESWEEP && rnd() < .6f) { e.strike = ETHRUST; e.t = 0; e.hitI = 0; e.wind = .34f; e.blend(.1f); e.warned = false; } else { e.blend(.18f); e.st = E_MOVE; e.token = false; e.cd = D.cd * rnd(.7f, 1.3f) / enr; } }
    } break;
    case E_HURT: tgt = e.side > 0 ? P_hitA : P_hitB; e.v.x = damp(e.v.x, 0, 6, dt); e.v.z = damp(e.v.z, 0, 6, dt); e.t -= dt; if (e.t <= 0) { e.blend(.18f); e.st = E_MOVE; e.cd = std::max(e.cd, .4f); } break;
    case E_AIR: tgt = P_tumble; e.t += dt; tgt.v[P_FLIP] = -80 - 40 * sinf(e.t * 3); break;
    case E_DOWN: tgt = P_down; e.t -= dt; e.v.x = damp(e.v.x, 0, 7, dt); e.v.z = damp(e.v.z, 0, 7, dt); if (e.t <= 0) { e.blend(.42f); e.st = E_RISE; e.t = .42f; } break;
    case E_RISE: e.splat = false; tgt = st; e.t -= dt; if (e.t <= 0) { e.st = E_MOVE; e.cd = std::max(e.cd, .5f); } break;
    case E_DYING: tgt = P_tumble; e.t -= dt; if (e.t <= 0) { shatter(e, e.v); return; } break;
  }
  if (!e.ground && e.st != E_DROP) e.v.y -= (e.st == E_AIR ? 21 : 26) * dt; float oy = e.p.y; e.p += e.v * dt; bool wall = e.st != E_DROP && collide(e.p, .36f * e.scale, 1.7f); if (wall && e.st == E_MOVE && e.ground && dist > 2) { e.v.y = 9; e.ground = false; }
  if (wall && !e.splat && (e.st == E_AIR || e.st == E_HURT) && lenXZ(e.v) > 7.5f) { V3 n = norm(V3{-e.v.x, 0, -e.v.z}); e.splat = true; V3 c = mid(e) + n * -.4f; ring(c, .2f, 6, .28f, .1f, GOLD); sparks(c, n, 18, GOLD, 9); for (int k = 0; k < 6 && shards.size() < 420; k++) shards.push_back({c, n * rnd(1, 4) + rndDir() * 2, rndDir(), 0, rnd(-9, 9), rnd(.05f, .11f), 1.2f, {.2f, .26f, .27f}, M_STONE}); hitEnemy(id, 14, n, 2, 4.5f, true); score += 50; e.splat = true; if (e.st == E_NONE) return; }
  float g = groundAt({e.p.x, std::max(oy, e.p.y), e.p.z}, .1f); if (e.v.y <= 0 && e.p.y <= g + .02f) { float vy = e.v.y; e.p.y = g; e.v.y = 0; if (!e.ground) { e.ground = true; if (e.st == E_DROP) { e.blend(.25f); e.st = E_MOVE; e.v = {}; ring(e.p + V3{0, .05f, 0}, .2f, 5 * e.scale, .35f, .2f, EMBER); ev(LAND, .8f, 0); light(e.p + V3{0, 1, 0}, EMBER, 4); if (boss) { shake = .8f; ev(ROAR, 1, 0); } for (int k = 0; k < 10; k++) { float a = rnd(0, 6.28f); part(e.p, {sinf(a) * 3, 1, cosf(a) * 3}, .4f, .12f, {.3f, .1f, .05f}); } } else if (e.st == E_AIR) { if (vy < -9 && e.hp > 0 && e.t > .2f) { e.v.y = 3; e.ground = false; e.v.x *= .6f; e.v.z *= .6f; e.t = -5; ev(LAND, .8f, 0); } else { e.blend(.1f); e.st = E_DOWN; e.t = .55f; ev(LAND, .6f, 0); } } } } else if (e.p.y > g + .08f) e.ground = false;
  e.setPose(tgt, dt); solve(e, two, dt); bool on = e.st == E_ATK && e.t > .09f && e.t < ST[e.strike].hit[0] + .10f && e.strike != ESHOOT; float z1 = e.kind == ARCHON ? 1.85f : e.kind == LANCER ? 1.3f : e.kind == BULWARK ? .8f : .64f; trails(e, dt, on, ST[std::max(e.strike, 0)].trail, z1 * .45f, z1, EMBER);
}
static void makeWave() {
  qn = qi = 0; bossWave = wave % 5 == 0; int n = std::min(4 + (int)(wave * 1.45f), 26); if (bossWave) { queue[qn++] = ARCHON; n = 2 + wave / 3; }
  for (int i = 0; i < n && qn < 40; i++) { float r = rnd(); int k = SENTRY; if (wave >= 8 && r < .14f) k = SHADE; else if (wave >= 4 && r < .28f) k = BULWARK; else if (wave >= 3 && r < .48f) k = LANCER; else if (wave >= 2 && r < .74f) k = STALKER; queue[qn++] = k; }
  spawnT = .9f; ev(WAVE, wave, bossWave); if (bossWave) ev(BOSSNAME, wave / 5, 0);
}
static void beginRun(int a) {
  memset(runes, 0, sizeof runes); arena = clampf(a, 0, N_ARENA - 1); asmT = 0; pl = Fighter(); pl.hp = pl.maxhp = 100; pl.yaw = 0; pl.p = {0, groundAt({0, 5, -5}), -5}; pl.st = P_MOVE; pl.cur = P_hero; pl.blend(.5f); for (auto& e : en) e = Fighter(); bolts.clear(); shards.clear(); rings.clear(); orbs.clear(); bossW.clear(); for (auto& l : F.L) l.i = 0; thr.t = -1; wave = 0; kills = combo = bestCombo = 0; score = 0; focus = 60; rage = 0; berserk = 0; shockCd = 0; slowOn = false; slowMo = 0; mode = PLAY; inter = 3.4f; camYaw = 0; camPitch = .2f; qn = qi = 0; fade = 0; fadeTo = 1; nextArena = -1; camAt = pl.p + V3{0, 1.5f, 0}; if (!(unlocks >> weapon & 1)) weapon = 0; ev(ARENA, arena, 0);
}
static void updateWaves(float dt) {
  if (mode != PLAY) return;
  if (pl.st == P_DEADS) { overT += dt; if (overT > 1.5f && mode == PLAY) { mode = DEAD; ev(OVER, score, wave); } return; }
  int live = 0; for (auto& e : en) if (e.st != E_NONE) live++; hud[8] = live + qn - qi;
  if (inter > 0) { inter -= dt; if (inter <= 0) { wave++; makeWave(); } return; }
  spawnT -= dt; int cap = std::min(5 + wave / 2, 10); if (qi < qn && live < cap && spawnT <= 0) { spawn(queue[qi++]); spawnT = rnd(.25f, .8f); }
  if (qi >= qn && live == 0) { bool boss = bossWave; pl.hp = std::min(pl.maxhp, pl.hp + pl.maxhp * .18f); ev(CLEAR, wave, boss); if (boss) { int u = W_HAMMER; while (u < N_WPN - 1 && (unlocks >> u & 1)) u++; if (!(unlocks >> u & 1)) { unlocks |= 1 << u; ev(UNLOCK, u, unlocks); } nextArena = (arena + 1) % N_ARENA; }
    int a[N_RUNES]; for (int i = 0; i < N_RUNES; i++) a[i] = i; for (int i = N_RUNES - 1; i > 0; i--) std::swap(a[i], a[rand() % (i + 1)]); if (runes[R_RISE]) for (int i = 0; i < 3; i++) if (a[i] == R_RISE) a[i] = a[5]; for (int i = 0; i < 3; i++) offer[i] = a[i]; inter = 99; hud[20] = 1; overT = -1; }
}
static float springQ = 1, ventT = 0;
static void updateArena(float dt) { // launch pads, the healing spring, furnace vents
  Arena& A = arenas[arena]; if (pl.st == P_DEADS || asmT < 3) return;
  for (auto& q : A.pads) if (pl.ground && lenXZ(pl.p - q) < 1.0f && pl.p.y < .3f && (pl.st == P_MOVE || pl.st == P_DODGE)) { pl.v.y = 15.5f; pl.ground = false; jumps = 1; coyote = 0; pl.blend(.08f); pl.st = P_MOVE; pl.t = 0; djump = true; ev(JUMP, .7f, 0); ring(q + V3{0, .06f, 0}, .3f, 7, .4f, .3f, JADE); for (int k = 0; k < 18; k++) part(q + rndDir() * .6f, {0, rnd(4, 13), 0}, rnd(.2f, .5f), .04f, JADE, 1, 5, 1); }
  if (A.spring) { if (lenXZ(pl.p) < 2.2f && pl.hp < pl.maxhp && springQ > .02f) { float h = std::min(dt * 13, pl.maxhp - pl.hp); pl.hp += h; springQ -= h / 45; if (rnd() < dt * 40) part(pl.p + V3{rnd(-.6f, .6f), .1f, rnd(-.6f, .6f)}, {0, rnd(1.5f, 3), 0}, .8f, .06f, JADE); } else springQ = std::min(1.f, springQ + dt / 40); }
  if (!A.vents.empty()) { float o = ventT; ventT = fmodf(ventT + dt, 2.6f * A.vents.size()); int k = (int)(ventT / 2.6f); float u = fmodf(ventT, 2.6f), uo = fmodf(o, 2.6f); V3 q = A.vents[k]; if (u < 1.5f && rnd() < dt * 30) part(q + V3{rnd(-1, 1), .1f, rnd(-1, 1)}, {0, rnd(1, 3), 0}, .5f, .05f, EMBER, 0, -2, 1);
    if (u >= 1.5f && uo < 1.5f) { ev(SLAM, 1.5f, 0); light(q + V3{0, 1.5f, 0}, EMBER, 9, 3); shake = std::max(shake, .22f); } if (u >= 1.5f && u < 2.2f) { for (int j = 0; j < 3; j++) part(q + V3{rnd(-.8f, .8f), .1f, rnd(-.8f, .8f)}, {rnd(-1, 1), rnd(7, 14), rnd(-1, 1)}, rnd(.25f, .5f), rnd(.15f, .32f), rnd() < .5f ? EMBER : GOLD, 0, -3, 1.5f); for (int j = 0; j < NE; j++) if (alive(en[j]) && en[j].ground && en[j].st != E_DOWN && en[j].kind != ARCHON && lenXZ(en[j].p - q) < 1.6f) hitEnemy(j, 26, norm(en[j].p - q + V3{.01f, 0, 0}), 4, 12, true, true); if (lenXZ(pl.p - q) < 1.45f && pl.p.y < 2.5f) hurtPlayer(9, q + rndDir() * .1f, 8); } }
}
static void updateFx(float dt) {
  for (size_t i = 0; i < parts.size();) { auto& p = parts[i]; p.life -= dt; if (p.life <= 0) { p = parts.back(); parts.pop_back(); continue; } if (p.type != 5) { p.v.y -= p.grav * dt; p.v = p.v * expf(-p.drag * dt); p.p += p.v * dt; if (p.p.y < .02f) { p.p.y = .02f; p.v.y *= -.4f; } } i++; }
  for (size_t i = 0; i < shards.size();) { auto& s = shards[i]; s.life -= dt; if (s.life <= 0) { s = shards.back(); shards.pop_back(); continue; } s.v.y -= 20 * dt; V3 o = s.p; s.p += s.v * dt; float g = groundAt(o, 0) + s.size * .4f; if (s.p.y < g) { s.p.y = g; s.v.y = fabsf(s.v.y) * .35f; s.v.x *= .6f; s.v.z *= .6f; s.av *= .5f; } s.a += s.av * dt; i++; }
  for (size_t i = 0; i < rings.size();) { auto& r = rings[i]; r.life -= dt; r.r += r.vr * dt; if (r.life <= 0) { r = rings.back(); rings.pop_back(); continue; } i++; }
  for (size_t i = 0; i < bolts.size();) { bolts[i].life -= dt; bolts[i].p += bolts[i].v * dt; Bolt b = bolts[i]; bool dead = b.life <= 0 || b.p.y < 0 || fabsf(b.p.x) > 22 || fabsf(b.p.z) > 33, boom = false; if (rnd() < .7f) part(b.p, rndDir() * .4f, .22f, .13f, b.mine ? JADE : EMBER); for (auto& k : arenas[arena].blocks) if (fabsf(b.p.x - k.x) < k.hx && fabsf(b.p.z - k.z) < k.hz && b.p.y > k.y0 && b.p.y < k.y1) dead = true; if (dead && b.big && b.mine) { boom = true; break; } if (boom) blast(b.p, 3.6f, b.dmg, 11, 7, wCol(), false); if (!b.mine && len(b.p - mid(pl)) < .62f) { if (iframes <= 0) dead = true; hurtPlayer(b.dmg, b.p - b.v, 5); } if (b.mine && !boom) for (int k = 0; k < NE; k++) if (alive(en[k]) && len(b.p - mid(en[k])) < .95f * en[k].scale) { if (b.big) blast(b.p, 3.6f, b.dmg, 11, 7, wCol(), false); else hitEnemy(k, b.dmg, norm({b.v.x, 0, b.v.z}), b.dmg > 30 ? 7 : 3, b.dmg > 30 ? 4 : 0, b.dmg > 30); dead = true; break; } if (dead) { sparks(b.p, b.v * -.03f, 8, b.mine ? JADE : EMBER, 6); bolts[i] = bolts.back(); bolts.pop_back(); continue; } i++; }
  for (size_t i = 0; i < bossW.size();) { auto& w = bossW[i]; w.r += 11 * dt; V3 d = pl.p - w.p; float r = lenXZ(d); if (!w.hit && fabsf(r - w.r) < .55f && fabsf(d.y) < .5f && pl.ground) { w.hit = true; hurtPlayer(w.dmg, w.p, 9); } if (w.r > w.max) { bossW[i] = bossW.back(); bossW.pop_back(); continue; } i++; }
  for (size_t i = 0; i < orbs.size();) { auto& o = orbs[i]; o.t += dt; V3 to = mid(pl) - o.p; float d = len(to); if (o.t > .5f && d < 5.5f) o.p += norm(to) * (dt * mix(14.f, 4.f, d / 5.5f)); else o.p.y = damp(o.p.y, groundAt(o.p) + .7f + .12f * sinf(o.t * 3), 3, dt); if (d < .7f) { pl.hp = std::min(pl.maxhp, pl.hp + 14); ev(PICKUP, 1, 0); ring(mid(pl), .2f, 4, .3f, .08f, GOLD); orbs[i] = orbs.back(); orbs.pop_back(); continue; } if (o.t > 16) { orbs[i] = orbs.back(); orbs.pop_back(); continue; } i++; }
  for (auto& l : F.L) l.i *= expf(-l.decay * dt); if (waveR >= 0) { waveR += dt * 19; waveK *= expf(-2.3f * dt); if (waveR > 26) { waveR = -1; waveK = 0; } }
  if (rnd() < dt * 9) part({pl.p.x + rnd(-13, 13), rnd(.3f, 6), pl.p.z + rnd(-13, 13)}, {rnd(-.2f, .2f), rnd(.05f, .3f), rnd(-.2f, .2f)}, rnd(2, 5), .022f, rnd() < .6f ? JADE : GOLD, 0, 0, 0);
}
static void drawFx() {
  V3 z = norm(camAt - camEye), x = norm(cross(z, {0, 1, 0})), y = cross(x, z); auto bb = [&](V3 p, float s, Col c, float a, int t) { R.fxq.quad(p - x * s - y * s, p + x * s - y * s, p + x * s + y * s, p - x * s + y * s, c, a, 0, t); };
  auto flat = [&](V3 p, float r, Col c, float a, int t) { R.fxq.quad(p + V3{-r, 0, -r}, p + V3{r, 0, -r}, p + V3{r, 0, r}, p + V3{-r, 0, r}, c, a, 0, t); };
  auto streak = [&](V3 p, V3 d, float w, Col c, float a) { V3 s = norm(cross(d, p - camEye)) * w; R.fxq.quad(p - d - s, p + d - s, p + d + s, p - d + s, c, a, 0, 1); };
  float as = smooth((asmT - 2) / 1.5f); for (int k = -3; k <= 3; k++) for (float s : {-1.f, 1.f}) { V3 b{s * 18.9f, 1.4f, k * 9.f}; float fl = .85f + .15f * sinf(T * 9 + k * 3) * sinf(T * 5.3f + k * 9); bb(b + V3{0, .15f, 0}, .95f * fl, GOLD, .55f * as, 0); bb(b, 3.2f, GOLD, .035f * as, 0); for (int q = 0; q < 5; q++) { float u = fmodf(T * .9f + q * .2f + k * .37f, 1); bb(b + V3{sinf(q * 5 + T * 3) * .10f, u * .95f, cosf(q * 3 + T * 2) * .1f}, .24f * (1 - u) + .03f, {1.f, .55f - .3f * u, .12f}, (1 - u) * 1.0f * as, 0); } }
  if (arena == 0) for (int k = -4; k < 4; k++) for (float s : {-1.f, 1.f}) { V3 t{s * 15.f, 21, k * 7.5f + 3.7f}, d{-s * 7.f, -21, 2}; V3 w{0, 0, 1.3f}; R.fxq.quad(t + d - w * 1.8f, t + d + w * 1.8f, t + w, t - w, {.10f, .55f, .42f}, .085f * as, 0, 3); }
  { Arena& A = arenas[arena]; if (as > 0 && mode != TITLE) { for (auto& q : A.pads) { flat(q + V3{0, .08f, 0}, .95f + .06f * sinf(T * 4), JADE, .9f * as, 2); beam(q, 2.6f, .75f, JADE, .22f * as); } if (A.spring) { flat({0, .06f, 0}, 2.2f, JADE, (.15f + .8f * springQ) * as, 2); beam({}, 4.5f * springQ + .2f, 1.7f, JADE, .20f * springQ * as); } if (!A.vents.empty()) { int k = (int)(ventT / 2.6f); float u = fmodf(ventT, 2.6f); if (u < 1.5f) { flat(A.vents[k] + V3{0, .08f, 0}, 1.5f, EMBER, .5f + u * .5f, 2); flat(A.vents[k] + V3{0, .08f, 0}, u, EMBER, .8f, 2); } } } }
  for (auto& p : parts) { float k = p.life / p.max; if (p.type == 1) streak(p.p, p.v * .018f + V3{0, .001f, 0}, p.size * .7f, p.c, 2.6f * k); else if (p.type == 5) { V3 d = p.v * (1 / 14.f); streak(p.p, d, .06f, p.c, 3.5f * k); streak(p.p, d, .02f, {1, 1, 1}, 3 * k); } else bb(p.p, p.size * (.5f + .5f * k), p.c, k * 1.25f, 0); }
  for (auto& r : rings) { float k = r.life / r.max; bool fl = r.p.y < .2f || r.w >= .2f; if (fl) flat(r.p, r.r, r.c, 1.5f * k * k, 2); else bb(r.p, r.r, r.c, 1.3f * k * k, 2); }
  for (auto& b : bolts) { Col c = b.mine ? JADE : EMBER; bb(b.p, .5f, c, 1.3f, 0); bb(b.p, .19f, {1, 1, .9f}, 1.8f, 0); streak(b.p - norm(b.v) * .5f, norm(b.v) * .8f, .1f, c, 1.8f); }
  for (auto& w : bossW) { float a = 1 - w.r / w.max; for (int k = 0; k < 40; k++) { float a0 = k * 2 * PI / 40, a1 = (k + 1) * 2 * PI / 40; V3 p0 = w.p + V3{sinf(a0) * w.r, 0, cosf(a0) * w.r}, p1 = w.p + V3{sinf(a1) * w.r, 0, cosf(a1) * w.r}; float h = .55f + .2f * sinf(k * 5 + T * 20); R.fxq.quad(p0 + V3{0, .01f, 0}, p1 + V3{0, .01f, 0}, p1 + V3{0, h, 0}, p0 + V3{0, h, 0}, EMBER, (.4f + a) * 1.2f, 0, 5); } flat(w.p + V3{0, .06f, 0}, w.r * 1.16f, EMBER, .8f * a, 2); }
  for (auto& o : orbs) { bb(o.p, .5f + .06f * sinf(o.t * 6), GOLD, .9f, 0); bb(o.p, .15f, {1, 1, .8f}, 2, 0); }
  for (auto& e : en) { if (e.st == E_NONE) continue; if (e.st == E_DROP) { V3 g{e.p.x, .05f, e.p.z}; beam(g, 15, .7f * e.scale, EMBER, .9f); flat(g, 1.1f * e.scale, EMBER, 1, 2); continue; } drawTrails(e, EMBER, 1.3f);
    if (e.st == E_ATK && e.hitI == 0) { float u = clampf(e.t / .1f, 0, 1); V3 g = e.p + V3{0, .05f, 0}; if (e.strike == ESLAM) { V3 q = e.lunge + V3{0, .06f, 0}; flat(q, 3.2f, EMBER, .5f + .4f * u, 2); flat(q, 3.2f * u, EMBER, .5f, 2); } else flat(g, 1.0f * e.scale * (1.6f - .6f * u), EMBER, .5f * u, 2); V3 d = e.p - pl.p; float r = lenXZ(d); if (r > .5f && e.strike != ESLAM) { d = norm({d.x, 0, d.z}); V3 c = pl.p + V3{0, .07f, 0} + d * 1.15f, s = cross({0, 1, 0}, d) * .20f; R.fxq.quad(c - s, c + s, c + d * .42f, c + d * .42f, EMBER, 1.6f * u, 0, 4); } }
    if (e.kind != ARCHON && e.bar > 0 && alive(e)) { V3 h = e.p + V3{0, 2.25f * e.scale, 0}; float w = .42f, f = clampf(e.hp / e.maxhp, 0, 1), a = std::min(1.f, e.bar); V3 dn = y * .035f; R.fxq.quad(h - x * w - dn, h + x * w - dn, h + x * w + dn, h - x * w + dn, {.01f, .02f, .02f}, 1, .7f * a, 4); V3 l = h - x * w, q = l + x * (2 * w * f); R.fxq.quad(l - dn * .6f, q - dn * .6f, q + dn * .6f, l + dn * .6f, {1.f, .42f, .22f}, 1.2f * a, 0, 4); } }
  if (mode != TITLE) { drawTrails(pl, wCol(), 1.6f); float gh = groundAt(pl.p); if (!pl.ground) flat({pl.p.x, gh + .05f, pl.p.z}, .45f, JADE, .5f, 2); if (berserk > 0) { bb(mid(pl), 1.5f, {1.f, .5f, .1f}, .16f, 0); } }
}
static void updateCamera(float dt) {
  if (mode == TITLE) { titleA += dt; float a = .40f + .22f * sinf(titleA * .22f); bool tall = R.cw < R.ch; float d = tall ? 2.9f : 2.15f; V3 f = pl.p + V3{0, tall ? 1.40f : 1.56f, 0}; camEye = f + V3{sinf(a) * d, -.15f + .05f * sinf(titleA * .3f), cosf(a) * d}; V3 r = norm(cross(f - camEye, {0, 1, 0})); camAt = f + (tall ? V3{0, -.38f, 0} : r * -.52f); F.eye = camEye; F.at = camAt; F.fov = 40; F.roll = 0; return; }
  if (dbgCam > 0) { V3 f = (dbgKind >= 0 ? en[0].p : pl.p) + V3{0, dbgY, 0}; F.eye = camEye = f + V3{sinf(camYaw) * dbgCam, camPitch * dbgCam, cosf(camYaw) * dbgCam}; F.at = camAt = f; F.fov = 32; F.roll = 0; return; }
  lastLook += dt; if (touch && lastLook > .9f && pl.st == P_MOVE && lenXZ(mv) > .3f) { float d = wrapA(pl.yaw - camYaw); if (fabsf(d) < 2.4f) camYaw += d * dt * .9f; }
  if (touch && lastLook > .7f && pl.st == P_ATK) { float d = wrapA(pl.yaw - camYaw); if (fabsf(d) > .5f) camYaw += (d - copysignf(.5f, d)) * dt * 2.6f; }
  if (camPitch > .05f && lastLook > 2 && touch) camPitch = damp(camPitch, .2f, 1, dt);
  float sp = lenXZ(pl.v); bool boss = false; for (auto& e : en) if (e.kind == ARCHON && alive(e)) boss = true; float want = 5.0f + (sp > 5 ? .5f : 0) + (boss ? 1.4f : 0) + (R.cw < R.ch ? 1.6f : 0); camDist = damp(camDist, want, 3, dt); V3 at = pl.p + V3{0, 1.50f, 0}; camAt.x = damp(camAt.x, at.x, 16, dt); camAt.z = damp(camAt.z, at.z, 16, dt); camAt.y = damp(camAt.y, at.y, 9, dt); V3 b{sinf(camYaw) * cosf(camPitch), -sinf(camPitch), cosf(camYaw) * cosf(camPitch)}; V3 r{-cosf(camYaw), 0, sinf(camYaw)}; V3 pv = camAt + r * .38f + V3{0, .12f, 0}; float d = camDist;
  for (float q = .5f; q < camDist; q += .15f) { V3 p = pv - b * q; bool in = fabsf(p.x) > 21 || fabsf(p.z) > 31; for (auto& k : arenas[arena].blocks) if (fabsf(p.x - k.x) < k.hx + .25f && fabsf(p.z - k.z) < k.hz + .25f && p.y > k.y0 - .25f && p.y < k.y1 + .25f) in = true; if (in) { d = std::max(q - .2f, .8f); break; } }
  static float cd = 5; cd = d < cd ? damp(cd, d, 30, dt) : damp(cd, d, 5, dt); V3 e = pv - b * cd; e.y = std::max(e.y, .28f); float s = shake * shake * .55f + shake * .04f; e += V3{sinf(T * 71) * s, sinf(T * 83 + 1) * s, sinf(T * 67 + 2) * s}; camEye = e; F.eye = e; F.at = pv + b * 3 + V3{0, sinf(T * 90) * s * .8f, 0}; F.roll = sinf(T * 61) * s * .16f; F.fov = damp(F.fov, 62 + (pl.st == P_DODGE ? 9 : 0) + (slowOn ? 6 : 0) + (berserk > 0 ? 3 : 0) - punch * 2.5f, 9, dt);
}
static void scene(int pass) {
  Arena& A = arenas[arena]; Prog& P = *R.cur; float ow = .0075f; auto col = [&](int i) { Fighter& e = en[i]; if (pass == 1 || pass == 2) { P.f("uFlash", e.flash * .75f); float g = e.st == E_ATK && e.hitI == 0 ? 1 + 2.2f * clampf(e.t / .1f, 0, 1) : 1; bool sd = e.kind == SHADE; P.v3("uGlow", sd ? V3{.9f * g, .6f * g, 2.6f * g} : V3{g, g, g}); P.v3("uRim", sd ? V3{.45f, .15f, .9f} : e.hp < e.maxhp * .5f && e.kind == ARCHON ? V3{1.1f, .25f, .08f} : V3{.10f, .55f, .42f}); } };
  // fast culling: skip characters behind the camera in the colour passes
  V3 z = norm(F.at - F.eye); for (int i = 0; i < NE; i++) { auto& e = en[i]; if (e.st == E_NONE) continue; if (pass && dot(mid(e) - F.eye, z) < -1.5f) continue; col(i); if (pass == 3) P.f("uOut", ow); R.bones(e.rig.skin); R.draw(body[e.kind], 0); }
  if (pass == 1 || pass == 2) { P.f("uFlash", pl.flash * .6f); P.v3("uGlow", berserk > 0 ? V3{2, 1.5f, 1} : V3{1, 1, 1}); P.v3("uRim", berserk > 0 ? V3{1.5f, .65f, .12f} : V3{.10f, 1.05f, .70f}); }
  R.bones(pl.rig.skin); { bool lo = pass < 2 || (mode != TITLE && R.scale < .8f); Mesh& hm = lo ? heroLow : body[HERO]; int c = hm.count; if (pass == 0 || pass == 3) hm.count = lo ? heroCast : heroFull; R.draw(hm, 0); hm.count = c; } /* glasses and loose hair get no shadow or ink */ if (mode != TITLE) { if (weapon == W_AXES && thr.t >= 0) R.draw(axe1, 0); else R.draw(wpn[weapon], 0); }
  if (thr.t >= 0) { Xf X = trans(thr.p) * euler(0, atan2f(thr.v.x, thr.v.z) / D2R, 0) * euler(thr.a / D2R, 0, 0) * trans(V3{.232f, -.86f, -.30f}); float b[NB * 12]; for (int k = 0; k < NB; k++) { float* s = b + k * 12; s[0] = X.x.x; s[1] = X.y.x; s[2] = X.z.x; s[3] = X.t.x; s[4] = X.x.y; s[5] = X.y.y; s[6] = X.z.y; s[7] = X.t.y; s[8] = X.x.z; s[9] = X.y.z; s[10] = X.z.z; s[11] = X.t.z; } static Mesh ra; if (!ra.count) { ra = axeMesh(-1); upload(ra); } R.bones(b); R.draw(ra, 0); }
  if (pass == 1 || pass == 2) { P.f("uFlash", 0); P.v3("uGlow", {1, 1, 1}); } if (pass != 3) { R.draw(shardM, 2); R.draw(A.body, 1); if (pass == 2) R.draw(A.floor, 1); }
}
static void buildShards() {
  Mesh& m = shardM; m.v.clear(); m.i.clear(); static const V3 t[] = {{0, 1, 0}, {.9f, -.5f, .2f}, {-.6f, -.4f, .8f}, {-.3f, -.6f, -.9f}}; for (auto& s : shards) { float c = cosf(s.a), n = sinf(s.a), k = s.size * std::min(1.f, s.life * 2); V3 q[4]; for (int i = 0; i < 4; i++) { V3 v = t[i]; q[i] = s.p + (v * c + cross(s.ax, v) * n + s.ax * (dot(s.ax, v) * (1 - c))) * k; } m.paint(s.c, s.mat); auto tr = [&](int a, int b, int d) { size_t i0 = m.i.size(); int o = m.vert(q[a]); m.vert(q[b]); m.vert(q[d]); m.tri(o, o + 1, o + 2); m.normals(i0); }; tr(0, 2, 1); tr(0, 3, 2); tr(0, 1, 3); tr(1, 2, 3); } upload(m, true);
}
static Pose runePoseDbg(float ph, bool) { return runPose(P_guard, ph, 1, 0); }
static void frame() {
  static double last = 0; double now = emscripten_get_now(); float raw = last ? (float)(now - last) : 16; last = now; if (raw > 400) raw = 16; float dt = std::min(raw / 1000, .045f);
  frameMs = mix(frameMs, raw, .04f); static float qT = 0; qT += raw / 1000; if (autoQ && qT > 1.2f) { qT = 0; if (frameMs > 21 && R.scale > .5f) { R.scale -= .1f; if (R.scale < .75f) R.reflect = false; } else if (frameMs < 13.5f && R.scale < 1) R.scale += .05f; }
  if (R.cw < 4 || R.ch < 4) return; int w = std::max(64, (int)(R.cw * R.scale)) & ~1, h = std::max(64, (int)(R.ch * R.scale)) & ~1; R.resize(w, h);
  if (paused || mode == RUNE) dt = mode == RUNE ? dt * .12f : 0;
  float ui = std::min(raw / 1000, .045f); T += dt; asmT += dt; if (mode != TITLE && asmT < 4) asmT += dt * .4f;
  if (overT < 0 && mode == PLAY) { overT -= dt; if (overT < -2.4f) { overT = 0; mode = RUNE; ev(RUNES, offer[0] | offer[1] << 8 | offer[2] << 16, 0); } }
  slowV = damp(slowV, slowOn ? 1 : slowMo > 0 ? .55f : 0, 12, ui); slowMo = std::max(0.f, slowMo - dt); shake = std::max(0.f, shake - ui * 1.7f); punch = damp(punch, 0, 9, ui); hurtV = damp(hurtV, pl.maxhp > 0 && mode == PLAY && pl.hp < pl.maxhp * .28f ? .28f + .12f * sinf(T * 5) : 0, 4, ui); fade += clampf(fadeTo - fade, -ui * 2.2f, ui * 1.4f);
  if (slowOn) { focus -= dt * 20 / (1 + .4f * runes[R_HOURGLASS]); if (focus <= 0) { focus = 0; slowOn = false; ev(SLOWOFF, 1, 0); } } else if (mode == PLAY) focus = std::min(100.f, focus + dt * 1.5f); if (berserk > 0) { berserk -= dt; if (berserk <= 0) rage = 0; } if (comboT > 0) { comboT -= dt * (slowOn ? .4f : 1); if (comboT <= 0) combo = 0; }
  float g = 1; if (stopT > 0) { stopT -= dt; g = .04f; } float tp = dt * g * (slowMo > 0 ? .45f : 1), tw = dt * g * (slowOn ? .24f : 1) * (slowMo > 0 ? .28f : 1);
  if (mode == TITLE) { pl.cur = P_hero; float b = sinf(T * 1.5f); pl.cur.v[SPINE * 3] += b * .9f; pl.cur.v[LA * 3 + 2] += b; pl.cur.v[RA * 3 + 2] -= b; pl.cur.v[HEAD * 3] = -8 + b * .6f; pl.v = {}; pl.p = {0, groundAt({0, 5, 0}), 0}; pl.yaw = 0; pl.ground = true; solve(pl, false, dt); F.L[0] = {{1.3f, 2.3f, 1.6f}, {1.f, .82f, .58f}, 3.4f, 0}; F.L[1] = {{-1.5f, 1.9f, .9f}, {.2f, .9f, .7f}, 1.5f, 0}; }
  else if (dbgPose >= 0) { // pose viewer used by the contact-sheet test
    inter = 99; int id = (int)dbgPose; Fighter& f = dbgKind >= 0 ? en[0] : pl; f.p = {0, 0, dbgKind >= 0 ? 0.f : (float)-50 * (dbgKind >= 0)}; f.yaw = 0; f.ground = true; f.v = {}; pl.p = {0, 0, 0}; if (dbgKind >= 0) { f.kind = dbgKind; f.st = E_MOVE; f.scale = KDEF[dbgKind].scale; f.hp = f.maxhp = 10; pl.p = {0, 0, -14}; pl.cur = P_hero; solve(pl, false, 0); }
    if (id >= 100) f.cur = id == 100 ? runePoseDbg(pl.t, false) : id == 101 ? P_hitA : id == 102 ? P_hitB : id == 103 ? P_down : id == 104 ? P_dash : id == 105 ? P_air : id == 106 ? P_airUp : id == 107 ? P_spear : id == 108 ? P_shield : id == 109 ? P_axes : id == 110 ? P_guard : id == 111 ? P_staff : id == 112 ? P_ham : id == 114 ? Pose(P_hero).s(HEAD, -9, 4, 0) : P_enemy; else f.cur = ST[id].c.at(ST[id].nh ? ST[id].hit[0] + .005f : .18f);
    bool two = id < 100 ? ST[id].twoHand : id == 107 || id == 111 || id == 112; f.tailX = 15; solve(f, two, 0); }
  else { updatePlayer(tp); updateThrown(tp); for (auto& e : en) updateEnemy(e, tw); updateWaves(dt * (slowMo > 0 ? .4f : 1)); if (mode == PLAY) updateArena(tw); }
  updateFx(mode == TITLE ? dt : tw); updateCamera(std::max(dt, 1e-4f)); buildShards(); drawFx();
  static const V3 TONE[N_ARENA][4] = {{{.010f, .050f, .050f}, {.15f, .33f, .31f}, {.03f, .62f, .42f}, {.75f, .42f, .10f}}, {{.030f, .024f, .072f}, {.25f, .25f, .42f}, {.42f, .16f, .95f}, {.05f, .72f, .62f}}, {{.060f, .034f, .018f}, {.36f, .28f, .20f}, {.95f, .38f, .08f}, {.55f, .62f, .12f}}, {{.052f, .013f, .013f}, {.33f, .25f, .26f}, {.85f, .10f, .08f}, {.95f, .45f, .08f}}};
  F.fog = TONE[arena][0]; F.amb = TONE[arena][1]; F.auA = TONE[arena][2]; F.auB = TONE[arena][3]; F.t = T; F.asmT = mode == TITLE ? std::max(asmT, 0.f) : asmT; F.hurt = hurtV; F.slow = slowV; F.punch = punch; F.fade = fade; F.focus = pl.p; F.wave[0] = wavePos.x; F.wave[1] = wavePos.z; F.wave[2] = waveR; F.wave[3] = waveR >= 0 ? waveK : 0; R.render(F, scene);
  float bh = -1; for (auto& e : en) if (e.kind == ARCHON && e.st != E_NONE) bh = std::max(0.f, e.hp / e.maxhp);
  float H[] = {(float)mode, pl.hp, pl.maxhp, focus, rage, (float)slowOn, shockCd / (7 * powf(.78f, runes[R_QUAKE])), (float)wave, hud[8], (float)score, (float)combo, comboT / 3.2f, (float)weapon, bh, (float)bestCombo, 1000 / frameMs, (float)unlocks, (float)kills, berserk / 9, (float)arena, inter > 0 && inter < 90 ? inter : 0, R.scale, pl.p.x, pl.p.y, pl.p.z}; memcpy(hud, H, sizeof H);
}
extern "C" {
EMSCRIPTEN_KEEPALIVE float* g_hud() { return hud; }
EMSCRIPTEN_KEEPALIVE void g_resize(int w, int h) { R.cw = w; R.ch = h; emscripten_set_canvas_element_size("#c", w, h); }
EMSCRIPTEN_KEEPALIVE void g_move(float x, float y) { V3 f = fwd(camYaw), r{-f.z, 0, f.x}; float l = sqrtf(x * x + y * y); if (l > 1) { x /= l; y /= l; } mv = f * y + r * x; }
EMSCRIPTEN_KEEPALIVE void g_look(float x, float y) { if (mode != PLAY) return; lastLook = 0; camYaw = wrapA(camYaw - x); camPitch = clampf(camPitch + y, -.35f, 1.15f); }
EMSCRIPTEN_KEEPALIVE void g_btn(int b) {
  if (mode != PLAY || paused || pl.st == P_DEADS) return;
  if (b == B_LIGHT) bufL = .28f; if (b == B_HEAVY) bufH = .30f; if (b == B_JUMP) bufJ = .16f; if (b == B_DODGE) bufD = .20f;
  if (b == B_SLOW) { if (slowOn) { slowOn = false; ev(SLOWOFF, 1, 0); } else if (focus > 20) { slowOn = true; ev(SLOWON, 1, 0); ring(mid(pl), .3f, 12, .6f, .1f, JADE); } }
  if (b == B_SHOCK && shockCd <= 0 && pl.st != P_HURT && pl.st != P_DIVE) { shockCd = 7 * powf(.78f, runes[R_QUAKE]); pl.blend(.06f); pl.st = P_SLAMMING; pl.t = 0; pl.hitI = 0; if (!pl.ground) pl.v.y = -22; ev(WHOOSH, .5f, 0); }
  if (b == B_RAGE && rage >= 100 && berserk <= 0) { berserk = 9; ev(RAGE, 1, 0); pl.hp = std::min(pl.maxhp, pl.hp + 15); blast(pl.p, 5, 15, 12, 6, GOLD, true); slowMo = .35f; }
  int w = b == B_NEXT ? -1 : b - B_W0; if (b == B_NEXT) { w = weapon; do w = (w + 1) % N_WPN; while (!(unlocks >> w & 1)); } if (w >= 0 && w < N_WPN && (unlocks >> w & 1) && w != weapon) { weapon = w; if (pl.st == P_MOVE) pl.blend(.12f); pl.chain = 0; ev(CLANG, 1.6f, .4f); for (int i = 0; i < 14; i++) part(pl.rig.w[i & 1 ? RH : LH].t, rndDir() * 2, .3f, .06f, wCol(), 0, 0, 3); }
}
EMSCRIPTEN_KEEPALIVE void g_start(int a) { beginRun(a); }
EMSCRIPTEN_KEEPALIVE void g_title() { mode = TITLE; pl = Fighter(); for (auto& e : en) e.st = E_NONE; bolts.clear(); bossW.clear(); orbs.clear(); slowOn = false; slowMo = berserk = 0; asmT = 0; fade = 0; fadeTo = 1; }
EMSCRIPTEN_KEEPALIVE void g_rune(int i) { if (mode != RUNE) return; int r = offer[i]; runes[r]++; if (r == R_VIGOR) { pl.maxhp += 25; pl.hp += 45; if (pl.hp > pl.maxhp) pl.hp = pl.maxhp; } mode = PLAY; inter = 1.6f; overT = 0; ring(mid(pl), .2f, 8, .5f, .1f, GOLD); ev(PICKUP, .8f, 0); if (nextArena >= 0) { arena = nextArena; nextArena = -1; asmT = 0; fade = 0; pl.p = {0, groundAt({0, 5, -5}), -5}; pl.v = {}; camAt = pl.p + V3{0, 1.5f, 0}; shards.clear(); orbs.clear(); bolts.clear(); bossW.clear(); inter = 3.6f; ev(ARENA, arena, 1); } }
EMSCRIPTEN_KEEPALIVE void g_pause(int p) { paused = p; }
EMSCRIPTEN_KEEPALIVE void g_touch(int t) { touch = t; }
EMSCRIPTEN_KEEPALIVE void g_unlock(int m) { unlocks = m | 7; }
EMSCRIPTEN_KEEPALIVE void g_quality(int q) { autoQ = q == 0; if (q == 1) { R.scale = .55f; R.reflect = false; } if (q == 2) { R.scale = 1; R.reflect = true; } if (q == 0) R.reflect = true; }
EMSCRIPTEN_KEEPALIVE void g_arena(int a) { arena = a; asmT = 0; }
// test hooks: jump to a wave, spawn one enemy kind, freeze a pose
EMSCRIPTEN_KEEPALIVE void g_dbg(int c, float a) { if (c == 0) { wave = (int)a - 1; for (auto& e : en) e.st = E_NONE; qn = qi = 0; inter = .1f; } if (c == 1) spawn((int)a); if (c == 2) pl.hp = a; if (c == 3) { rage = focus = 100; shockCd = 0; } if (c == 4) for (int k = 0; k < NE; k++) if (alive(en[k]) && en[k].st != E_DROP) hitEnemy(k, a, fwd(pl.yaw), 8, 6, true); if (c == 5) { camYaw = a; } if (c == 6) inter = a; if (c == 7) pl.yaw = a; if (c == 8) runes[(int)a]++; if (c == 9) asmT = a; if (c == 10) dbgCam = a; if (c == 11) camPitch = a; if (c == 12) dbgPose = a; if (c == 16) dbgY = a; if (c == 13) weapon = (int)a; if (c == 14) dbgKind = (int)a; if (c == 15) pl.t = a; }
}
int main() {
  srand((unsigned)emscripten_get_now()); if (!R.init()) { EM_ASM({ if (globalThis.onGameFail) onGameFail(); }); return 0; } initAnim();
  Look h{INKC, {.055f, .057f, .062f}, JADE, {.1f, .1f, .1f}, 1.06f, .70f, true, HERO}; double t0 = emscripten_get_now(); body[HERO] = hero::build(1.12f); heroFull = hero::noShades; heroLow = hero::build(2.f); heroCast = hero::noShades; upload(heroLow); printf("hero triangles %d / %d in %d ms\n", (int)body[HERO].i.size() / 3, (int)heroLow.i.size() / 3, (int)(emscripten_get_now() - t0));
  Col ash{.40f, .405f, .42f}, un{.12f, .12f, .13f}, pt{.56f, .57f, .58f}; body[SENTRY] = humanoid({ash, un, EMBER, pt, 1.f, .56f, false, SENTRY}); body[STALKER] = humanoid({{.27f, .27f, .30f}, un, EMBER, pt, .92f, .70f, false, STALKER}); body[LANCER] = humanoid({{.50f, .47f, .42f}, un, {1.f, .45f, .12f}, {.62f, .50f, .30f}, .96f, .40f, false, LANCER}); body[BULWARK] = humanoid({{.30f, .31f, .33f}, un, EMBER, {.48f, .49f, .51f}, 1.28f, .54f, false, BULWARK}); body[SHADE] = humanoid({{.14f, .13f, .17f}, {.07f, .07f, .09f}, {.75f, .45f, 1.f}, {.36f, .34f, .42f}, .94f, .46f, false, SHADE}); body[ARCHON] = humanoid({{.66f, .62f, .55f}, un, EMBER, {.80f, .60f, .28f}, 1.16f, .30f, false, ARCHON});
  for (auto& b : body) upload(b); for (int w = 1; w < N_WPN; w++) { wpn[w] = weaponMesh(w); upload(wpn[w]); } axe1 = axeMesh(1); upload(axe1); for (int i = 0; i < N_ARENA; i++) { arenas[i] = makeArena(i); upload(arenas[i].floor); upload(arenas[i].body); }
  pl.cur = P_hero; EM_ASM({ if (globalThis.onGameReady) onGameReady(); }); emscripten_set_main_loop(frame, 0, 0); return 0;
}
