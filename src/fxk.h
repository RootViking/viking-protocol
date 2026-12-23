// Effekseer: authored particle effects drawn into the HDR scene.
#pragma once
#include "math.h"
#include <Effekseer.h>
#include <EffekseerRendererGL.h>
#include <cstdio>
namespace fxk {
enum Id { HIT, BLAST, BOLT, POWER, HEAL, RUIN, SHIELD, ELEC, N }; struct Def { const char16_t* f; float s; };
static const Def D[N] = {{u"/fx/a/hit_eff.efk", .16f}, {u"/fx/c/SonicBoom.efk", .055f}, {u"/fx/c/LightningStrike.efk", .07f}, {u"/fx/b/PowerUp.efk", .30f}, {u"/fx/b/HealPotion2.efk", .11f}, {u"/fx/a/boss_death.efk", .25f}, {u"/fx/b/MagicShield.efk", .30f}, {u"/fx/a/electric_dust.efk", .16f}};
inline EffekseerRendererGL::RendererRef ren; inline Effekseer::ManagerRef man; inline Effekseer::EffectRef eff[N]; inline float frame = 0; inline int loaded = 0;
inline void init() {
  ren = EffekseerRendererGL::Renderer::Create(6000, EffekseerRendererGL::OpenGLDeviceType::OpenGLES3); if (ren == nullptr) { printf("effekseer renderer unavailable\n"); return; } ren->SetRestorationOfStatesFlag(true); man = Effekseer::Manager::Create(6000);
  man->SetSpriteRenderer(ren->CreateSpriteRenderer()); man->SetRibbonRenderer(ren->CreateRibbonRenderer()); man->SetRingRenderer(ren->CreateRingRenderer()); man->SetTrackRenderer(ren->CreateTrackRenderer()); man->SetModelRenderer(ren->CreateModelRenderer()); man->SetTextureLoader(ren->CreateTextureLoader()); man->SetModelLoader(ren->CreateModelLoader()); man->SetMaterialLoader(ren->CreateMaterialLoader()); man->SetCurveLoader(Effekseer::MakeRefPtr<Effekseer::CurveLoader>());
  for (int i = 0; i < N; i++) { eff[i] = Effekseer::Effect::Create(man, D[i].f); if (eff[i] != nullptr) { loaded++; } else printf("effect %d failed\n", i); }
}
inline void play(int id, V3 p, float s = 1, float yaw = 0) { if (man == nullptr || eff[id] == nullptr) return; auto h = man->Play(eff[id], p.x, p.y, p.z); float k = D[id].s * s; man->SetScale(h, k, k, k); man->SetRotation(h, 0, yaw, 0); }
inline void draw(const M4& P, const M4& V, float dt, float t) {
  if (man == nullptr) return; frame += dt * 60; float n = std::min(frame, 4.f); frame = 0; if (n > 0) { Effekseer::Manager::UpdateParameter u; u.DeltaFrame = n; man->Update(u); }
  Effekseer::Matrix44 p, v; memcpy(p.Values, P.m, 64); memcpy(v.Values, V.m, 64); ren->SetTime(t); ren->SetProjectionMatrix(p); ren->SetCameraMatrix(v); if (!ren->BeginRendering()) return; Effekseer::Manager::DrawParameter d; d.ZNear = 0; d.ZFar = 1; d.ViewProjectionMatrix = ren->GetCameraProjectionMatrix(); man->Draw(d); ren->EndRendering();
}
}
