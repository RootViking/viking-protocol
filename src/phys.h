// Jolt Physics: level collision, character movement, ragdolls, breakable props and debris.
#pragma once
#include "anim.h"
#include <Jolt/Jolt.h>
#include <Jolt/RegisterTypes.h>
#include <Jolt/Core/Factory.h>
#include <Jolt/Core/TempAllocator.h>
#include <Jolt/Core/JobSystemSingleThreaded.h>
#include <Jolt/Physics/PhysicsSettings.h>
#include <Jolt/Physics/PhysicsSystem.h>
#include <Jolt/Physics/Collision/Shape/BoxShape.h>
#include <Jolt/Physics/Collision/Shape/CapsuleShape.h>
#include <Jolt/Physics/Collision/Shape/CylinderShape.h>
#include <Jolt/Physics/Collision/Shape/RotatedTranslatedShape.h>
#include <Jolt/Physics/Collision/RayCast.h>
#include <Jolt/Physics/Collision/CastResult.h>
#include <Jolt/Physics/Collision/CollisionCollectorImpl.h>
#include <Jolt/Physics/Body/BodyCreationSettings.h>
#include <Jolt/Physics/Constraints/SwingTwistConstraint.h>
#include <Jolt/Physics/Character/CharacterVirtual.h>
#include <Jolt/Physics/Constraints/SwingTwistConstraint.h>
#include <memory>
namespace phys {
using namespace JPH;
inline JPH::Vec3 J(V3 a) { return JPH::Vec3(a.x, a.y, a.z); }
inline V3 G(JPH::Vec3Arg a) { return {a.GetX(), a.GetY(), a.GetZ()}; }
inline Quat JQ(const Xf& x) { return Mat44(Vec4(J(norm(x.x)), 0), Vec4(J(norm(x.y)), 0), Vec4(J(norm(x.z)), 0), Vec4(0, 0, 0, 1)).GetQuaternion().Normalized(); }
inline Xf GX(const RMat44& m) { return {G(m.GetAxisX()), G(m.GetAxisY()), G(m.GetAxisZ()), G(m.GetTranslation())}; }
enum { L_WORLD, L_PROP, L_RAG, L_CHAR, L_N };
struct BPI final : BroadPhaseLayerInterface { uint GetNumBroadPhaseLayers() const override { return 2; } BroadPhaseLayer GetBroadPhaseLayer(ObjectLayer l) const override { return BroadPhaseLayer(l == L_WORLD ? 0 : 1); } };
struct OBF final : ObjectVsBroadPhaseLayerFilter { bool ShouldCollide(ObjectLayer a, BroadPhaseLayer b) const override { return a == L_WORLD ? b == BroadPhaseLayer(1) : a != L_RAG || true; } };
struct OPF final : ObjectLayerPairFilter { bool ShouldCollide(ObjectLayer a, ObjectLayer b) const override { if (a == L_WORLD && b == L_WORLD) return false; if (a == L_RAG && b == L_RAG) return false; if (a == L_CHAR || b == L_CHAR) return a == L_WORLD || b == L_WORLD || a == L_PROP || b == L_PROP; return true; } };
inline BPI bpi; inline OBF obf; inline OPF opf; inline PhysicsSystem* sys; inline TempAllocatorImpl* tmp; inline JobSystemSingleThreaded* jobs; inline std::vector<BodyID> world; inline float acc = 0;
struct Prop { BodyID id; int kind; float life; V3 half; Col c; int mat; float hp; }; inline std::vector<Prop> props;
struct Solid { V3 c, h; float yaw = 0, pitch = 0; int mat = 0; };
inline Xf solidXf(const Solid& s) { Xf r = euler(s.pitch, s.yaw, 0); r.t = s.c; return r; }
inline void init() {
  RegisterDefaultAllocator(); Factory::sInstance = new Factory(); RegisterTypes(); tmp = new TempAllocatorImpl(12 * 1024 * 1024); jobs = new JobSystemSingleThreaded(cMaxPhysicsJobs); sys = new PhysicsSystem(); sys->Init(2048, 0, 4096, 2048, bpi, obf, opf); sys->SetGravity(Vec3(0, -20, 0));
}
inline BodyInterface& bi() { return sys->GetBodyInterface(); }
inline void clearProps() { for (auto& p : props) { bi().RemoveBody(p.id); bi().DestroyBody(p.id); } props.clear(); }
inline void load(const std::vector<Solid>& S) {
  clearProps(); for (auto id : world) { bi().RemoveBody(id); bi().DestroyBody(id); } world.clear();
  for (auto& s : S) { BodyCreationSettings b(new BoxShape(J(s.h), .02f), J(s.c), JQ(solidXf(s)), EMotionType::Static, L_WORLD); b.mFriction = .8f; world.push_back(bi().CreateAndAddBody(b, EActivation::DontActivate)); } sys->OptimizeBroadPhase();
}
inline BodyID addSolid(const Solid& s, bool moving = false) { BodyCreationSettings b(new BoxShape(J(s.h), .02f), J(s.c), JQ(solidXf(s)), moving ? EMotionType::Kinematic : EMotionType::Static, L_WORLD); b.mFriction = .8f; return bi().CreateAndAddBody(b, moving ? EActivation::Activate : EActivation::DontActivate); }
inline void drop(BodyID& id) { if (id.IsInvalid()) return; bi().RemoveBody(id); bi().DestroyBody(id); id = BodyID(); }
inline void addProp(int kind, V3 p, V3 h, V3 v, V3 av, float life, Col c, int mat, float hp = 0) {
  if (props.size() > 190) { for (size_t i = 0; i < props.size(); i++) if (props[i].life < 1e5f) { bi().RemoveBody(props[i].id); bi().DestroyBody(props[i].id); props.erase(props.begin() + i); break; } }
  V3 hh{std::max(h.x, .03f), std::max(h.y, .03f), std::max(h.z, .03f)}; BodyCreationSettings b(new BoxShape(J(hh), .012f), J(p), Quat::sEulerAngles(Vec3(av.x, av.y, av.z)), EMotionType::Dynamic, L_PROP); b.mLinearVelocity = J(v); b.mAngularVelocity = J(av); b.mFriction = .6f; b.mRestitution = .25f; b.mAngularDamping = .4f; b.mOverrideMassProperties = EOverrideMassProperties::CalculateInertia; b.mMassPropertiesOverride.mMass = clampf(8 * hh.x * hh.y * hh.z * 420, .4f, 60); BodyID id = bi().CreateAndAddBody(b, EActivation::Activate); if (!id.IsInvalid()) props.push_back({id, kind, life, h, c, mat, hp});
}
// ray against the level only
inline bool ray(V3 o, V3 d, float& t, V3* n = nullptr) { // d carries the length
  RRayCast r{J(o), J(d)}; RayCastResult h; SpecifiedBroadPhaseLayerFilter bf(BroadPhaseLayer(0)); SpecifiedObjectLayerFilter of(L_WORLD); if (!sys->GetNarrowPhaseQuery().CastRay(r, h, bf, of)) return false; t = h.mFraction;
  if (n) { BodyLockRead l(sys->GetBodyLockInterface(), h.mBodyID); if (l.Succeeded()) *n = G(l.GetBody().GetWorldSpaceSurfaceNormal(h.mSubShapeID2, r.GetPointOnRay(h.mFraction))); } return true;
}
inline float groundY(V3 p, float reach = 60) { float t; return ray(p + V3{0, .45f, 0}, {0, -reach, 0}, t) ? p.y + .45f - reach * t : -99.f; }
struct Mover { Ref<CharacterVirtual> c; float r = 0, h = 0; V3 wall; bool hasWall = false;
  void make(float rad, float height) { r = rad; h = height; float hh = height * .5f - rad; Ref<CharacterVirtualSettings> s = new CharacterVirtualSettings(); s->mShape = RotatedTranslatedShapeSettings(Vec3(0, hh + rad, 0), Quat::sIdentity(), new CapsuleShape(hh, rad)).Create().Get(); s->mMaxSlopeAngle = DegreesToRadians(52); s->mMaxStrength = 180; s->mMass = 90; s->mSupportingVolume = Plane(Vec3::sAxisY(), -rad); s->mPredictiveContactDistance = .08f; c = new CharacterVirtual(s, RVec3::sZero(), Quat::sIdentity(), 0, sys); }
  void move(V3& p, V3& v, float dt, bool& ground) {
    if (dt < 1e-5f) return; c->SetPosition(J(p)); c->SetLinearVelocity(J(v)); CharacterVirtual::ExtendedUpdateSettings u; bool up = v.y > .5f; u.mStickToFloorStepDown = ground && !up ? Vec3(0, -.45f, 0) : Vec3::sZero(); u.mWalkStairsStepUp = ground && !up ? Vec3(0, .45f, 0) : Vec3::sZero();
    c->ExtendedUpdate(dt, Vec3(0, -20, 0), u, sys->GetDefaultBroadPhaseLayerFilter(L_CHAR), sys->GetDefaultLayerFilter(L_CHAR), {}, {}, *tmp); p = G(c->GetPosition()); hasWall = false; float best = .35f;
    for (auto& k : c->GetActiveContacts()) if (k.mHadCollision || k.mDistance < .02f) { V3 n = G(k.mContactNormal); if (fabsf(n.y) < best && k.mMotionTypeB != EMotionType::Dynamic) { best = fabsf(n.y); wall = norm({n.x, 0, n.z}); hasWall = true; } if (n.y < -.6f && v.y > 0) v.y = 0; }
    ground = !up && c->GetGroundState() == CharacterBase::EGroundState::OnGround; if (ground && v.y < 0) v.y = 0;
  } };
// ---- ragdolls ----
static const int RB[11] = {HIPS, CHEST, HEAD, LA, LF, RA, RF, LT, LS, RT, RS}, RP[11] = {-1, 0, 1, 1, 3, 1, 5, 0, 7, 0, 9};
struct Ragdoll { BodyID id[11]; Ref<Constraint> con[11]; Vec3 off[11]; bool on = false; float t = 0;
  // Limbs keep the speed they had, the blow lands on one part of the body, and for a moment the muscles still fight for a guarding pose
  void tense(const Quat* rel) { for (int k = 1; k < 11; k++) if (con[k]) { auto* c = static_cast<SwingTwistConstraint*>(con[k].GetPtr()); c->SetTargetOrientationBS(rel[k]); c->SetSwingMotorState(EMotorState::Position); c->SetTwistMotorState(EMotorState::Position); } tired = false; }
  bool tired = true; void tick(float dt, bool dead) { t += dt; if (!on || tired) return; float k = clampf(1 - t / (dead ? .45f : 1.3f), 0, 1); for (int q = 1; q < 11; q++) if (con[q]) { auto* c = static_cast<SwingTwistConstraint*>(con[q].GetPtr()); float N = (q < 3 ? 190.f : 75.f) * k * k; c->GetSwingMotorSettings().SetTorqueLimit(N); c->GetTwistMotorSettings().SetTorqueLimit(N); if (k <= 0) { c->SetSwingMotorState(EMotorState::Off); c->SetTwistMotorState(EMotorState::Off); } } if (k <= 0) tired = true; }
  void start(const Xf* w, float sc, V3 v, V3 hit, const V3* pv = nullptr, int at = 1) {
    stop(); on = true; t = 0; tired = true; static const float LEN[11] = {.16f, .30f, .20f, .27f, .28f, .27f, .28f, .43f, .42f, .43f, .42f}, RAD[11] = {.13f, .16f, .10f, .055f, .05f, .055f, .05f, .085f, .065f, .085f, .065f}, MS[11] = {14, 22, 6, 4, 3, 4, 3, 9, 6, 9, 6};
    for (int k = 0; k < 11; k++) { bool up = k < 3; float L = LEN[k] * sc, R = RAD[k] * sc; off[k] = Vec3(0, up ? (k == 0 ? 0 : L * .42f) : -L * .5f, 0); Quat q = JQ(w[RB[k]]); BodyCreationSettings b(new CapsuleShape(std::max(L * .5f - R, .02f), R), J(w[RB[k]].t) + q * off[k], q, EMotionType::Dynamic, L_RAG); b.mOverrideMassProperties = EOverrideMassProperties::CalculateInertia; b.mMassPropertiesOverride.mMass = MS[k]; b.mFriction = .7f; b.mAngularDamping = .5f; b.mLinearDamping = .08f; b.mMotionQuality = EMotionQuality::LinearCast; V3 own = pv ? pv[RB[k]] * .55f : V3{}; float share = k == at ? .85f : k < 3 ? .32f : k < 7 ? .15f : -.12f; b.mLinearVelocity = J(v + own + hit * share); b.mAngularVelocity = J(cross({0, 1, 0}, hit) * (at == 2 ? .55f : at == 1 ? .38f : .15f)); id[k] = bi().CreateAndAddBody(b, EActivation::Activate); }
    for (int k = 1; k < 11; k++) { SwingTwistConstraintSettings s; s.mSpace = EConstraintSpace::WorldSpace; s.mPosition1 = s.mPosition2 = J(w[RB[k]].t); Quat q = JQ(w[RB[k]]); Vec3 tw = q * (k < 3 ? Vec3::sAxisY() : -Vec3::sAxisY()), pl = q * Vec3::sAxisX(); Quat pq = JQ(w[RB[RP[k]]]); Vec3 tw1 = pq * (k < 3 ? Vec3::sAxisY() : -Vec3::sAxisY()), pl1 = pq * Vec3::sAxisX(); bool hinge = k == 4 || k == 6 || k == 8 || k == 10;
      s.mTwistAxis1 = tw1; s.mPlaneAxis1 = pl1; s.mTwistAxis2 = tw; s.mPlaneAxis2 = pl; s.mNormalHalfConeAngle = DegreesToRadians(hinge ? 75.f : k < 3 ? 32.f : 82.f); s.mPlaneHalfConeAngle = DegreesToRadians(hinge ? 12.f : k < 3 ? 26.f : 70.f); s.mTwistMinAngle = DegreesToRadians(-25); s.mTwistMaxAngle = DegreesToRadians(25); s.mSwingMotorSettings = s.mTwistMotorSettings = MotorSettings(k < 3 ? 5.f : 3.5f, .9f, 1e6f, k < 3 ? 190.f : 75.f);
      BodyID pr[2] = {id[RP[k]], id[k]}; con[k] = bi().CreateConstraint(&s, pr[0], pr[1]); sys->AddConstraint(con[k]); }
  }
  void stop() { if (!on) return; for (int k = 1; k < 11; k++) if (con[k]) { sys->RemoveConstraint(con[k]); con[k] = nullptr; } for (auto& i : id) { bi().RemoveBody(i); bi().DestroyBody(i); } on = false; }
  void push(V3 v) { for (int k = 0; k < 11; k++) bi().AddLinearVelocity(id[k], J(v * (k < 3 ? 1.f : .7f))); }
  V3 pos() { return G(bi().GetPosition(id[0])); } V3 vel() { return G(bi().GetLinearVelocity(id[1])); }
  void read(Xf* w, const V3* B, float sc) { for (int k = 0; k < 11; k++) { RMat44 m = bi().GetWorldTransform(id[k]); int b = RB[k]; w[b] = GX(m); w[b].t = G(m * (-off[k])); } auto fol = [&](int c, int p) { w[c] = w[p]; w[c].t = apply(w[p], (B[c] - B[p]) * sc); }; fol(SPINE, HIPS); w[SPINE].t = mix(w[HIPS].t, w[CHEST].t, .4f); fol(LH, LF); fol(RH, RF); fol(LFT, LS); fol(RFT, RS); fol(TAIL, HIPS); for (int b = 0; b < NB; b++) { w[b].x = w[b].x * sc; w[b].y = w[b].y * sc; w[b].z = w[b].z * sc; } }
};
inline void burst(V3 p, float rad, float power) { for (auto& q : props) { V3 d = G(bi().GetPosition(q.id)) - p; float r = len(d); if (r < rad) { float k = power * (1 - r / rad); bi().AddLinearAndAngularVelocity(q.id, J(norm(d + V3{0, .5f, 0}) * k), J(rndDir() * k)); } } }
inline void step(float dt) { acc = std::min(acc + dt, .05f); while (acc >= 1 / 60.f) { acc -= 1 / 60.f; sys->Update(1 / 60.f, 1, tmp, jobs); } for (size_t i = 0; i < props.size();) { auto& p = props[i]; p.life -= dt; if (p.life <= 0 || bi().GetPosition(p.id).GetY() < -30) { bi().RemoveBody(p.id); bi().DestroyBody(p.id); props[i] = props.back(); props.pop_back(); } else i++; } }
}
