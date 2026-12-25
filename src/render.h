// WebGL2 renderer: shadow map, planar reflection, HDR scene with MSAA, bloom, tone mapping.
#pragma once
#include "mesh.h"
#include "shaders.h"
#include <GLES3/gl3.h>
#include <emscripten/html5.h>
#include <unordered_map>
#include <string>
#include <cstdio>
#include <functional>
struct Prog {
  GLuint id = 0; std::unordered_map<std::string, GLint> loc;
  void make(const char* vs, const char* fs) {
    auto sh = [](GLenum t, const char* s) { GLuint q = glCreateShader(t); glShaderSource(q, 1, &s, 0); glCompileShader(q); GLint ok; glGetShaderiv(q, GL_COMPILE_STATUS, &ok); if (!ok) { char l[2048]; glGetShaderInfoLog(q, 2048, 0, l); printf("SHADER ERROR %s\n", l); } return q; };
    id = glCreateProgram(); glAttachShader(id, sh(GL_VERTEX_SHADER, vs)); glAttachShader(id, sh(GL_FRAGMENT_SHADER, fs)); glLinkProgram(id);
    GLint ok; glGetProgramiv(id, GL_LINK_STATUS, &ok); if (!ok) { char l[2048]; glGetProgramInfoLog(id, 2048, 0, l); printf("LINK ERROR %s\n", l); }
  }
  GLint u(const char* n) { auto it = loc.find(n); if (it != loc.end()) return it->second; return loc[n] = glGetUniformLocation(id, n); }
  void f(const char* n, float a) { glUniform1f(u(n), a); }
  void i(const char* n, int a) { glUniform1i(u(n), a); }
  void v2(const char* n, float a, float b) { glUniform2f(u(n), a, b); }
  void v3(const char* n, V3 a) { glUniform3f(u(n), a.x, a.y, a.z); }
  void m(const char* n, const M4& a) { glUniformMatrix4fv(u(n), 1, 0, a.m); }
};
struct FxV { V3 p; float u, v, t; float c[4]; };
struct Fx {
  std::vector<FxV> v;
  void strip(V3 a, V3 b, V3 c, V3 d, Col k, float add, float u0, float u1) { // a,b at the grip, d,c at the edge; u is age
    FxV q[4] = {{a, u0, -1, 7}, {b, u1, -1, 7}, {c, u1, 1, 7}, {d, u0, 1, 7}}; for (auto& w : q) { w.c[0] = k.r * add; w.c[1] = k.g * add; w.c[2] = k.b * add; w.c[3] = 0; } for (int i : {0, 1, 2, 0, 2, 3}) v.push_back(q[i]);
  }
  void quad(V3 a, V3 b, V3 c, V3 d, Col k, float add, float cover, float type) { // a,b,c,d map to uv corners
    FxV q[4] = {{a, -1, -1, type}, {b, 1, -1, type}, {c, 1, 1, type}, {d, -1, 1, type}};
    for (auto& w : q) { w.c[0] = k.r * add; w.c[1] = k.g * add; w.c[2] = k.b * add; w.c[3] = cover; }
    for (int j : {0, 1, 2, 0, 2, 3}) v.push_back(q[j]);
  }
};
struct Light { V3 p; Col c; float i, decay; };
struct Frame { // everything the game tells the renderer each frame
  V3 eye, at; float fov = 60, roll = 0, t = 0, asmT = 0, hurt = 0, slow = 0, punch = 0, fade = 1, cheer = 0; V3 focus, fog, amb, auA, auB, key, zen, gA, gB, cap; float cov = 1; int arena = 0; float wave[4] = {}; Light L[4], S[4];
};
inline void upload(Mesh& m, bool dyn = false) {
  if (!m.vao) { glGenVertexArrays(1, &m.vao); glGenBuffers(1, &m.vbo); glGenBuffers(1, &m.ibo); }
  glBindVertexArray(m.vao); glBindBuffer(GL_ARRAY_BUFFER, m.vbo); glBufferData(GL_ARRAY_BUFFER, m.v.size() * sizeof(Vtx), m.v.data(), dyn ? GL_DYNAMIC_DRAW : GL_STATIC_DRAW);
  glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, m.ibo); glBufferData(GL_ELEMENT_ARRAY_BUFFER, m.i.size() * 4, m.i.data(), dyn ? GL_DYNAMIC_DRAW : GL_STATIC_DRAW);
  m.count = (int)m.i.size();
  for (int k = 0; k < 5; k++) glEnableVertexAttribArray(k);
  glVertexAttribPointer(0, 3, GL_FLOAT, 0, 36, 0); glVertexAttribPointer(1, 3, GL_FLOAT, 0, 36, (void*)12);
  glVertexAttribPointer(2, 4, GL_UNSIGNED_BYTE, 1, 36, (void*)24); glVertexAttribPointer(3, 4, GL_UNSIGNED_BYTE, 0, 36, (void*)28); glVertexAttribPointer(4, 4, GL_UNSIGNED_BYTE, 1, 36, (void*)32);
  if (!dyn) { std::vector<Vtx>().swap(m.v); std::vector<uint32_t>().swap(m.i); } // the graphics card has it now
}
struct Renderer {
  Prog mesh, depth, sky, fx, down, up, post, ao, aob, envP; GLuint panT = 0, clT = 0, envS = 0, envD = 0, envF = 0, envZ = 0; int envKey = -1, skyOn = 0; GLuint shFar = 0; int farKey = -1; M4 SF; static const int EN = 128; GLuint dpT = 0, aoT[2] = {}, aoF[2] = {}; GLuint faceT = 0, matT = 0; bool matOn = false, skinOn = false; GLuint skinT = 0, lmT[4] = {}; int skinN = 0, lmA = 0; float faceUV[8] = {}; GLuint shTex = 0, shFbo = 0, msFbo = 0, msC = 0, msD = 0, hdrT = 0, hdrF = 0, rfT = 0, rfF = 0, rfD = 0, fxVao, fxVbo, nullVao; GLuint blT[6] = {}, blF[6] = {}; int blW[6], blH[6];
  int W = 0, H = 0, cw = 0, ch = 0; float scale = 1; bool reflect = true, hdr = false; Fx fxq; float fxT = 0; M4 VP; Prog* cur = nullptr; std::function<void(const M4&, const M4&)> extra; int pass = 0; static const int SH = 2048;
  GLuint tex(int w, int h, GLenum in, GLenum f, GLenum t, bool lin = true) { GLuint x; glGenTextures(1, &x); glBindTexture(GL_TEXTURE_2D, x); glTexImage2D(GL_TEXTURE_2D, 0, in, w, h, 0, f, t, 0); GLint q = lin ? GL_LINEAR : GL_NEAREST; glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, q); glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, q); glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE); glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE); return x; }
  GLuint colorTex(int w, int h) { return hdr ? tex(w, h, GL_RGBA16F, GL_RGBA, GL_HALF_FLOAT) : tex(w, h, GL_RGBA8, GL_RGBA, GL_UNSIGNED_BYTE); }
  GLuint fbo(GLuint t) { GLuint f; glGenFramebuffers(1, &f); glBindFramebuffer(GL_FRAMEBUFFER, f); glFramebufferTexture2D(GL_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, GL_TEXTURE_2D, t, 0); return f; }
  bool init() {
    EmscriptenWebGLContextAttributes a; emscripten_webgl_init_context_attributes(&a); a.majorVersion = 2; a.antialias = 0; a.alpha = 0; a.depth = 0; a.powerPreference = EM_WEBGL_POWER_PREFERENCE_HIGH_PERFORMANCE;
    auto c = emscripten_webgl_create_context("#c", &a); if (c <= 0) return false; emscripten_webgl_make_context_current(c);
    hdr = emscripten_webgl_enable_extension(c, "EXT_color_buffer_float") || emscripten_webgl_enable_extension(c, "EXT_color_buffer_half_float");
    mesh.make(VS_MESH, FS_MESH); depth.make(VS_MESH, FS_DEPTH); sky.make(VS_FULL, FS_SKY); fx.make(VS_FX, FS_FX); down.make(VS_FULL, FS_DOWN); up.make(VS_FULL, FS_UP); post.make(VS_FULL, FS_POST); ao.make(VS_FULL, FS_AO); aob.make(VS_FULL, FS_AOB); envP.make(VS_FULL, FS_ENV);
    shTex = tex(SH, SH, GL_DEPTH_COMPONENT24, GL_DEPTH_COMPONENT, GL_UNSIGNED_INT); glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_COMPARE_MODE, GL_COMPARE_REF_TO_TEXTURE); glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_COMPARE_FUNC, GL_LEQUAL);
    glGenFramebuffers(1, &shFbo); glBindFramebuffer(GL_FRAMEBUFFER, shFbo); glFramebufferTexture2D(GL_FRAMEBUFFER, GL_DEPTH_ATTACHMENT, GL_TEXTURE_2D, shTex, 0);
    shFar = tex(SH, SH, GL_DEPTH_COMPONENT24, GL_DEPTH_COMPONENT, GL_UNSIGNED_INT); glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_COMPARE_MODE, GL_COMPARE_REF_TO_TEXTURE); glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_COMPARE_FUNC, GL_LEQUAL); glGenVertexArrays(1, &nullVao); glGenVertexArrays(1, &fxVao); glGenBuffers(1, &fxVbo); glBindVertexArray(fxVao); glBindBuffer(GL_ARRAY_BUFFER, fxVbo);
    for (int k = 0; k < 3; k++) glEnableVertexAttribArray(k);
    glVertexAttribPointer(0, 3, GL_FLOAT, 0, 40, 0); glVertexAttribPointer(1, 3, GL_FLOAT, 0, 40, (void*)12); glVertexAttribPointer(2, 4, GL_FLOAT, 0, 40, (void*)24);
    return true;
  }
  void resize(int w, int h) {
    if (w == W && h == H) return;
    if (W) { GLuint t[] = {hdrT, rfT, dpT, aoT[0], aoT[1]}; glDeleteTextures(5, t); glDeleteFramebuffers(2, aoF); glDeleteTextures(6, blT); GLuint f[] = {msFbo, hdrF, rfF}; glDeleteFramebuffers(3, f); glDeleteFramebuffers(6, blF); GLuint r[] = {msC, msD, rfD}; glDeleteRenderbuffers(3, r); }
    W = w; H = h; GLenum in = hdr ? GL_RGBA16F : GL_RGBA8;
    hdrT = colorTex(W, H); hdrF = fbo(hdrT); dpT = tex(W, H, GL_DEPTH_COMPONENT24, GL_DEPTH_COMPONENT, GL_UNSIGNED_INT, false); glBindFramebuffer(GL_FRAMEBUFFER, hdrF); glFramebufferTexture2D(GL_FRAMEBUFFER, GL_DEPTH_ATTACHMENT, GL_TEXTURE_2D, dpT, 0); for (int k = 0; k < 2; k++) { aoT[k] = tex(W / 2, H / 2, GL_RGBA8, GL_RGBA, GL_UNSIGNED_BYTE); aoF[k] = fbo(aoT[k]); }
    GLint ms = 0; glGetInternalformativ(GL_RENDERBUFFER, in, GL_SAMPLES, 1, &ms); ms = std::min(ms, 4);
    glGenFramebuffers(1, &msFbo); glBindFramebuffer(GL_FRAMEBUFFER, msFbo); glGenRenderbuffers(1, &msC); glGenRenderbuffers(1, &msD);
    glBindRenderbuffer(GL_RENDERBUFFER, msC); glRenderbufferStorageMultisample(GL_RENDERBUFFER, ms, in, W, H); glFramebufferRenderbuffer(GL_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, GL_RENDERBUFFER, msC);
    glBindRenderbuffer(GL_RENDERBUFFER, msD); glRenderbufferStorageMultisample(GL_RENDERBUFFER, ms, GL_DEPTH_COMPONENT24, W, H); glFramebufferRenderbuffer(GL_FRAMEBUFFER, GL_DEPTH_ATTACHMENT, GL_RENDERBUFFER, msD);
    rfT = colorTex(W / 2, H / 2); rfF = fbo(rfT); glGenRenderbuffers(1, &rfD); glBindRenderbuffer(GL_RENDERBUFFER, rfD); glRenderbufferStorage(GL_RENDERBUFFER, GL_DEPTH_COMPONENT24, W / 2, H / 2); glFramebufferRenderbuffer(GL_FRAMEBUFFER, GL_DEPTH_ATTACHMENT, GL_RENDERBUFFER, rfD);
    for (int k = 0; k < 6; k++) { blW[k] = std::max(2, W >> (k + 1)); blH[k] = std::max(2, H >> (k + 1)); blT[k] = colorTex(blW[k], blH[k]); blF[k] = fbo(blT[k]); }
  }
  void bones(const float* b) { glUniform4fv(cur->u("uB"), 123, b); }
  void bonesW(const float* b) { glUniform4fv(cur->u("uB"), 51, b); }
  bool lite = false; float r0 = 0, r1 = 1e9f; V3 eye_; void range(float a, float b) { r0 = a; r1 = b; } // lite: the phone path
  M4 seen; bool cull = false; int drawn = 0; // chunks outside this view are skipped
  bool visible(const Chunk& k) const { if (r0 > 0 || r1 < 1e8f) { float d = lenXZ(k.cell - eye_); if (d < r0 || d >= r1) return false; } const float* m = seen.m; for (int p = 0; p < 6; p++) { int r = p >> 1; float s = p & 1 ? -1.f : 1.f, a = m[3] + s * m[r], b = m[7] + s * m[4 + r], c = m[11] + s * m[8 + r], d = m[15] + s * m[12 + r]; if (a * k.c.x + b * k.c.y + c * k.c.z + d < -k.r * sqrtf(a * a + b * b + c * c)) return false; } return true; }
  void draw(Mesh& m, int mode) {
    if (!m.count) return; cur->i("uMode", mode); cur->i("uBk", m.bk); glBindVertexArray(m.vao); if ((!cull && r1 > 1e8f && r0 <= 0) || m.ch.empty()) { glDrawElements(GL_TRIANGLES, m.count, GL_UNSIGNED_INT, 0); drawn += m.count; return; }
    int a = 0, n = 0; auto go = [&] { if (n) { glDrawElements(GL_TRIANGLES, n, GL_UNSIGNED_INT, (void*)(intptr_t)(a * 4)); drawn += n; } }; for (auto& k : m.ch) { if (!visible(k)) continue; if (n && k.i0 == a + n) { n += k.n; continue; } go(); a = k.i0; n = k.n; } go();
  }
  void use(Prog& p) { cur = &p; glUseProgram(p.id); }
  void full() { glBindVertexArray(nullVao); glDrawArrays(GL_TRIANGLES, 0, 3); }
  void drawSky(const Frame& F, float mir) { V3 z = norm(F.at - F.eye), x = norm(cross(z, {0, 1, 0})), y = cross(x, z); float t = tanf(F.fov * D2R / 2); skyAt(F, x * (t * W / H), y * t, z, mir); }
  void skyAt(const Frame& F, V3 x, V3 y, V3 z, float mir) { use(sky); sky.v3("uZ", z); sky.v3("uX", x); sky.v3("uY", y); sky.f("uT", F.t); sky.v3("uFog", F.fog); sky.v3("uAu", F.auA); sky.v3("uAv", F.auB); sky.v3("uSun", norm({.42f, .8f, .46f})); sky.v3("uKey", F.key); sky.v3("uZen", F.zen); sky.f("uCov", F.cov); sky.f("uLite", lite); sky.f("uMir", mir); sky.f("uSkyOn", skyOn == 3); sky.i("uPan", 0); sky.i("uCl", 1); glBindSampler(0, 0); glBindSampler(1, 0); glActiveTexture(GL_TEXTURE1); glBindTexture(GL_TEXTURE_2D, clT); glActiveTexture(GL_TEXTURE0); glBindTexture(GL_TEXTURE_2D, panT); glDepthMask(0); full(); glDepthMask(1); }
  void bind(const Frame& F, const M4& vp, const M4& S, V3 sun, int ps) {
      use(mesh); mesh.m("uVP", vp); mesh.m("uSVP", S); mesh.f("uOut", 0); mesh.f("uAsm", F.asmT); mesh.f("uCheer", F.cheer); mesh.v3("uCam", ps == 1 ? V3{F.eye.x, F.eye.y, F.eye.z} : F.eye); mesh.v3("uSun", sun); mesh.v3("uFog", F.fog); mesh.v3("uAmb", F.amb); mesh.v2("uRes", W, H); mesh.f("uT", F.t); mesh.f("uFlash", 0); mesh.f("uSlow", F.slow); mesh.f("uReflOn", reflect); mesh.i("uPass", ps); mesh.v3("uRim", F.amb); mesh.v3("uLin", {.02f, .12f, .10f}); mesh.f("uBurn", 0); mesh.v3("uGlow", {1, 1, 1});
      float a[32], c[24]; for (int k = 0; k < 8; k++) { auto& l = k < 4 ? F.L[k] : F.S[k - 4]; a[k * 4] = l.p.x; a[k * 4 + 1] = l.p.y; a[k * 4 + 2] = l.p.z; a[k * 4 + 3] = l.i; c[k * 3] = l.c.r; c[k * 3 + 1] = l.c.g; c[k * 3 + 2] = l.c.b; }
      glUniform4fv(mesh.u("uL"), 8, a); glUniform3fv(mesh.u("uLC"), 8, c); glUniform4fv(mesh.u("uWave"), 1, F.wave);
      mesh.v3("uKey", F.key); mesh.v3("uEnvP", F.cap); mesh.f("uEnvOn", ps != 3 && envKey >= 0); mesh.i("uEnv", 6); glActiveTexture(GL_TEXTURE6); glBindSampler(6, 0); glBindTexture(GL_TEXTURE_CUBE_MAP, envD); mesh.i("uShadowF", 7); mesh.m("uSVF", SF); glActiveTexture(GL_TEXTURE7); glBindSampler(7, 0); glBindTexture(GL_TEXTURE_2D, shFar); mesh.i("uShadow", 0); mesh.i("uRefl", 1); mesh.i("uFace", 2); glUniform4fv(mesh.u("uFu"), 1, faceUV); glUniform4fv(mesh.u("uFv"), 1, faceUV + 4); mesh.i("uTex", 3); mesh.i("uSkin", 4); mesh.i("uLm", 5); mesh.f("uLmOn", lmT[lmA] != 0); glActiveTexture(GL_TEXTURE5); glBindSampler(5, 0); glBindTexture(GL_TEXTURE_2D, lmT[lmA]); mesh.f("uSkinOn", skinOn); mesh.f("uNear", 1); mesh.v3("uTint", {1, 1, 1}); mesh.v3("uTintM", {1, 1, 1}); mesh.v3("uEye", {1, .1f, .01f}); glActiveTexture(GL_TEXTURE4); glBindSampler(4, 0); glBindTexture(GL_TEXTURE_2D_ARRAY, skinT); mesh.f("uTexOn", matOn && (lite || scale >= .6f)); mesh.f("uLite", lite); glActiveTexture(GL_TEXTURE2); glBindSampler(2, 0); glBindTexture(GL_TEXTURE_2D, faceT); glActiveTexture(GL_TEXTURE3); glBindSampler(3, 0); glBindTexture(GL_TEXTURE_2D_ARRAY, matT); glActiveTexture(GL_TEXTURE0); glBindTexture(GL_TEXTURE_2D, shTex); glActiveTexture(GL_TEXTURE1); glBindTexture(GL_TEXTURE_2D, ps == 1 ? 0 : rfT); glActiveTexture(GL_TEXTURE0);
  }
  GLuint cube(int lv) { GLuint x; glGenTextures(1, &x); glBindTexture(GL_TEXTURE_CUBE_MAP, x); glTexStorage2D(GL_TEXTURE_CUBE_MAP, lv, GL_RGBA16F, EN, EN); glTexParameteri(GL_TEXTURE_CUBE_MAP, GL_TEXTURE_MIN_FILTER, GL_LINEAR_MIPMAP_LINEAR); glTexParameteri(GL_TEXTURE_CUBE_MAP, GL_TEXTURE_MAG_FILTER, GL_LINEAR); for (GLenum q : {GL_TEXTURE_WRAP_S, GL_TEXTURE_WRAP_T}) glTexParameteri(GL_TEXTURE_CUBE_MAP, q, GL_CLAMP_TO_EDGE); return x; }
  void farShadows(const Frame& F, const std::function<void(int)>& scene) { // the still parts of the arena, drawn into their own map one time
    if (farKey == F.arena) return; farKey = F.arena; V3 sun = norm({.42f, .8f, .46f}); SF = ortho(97, 1, 260) * lookAt(sun * 130, {0, 0, 0}, {0, 1, 0}); float a0 = r0, a1 = r1; r0 = 0; r1 = 1e9f;
    glBindFramebuffer(GL_FRAMEBUFFER, shFbo); glFramebufferTexture2D(GL_FRAMEBUFFER, GL_DEPTH_ATTACHMENT, GL_TEXTURE_2D, shFar, 0); glEnable(GL_DEPTH_TEST); glDepthFunc(GL_LEQUAL); glDisable(GL_CULL_FACE); glDisable(GL_BLEND); glViewport(0, 0, SH, SH); glClear(GL_DEPTH_BUFFER_BIT); use(depth); depth.m("uVP", SF); depth.f("uOut", 0); depth.f("uAsm", 99); depth.f("uT", 0); depth.f("uCheer", 0); pass = 3; cull = false; glEnable(GL_POLYGON_OFFSET_FILL); glPolygonOffset(2, 4); scene(3); glDisable(GL_POLYGON_OFFSET_FILL);
    glFramebufferTexture2D(GL_FRAMEBUFFER, GL_DEPTH_ATTACHMENT, GL_TEXTURE_2D, shTex, 0); r0 = a0; r1 = a1;
  }
  // photographs the arena once from inside: six faces, then blurred copies for rough surfaces
  void capture(Frame F, const std::function<void(int)>& scene) {
    int key = F.arena * 8 + matOn * 4 + skyOn; if (key == envKey || !hdr) return; glActiveTexture(GL_TEXTURE6);
    if (!envS) { envS = cube(8); envD = cube(6); glGenFramebuffers(1, &envF); glGenRenderbuffers(1, &envZ); glBindRenderbuffer(GL_RENDERBUFFER, envZ); glRenderbufferStorage(GL_RENDERBUFFER, GL_DEPTH_COMPONENT24, EN, EN); }
    F.asmT = 99; F.hurt = 0; F.eye = F.cap; F.wave[3] = 0; for (auto& l : F.L) l.i = 0; V3 sun = norm({.42f, .8f, .46f}); M4 S = ortho(97, 1, 260) * lookAt(sun * 130, {0, 0, 0}, {0, 1, 0}); bool rf = reflect; reflect = false; float a0 = r0, a1 = r1; r0 = 0; r1 = 1e9f;
    glEnable(GL_DEPTH_TEST); glDepthFunc(GL_LEQUAL); glDisable(GL_CULL_FACE); glDisable(GL_BLEND); glBindFramebuffer(GL_FRAMEBUFFER, shFbo); glViewport(0, 0, SH, SH); glClear(GL_DEPTH_BUFFER_BIT); use(depth); depth.m("uVP", S); depth.f("uOut", 0); depth.f("uAsm", 99); depth.f("uT", 0); depth.f("uCheer", 0); pass = 3; cull = false; glEnable(GL_POLYGON_OFFSET_FILL); glPolygonOffset(3, 5); scene(3); glDisable(GL_POLYGON_OFFSET_FILL);
    static const V3 Z[6] = {{1, 0, 0}, {-1, 0, 0}, {0, 1, 0}, {0, -1, 0}, {0, 0, 1}, {0, 0, -1}}, Y[6] = {{0, -1, 0}, {0, -1, 0}, {0, 0, 1}, {0, 0, -1}, {0, -1, 0}, {0, -1, 0}};
    glBindFramebuffer(GL_FRAMEBUFFER, envF); glFramebufferRenderbuffer(GL_FRAMEBUFFER, GL_DEPTH_ATTACHMENT, GL_RENDERBUFFER, envZ); M4 P = perspective(90 * D2R, 1, .1f, 320);
    for (int k = 0; k < 6; k++) { glFramebufferTexture2D(GL_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, GL_TEXTURE_CUBE_MAP_POSITIVE_X + k, envS, 0); if (!k && glCheckFramebufferStatus(GL_FRAMEBUFFER) != GL_FRAMEBUFFER_COMPLETE) { hdr = false; envKey = -1; reflect = rf; r0 = a0; r1 = a1; return; } glViewport(0, 0, EN, EN); glClear(GL_DEPTH_BUFFER_BIT); M4 vp = P * lookAt(F.cap, F.cap + Z[k], Y[k]); glEnable(GL_DEPTH_TEST); bind(F, vp, S, sun, 3); seen = vp; cull = true; scene(3); cull = false; skyAt(F, cross(Z[k], Y[k]), Y[k], Z[k], 1); flush(vp, true); }
    glDisable(GL_DEPTH_TEST); glDisable(GL_CULL_FACE); glFramebufferRenderbuffer(GL_FRAMEBUFFER, GL_DEPTH_ATTACHMENT, GL_RENDERBUFFER, 0); glActiveTexture(GL_TEXTURE6); glBindTexture(GL_TEXTURE_CUBE_MAP, envS); glGenerateMipmap(GL_TEXTURE_CUBE_MAP); use(envP); envP.i("uE", 6);
    for (int l = 0; l < 6; l++) for (int k = 0; k < 6; k++) { glFramebufferTexture2D(GL_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, GL_TEXTURE_CUBE_MAP_POSITIVE_X + k, envD, l); glViewport(0, 0, EN >> l, EN >> l); envP.v3("uZ", Z[k]); envP.v3("uX", cross(Z[k], Y[k])); envP.v3("uY", Y[k]); envP.f("uR", l / 5.f); full(); }
    glActiveTexture(GL_TEXTURE0); envKey = key; reflect = rf; r0 = a0; r1 = a1;
  }
  // scene(pass): 0 = shadow casters, 1 = reflection, 2 = main, 3 = ink outline
  void render(const Frame& F, const std::function<void(int)>& scene) {
    fxT = fmodf(F.t, 600); V3 sun = norm({.42f, .8f, .46f});
    M4 P = perspective(F.fov * D2R, W / (float)H, .08f, 320), V = lookAt(F.eye, F.at, {sinf(F.roll), cosf(F.roll), 0}); VP = P * V;
    V3 fc = F.focus; fc.x = roundf(fc.x * 4) / 4; fc.z = roundf(fc.z * 4) / 4; fc.y = roundf(fc.y * 2) / 2;
    M4 S = ortho(19, 1, 120) * lookAt(fc + sun * 65, fc, {0, 1, 0});
    farShadows(F, scene); capture(F, scene);
    glEnable(GL_DEPTH_TEST); glDepthFunc(GL_LEQUAL); glEnable(GL_CULL_FACE); glDisable(GL_BLEND);
    glBindFramebuffer(GL_FRAMEBUFFER, shFbo); glViewport(0, 0, SH, SH); glClear(GL_DEPTH_BUFFER_BIT); use(depth); depth.m("uVP", S); depth.f("uOut", 0); depth.f("uAsm", F.asmT); depth.f("uT", F.t); depth.f("uCheer", F.cheer); glCullFace(GL_BACK); pass = 0; cull = F.asmT > 5; seen = S; drawn = 0; glEnable(GL_POLYGON_OFFSET_FILL); glPolygonOffset(2, 3); scene(0); glDisable(GL_POLYGON_OFFSET_FILL);
    auto setup = [&](const M4& vp, int ps) { bind(F, vp, S, sun, ps); };
    if (reflect) {
      M4 mir; mir.m[5] = -1; M4 rvp = VP * mir;
      glBindFramebuffer(GL_FRAMEBUFFER, rfF); glViewport(0, 0, W / 2, H / 2); glClear(GL_DEPTH_BUFFER_BIT); drawSky(F, -1); setup(rvp, 1); glCullFace(GL_FRONT); pass = 1; seen = rvp; scene(1); glCullFace(GL_BACK); flush(rvp, false);
    }
    glBindFramebuffer(GL_FRAMEBUFFER, msFbo); glViewport(0, 0, W, H); glClear(GL_DEPTH_BUFFER_BIT); setup(VP, 2); pass = 2; seen = VP; eye_ = F.eye; scene(2); cull = false;
    drawSky(F, 1); flush(VP, true); if (extra) { extra(P, V); glBindFramebuffer(GL_FRAMEBUFFER, msFbo); glActiveTexture(GL_TEXTURE0); glDepthMask(1); glEnable(GL_DEPTH_TEST); glDepthFunc(GL_LEQUAL); }
    glBindFramebuffer(GL_READ_FRAMEBUFFER, msFbo); glBindFramebuffer(GL_DRAW_FRAMEBUFFER, hdrF); glBlitFramebuffer(0, 0, W, H, 0, 0, W, H, GL_COLOR_BUFFER_BIT, GL_NEAREST); bool deep = lite ? scale >= .70f : scale >= .75f; if (deep) glBlitFramebuffer(0, 0, W, H, 0, 0, W, H, GL_DEPTH_BUFFER_BIT, GL_NEAREST);
    glDisable(GL_DEPTH_TEST); glDisable(GL_CULL_FACE);
    if (deep) { V3 z = norm(F.at - F.eye), up{sinf(F.roll), cosf(F.roll), 0}, x = norm(cross(z, up)), y = cross(x, z); float t = tanf(F.fov * D2R / 2); glViewport(0, 0, W / 2, H / 2); glActiveTexture(GL_TEXTURE1); glBindSampler(1, 0); glBindTexture(GL_TEXTURE_2D, shTex); glActiveTexture(GL_TEXTURE0); glBindSampler(0, 0); glBindTexture(GL_TEXTURE_2D, dpT);
      glBindFramebuffer(GL_FRAMEBUFFER, aoF[0]); use(ao); ao.i("uD", 0); ao.i("uNA", lite ? 7 : 14); ao.i("uNS", lite ? 8 : 18); ao.i("uShadow", 1); ao.v2("uPx", 1.f / W, 1.f / H); ao.v2("uTn", t * W / H, t); ao.v3("uEye", F.eye); ao.v3("uX", x); ao.v3("uY", y); ao.v3("uZ", z); ao.v3("uSun", sun); ao.m("uSVP", S); full();
      glBindFramebuffer(GL_FRAMEBUFFER, aoF[1]); use(aob); aob.i("uA", 1); aob.i("uD", 0); aob.v2("uPx", 2.f / W, 2.f / H); glActiveTexture(GL_TEXTURE1); glBindTexture(GL_TEXTURE_2D, aoT[0]); glActiveTexture(GL_TEXTURE0); full(); }
    use(down); down.i("uA", 0); GLuint src = hdrT; int sw = W, sh = H;
    for (int k = 0; k < 6; k++) { glBindFramebuffer(GL_FRAMEBUFFER, blF[k]); glViewport(0, 0, blW[k], blH[k]); glBindTexture(GL_TEXTURE_2D, src); down.v2("uPx", 1.f / sw, 1.f / sh); down.f("uFirst", k == 0); full(); src = blT[k]; sw = blW[k]; sh = blH[k]; }
    use(up); up.i("uA", 0); glEnable(GL_BLEND); glBlendFunc(GL_ONE, GL_ONE);
    for (int k = 5; k > 0; k--) { glBindFramebuffer(GL_FRAMEBUFFER, blF[k - 1]); glViewport(0, 0, blW[k - 1], blH[k - 1]); glBindTexture(GL_TEXTURE_2D, blT[k]); up.v2("uPx", 1.f / blW[k], 1.f / blH[k]); full(); }
    glDisable(GL_BLEND); glBindFramebuffer(GL_FRAMEBUFFER, 0); glViewport(0, 0, cw, ch); use(post); post.i("uA", 0); post.f("uExp", lite ? 1.52f : 1.26f); post.v2("uSp", 1.f / W, 1.f / H); post.f("uSharp", clampf((1.02f - (float)W / std::max(cw, 1)) * 1.6f, 0, .75f) + (lite ? .22f : 0)); post.i("uBl", 1); post.i("uAO", 2); post.f("uAOn", deep); post.v3("uShaft", F.fog * 1.2f + F.key * .085f); post.v3("uGA", F.gA); post.v3("uGB", F.gB); glActiveTexture(GL_TEXTURE2); glBindTexture(GL_TEXTURE_2D, aoT[1]); glActiveTexture(GL_TEXTURE1); glBindTexture(GL_TEXTURE_2D, blT[0]); glActiveTexture(GL_TEXTURE0); glBindTexture(GL_TEXTURE_2D, hdrT);
    post.f("uT", F.t); post.f("uHurt", F.hurt); post.f("uSlow", F.slow); post.f("uPunch", F.punch); post.f("uFade", F.fade); full(); fxq.v.clear();
  }
  void flush(const M4& vp, bool up) {
    if (fxq.v.empty()) return; use(fx); fx.m("uVP", vp); fx.f("uT", fxT); glBindVertexArray(fxVao); glBindBuffer(GL_ARRAY_BUFFER, fxVbo); static bool fresh = false;
    if (!up || !reflect || !fresh) glBufferData(GL_ARRAY_BUFFER, fxq.v.size() * sizeof(FxV), fxq.v.data(), GL_DYNAMIC_DRAW); fresh = !up;
    glEnable(GL_BLEND); glBlendFunc(GL_ONE, GL_ONE_MINUS_SRC_ALPHA); glDisable(GL_CULL_FACE); glDepthMask(0); glDrawArrays(GL_TRIANGLES, 0, (int)fxq.v.size()); glDepthMask(1); glEnable(GL_CULL_FACE); glDisable(GL_BLEND);
  }
};
