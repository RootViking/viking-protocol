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
  void quad(V3 a, V3 b, V3 c, V3 d, Col k, float add, float cover, float type) { // a,b,c,d map to uv corners
    FxV q[4] = {{a, -1, -1, type}, {b, 1, -1, type}, {c, 1, 1, type}, {d, -1, 1, type}};
    for (auto& w : q) { w.c[0] = k.r * add; w.c[1] = k.g * add; w.c[2] = k.b * add; w.c[3] = cover; }
    for (int j : {0, 1, 2, 0, 2, 3}) v.push_back(q[j]);
  }
};
struct Light { V3 p; Col c; float i, decay; };
struct Frame { // everything the game tells the renderer each frame
  V3 eye, at; float fov = 60, roll = 0, t = 0, asmT = 0, hurt = 0, slow = 0, punch = 0, fade = 1; V3 focus, fog, amb, auA, auB; float wave[4] = {}; Light L[4];
};
inline void upload(Mesh& m, bool dyn = false) {
  if (!m.vao) { glGenVertexArrays(1, &m.vao); glGenBuffers(1, &m.vbo); glGenBuffers(1, &m.ibo); }
  glBindVertexArray(m.vao); glBindBuffer(GL_ARRAY_BUFFER, m.vbo); glBufferData(GL_ARRAY_BUFFER, m.v.size() * sizeof(Vtx), m.v.data(), dyn ? GL_DYNAMIC_DRAW : GL_STATIC_DRAW);
  glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, m.ibo); glBufferData(GL_ELEMENT_ARRAY_BUFFER, m.i.size() * 4, m.i.data(), dyn ? GL_DYNAMIC_DRAW : GL_STATIC_DRAW);
  m.count = (int)m.i.size();
  for (int k = 0; k < 4; k++) glEnableVertexAttribArray(k);
  glVertexAttribPointer(0, 3, GL_FLOAT, 0, 32, 0); glVertexAttribPointer(1, 3, GL_FLOAT, 0, 32, (void*)12);
  glVertexAttribPointer(2, 4, GL_UNSIGNED_BYTE, 1, 32, (void*)24); glVertexAttribPointer(3, 4, GL_UNSIGNED_BYTE, 0, 32, (void*)28);
}
struct Renderer {
  Prog mesh, ink, depth, sky, fx, down, up, post; GLuint shTex = 0, shFbo = 0, msFbo = 0, msC = 0, msD = 0, hdrT = 0, hdrF = 0, rfT = 0, rfF = 0, rfD = 0, fxVao, fxVbo, nullVao; GLuint blT[6] = {}, blF[6] = {}; int blW[6], blH[6];
  int W = 0, H = 0, cw = 0, ch = 0; float scale = 1; bool reflect = true, hdr = false; Fx fxq; M4 VP; Prog* cur = nullptr; int pass = 0; static const int SH = 2048;
  GLuint tex(int w, int h, GLenum in, GLenum f, GLenum t, bool lin = true) { GLuint x; glGenTextures(1, &x); glBindTexture(GL_TEXTURE_2D, x); glTexImage2D(GL_TEXTURE_2D, 0, in, w, h, 0, f, t, 0); GLint q = lin ? GL_LINEAR : GL_NEAREST; glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, q); glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, q); glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE); glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE); return x; }
  GLuint colorTex(int w, int h) { return hdr ? tex(w, h, GL_RGBA16F, GL_RGBA, GL_HALF_FLOAT) : tex(w, h, GL_RGBA8, GL_RGBA, GL_UNSIGNED_BYTE); }
  GLuint fbo(GLuint t) { GLuint f; glGenFramebuffers(1, &f); glBindFramebuffer(GL_FRAMEBUFFER, f); glFramebufferTexture2D(GL_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, GL_TEXTURE_2D, t, 0); return f; }
  bool init() {
    EmscriptenWebGLContextAttributes a; emscripten_webgl_init_context_attributes(&a); a.majorVersion = 2; a.antialias = 0; a.alpha = 0; a.depth = 0; a.powerPreference = EM_WEBGL_POWER_PREFERENCE_HIGH_PERFORMANCE;
    auto c = emscripten_webgl_create_context("#c", &a); if (c <= 0) return false; emscripten_webgl_make_context_current(c);
    hdr = emscripten_webgl_enable_extension(c, "EXT_color_buffer_float") || emscripten_webgl_enable_extension(c, "EXT_color_buffer_half_float");
    mesh.make(VS_MESH, FS_MESH); ink.make(VS_MESH, FS_INK); depth.make(VS_MESH, FS_DEPTH); sky.make(VS_FULL, FS_SKY); fx.make(VS_FX, FS_FX); down.make(VS_FULL, FS_DOWN); up.make(VS_FULL, FS_UP); post.make(VS_FULL, FS_POST);
    shTex = tex(SH, SH, GL_DEPTH_COMPONENT24, GL_DEPTH_COMPONENT, GL_UNSIGNED_INT); glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_COMPARE_MODE, GL_COMPARE_REF_TO_TEXTURE); glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_COMPARE_FUNC, GL_LEQUAL);
    glGenFramebuffers(1, &shFbo); glBindFramebuffer(GL_FRAMEBUFFER, shFbo); glFramebufferTexture2D(GL_FRAMEBUFFER, GL_DEPTH_ATTACHMENT, GL_TEXTURE_2D, shTex, 0);
    glGenVertexArrays(1, &nullVao); glGenVertexArrays(1, &fxVao); glGenBuffers(1, &fxVbo); glBindVertexArray(fxVao); glBindBuffer(GL_ARRAY_BUFFER, fxVbo);
    for (int k = 0; k < 3; k++) glEnableVertexAttribArray(k);
    glVertexAttribPointer(0, 3, GL_FLOAT, 0, 40, 0); glVertexAttribPointer(1, 3, GL_FLOAT, 0, 40, (void*)12); glVertexAttribPointer(2, 4, GL_FLOAT, 0, 40, (void*)24);
    return true;
  }
  void resize(int w, int h) {
    if (w == W && h == H) return;
    if (W) { GLuint t[] = {hdrT, rfT}; glDeleteTextures(2, t); glDeleteTextures(6, blT); GLuint f[] = {msFbo, hdrF, rfF}; glDeleteFramebuffers(3, f); glDeleteFramebuffers(6, blF); GLuint r[] = {msC, msD, rfD}; glDeleteRenderbuffers(3, r); }
    W = w; H = h; GLenum in = hdr ? GL_RGBA16F : GL_RGBA8;
    hdrT = colorTex(W, H); hdrF = fbo(hdrT);
    GLint ms = 0; glGetInternalformativ(GL_RENDERBUFFER, in, GL_SAMPLES, 1, &ms); ms = std::min(ms, 4);
    glGenFramebuffers(1, &msFbo); glBindFramebuffer(GL_FRAMEBUFFER, msFbo); glGenRenderbuffers(1, &msC); glGenRenderbuffers(1, &msD);
    glBindRenderbuffer(GL_RENDERBUFFER, msC); glRenderbufferStorageMultisample(GL_RENDERBUFFER, ms, in, W, H); glFramebufferRenderbuffer(GL_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, GL_RENDERBUFFER, msC);
    glBindRenderbuffer(GL_RENDERBUFFER, msD); glRenderbufferStorageMultisample(GL_RENDERBUFFER, ms, GL_DEPTH_COMPONENT24, W, H); glFramebufferRenderbuffer(GL_FRAMEBUFFER, GL_DEPTH_ATTACHMENT, GL_RENDERBUFFER, msD);
    rfT = colorTex(W / 2, H / 2); rfF = fbo(rfT); glGenRenderbuffers(1, &rfD); glBindRenderbuffer(GL_RENDERBUFFER, rfD); glRenderbufferStorage(GL_RENDERBUFFER, GL_DEPTH_COMPONENT24, W / 2, H / 2); glFramebufferRenderbuffer(GL_FRAMEBUFFER, GL_DEPTH_ATTACHMENT, GL_RENDERBUFFER, rfD);
    for (int k = 0; k < 6; k++) { blW[k] = std::max(2, W >> (k + 1)); blH[k] = std::max(2, H >> (k + 1)); blT[k] = colorTex(blW[k], blH[k]); blF[k] = fbo(blT[k]); }
  }
  void bones(const float* b) { glUniform4fv(cur->u("uB"), 51, b); }
  void draw(Mesh& m, int mode) { if (!m.count) return; cur->i("uMode", mode); glBindVertexArray(m.vao); glDrawElements(GL_TRIANGLES, m.count, GL_UNSIGNED_INT, 0); }
  void use(Prog& p) { cur = &p; glUseProgram(p.id); }
  void full() { glBindVertexArray(nullVao); glDrawArrays(GL_TRIANGLES, 0, 3); }
  void drawSky(const Frame& F, float mir) { V3 z = norm(F.at - F.eye), x = norm(cross(z, {0, 1, 0})), y = cross(x, z); float t = tanf(F.fov * D2R / 2); use(sky); sky.v3("uZ", z); sky.v3("uX", x * (t * W / H)); sky.v3("uY", y * t); sky.f("uT", F.t); sky.v3("uFog", F.fog); sky.v3("uAu", F.auA); sky.v3("uAv", F.auB); sky.f("uMir", mir); glDepthMask(0); full(); glDepthMask(1); }
  // scene(pass): 0 = shadow casters, 1 = reflection, 2 = main, 3 = ink outline
  void render(const Frame& F, const std::function<void(int)>& scene) {
    V3 sun = norm({.42f, .8f, .46f});
    M4 P = perspective(F.fov * D2R, W / (float)H, .08f, 220), V = lookAt(F.eye, F.at, {sinf(F.roll), cosf(F.roll), 0}); VP = P * V;
    V3 fc = F.focus; fc.x = roundf(fc.x * 4) / 4; fc.z = roundf(fc.z * 4) / 4; fc.y = 0;
    M4 S = ortho(15, 1, 80) * lookAt(fc + sun * 45, fc, {0, 1, 0});
    glEnable(GL_DEPTH_TEST); glDepthFunc(GL_LEQUAL); glEnable(GL_CULL_FACE); glDisable(GL_BLEND);
    glBindFramebuffer(GL_FRAMEBUFFER, shFbo); glViewport(0, 0, SH, SH); glClear(GL_DEPTH_BUFFER_BIT); use(depth); depth.m("uVP", S); depth.f("uOut", 0); depth.f("uAsm", F.asmT); glCullFace(GL_BACK); pass = 0; glEnable(GL_POLYGON_OFFSET_FILL); glPolygonOffset(2, 3); scene(0); glDisable(GL_POLYGON_OFFSET_FILL);
    auto setup = [&](const M4& vp, int ps) {
      use(mesh); mesh.m("uVP", vp); mesh.m("uSVP", S); mesh.f("uOut", 0); mesh.f("uAsm", F.asmT); mesh.v3("uCam", ps == 1 ? V3{F.eye.x, F.eye.y, F.eye.z} : F.eye); mesh.v3("uSun", sun); mesh.v3("uFog", F.fog); mesh.v3("uAmb", F.amb); mesh.v2("uRes", W, H); mesh.f("uT", F.t); mesh.f("uFlash", 0); mesh.f("uSlow", F.slow); mesh.f("uReflOn", reflect); mesh.i("uPass", ps); mesh.v3("uRim", {.1f, .9f, .6f}); mesh.v3("uGlow", {1, 1, 1});
      float a[16], c[12]; for (int k = 0; k < 4; k++) { auto& l = F.L[k]; a[k * 4] = l.p.x; a[k * 4 + 1] = l.p.y; a[k * 4 + 2] = l.p.z; a[k * 4 + 3] = l.i; c[k * 3] = l.c.r; c[k * 3 + 1] = l.c.g; c[k * 3 + 2] = l.c.b; }
      glUniform4fv(mesh.u("uL"), 4, a); glUniform3fv(mesh.u("uLC"), 4, c); glUniform4fv(mesh.u("uWave"), 1, F.wave);
      mesh.i("uShadow", 0); mesh.i("uRefl", 1); glActiveTexture(GL_TEXTURE0); glBindTexture(GL_TEXTURE_2D, shTex); glActiveTexture(GL_TEXTURE1); glBindTexture(GL_TEXTURE_2D, ps == 1 ? 0 : rfT); glActiveTexture(GL_TEXTURE0);
    };
    if (reflect) {
      M4 mir; mir.m[5] = -1; M4 rvp = VP * mir;
      glBindFramebuffer(GL_FRAMEBUFFER, rfF); glViewport(0, 0, W / 2, H / 2); glClear(GL_DEPTH_BUFFER_BIT); drawSky(F, -1); setup(rvp, 1); glCullFace(GL_FRONT); pass = 1; scene(1); glCullFace(GL_BACK); flush(rvp, false);
    }
    glBindFramebuffer(GL_FRAMEBUFFER, msFbo); glViewport(0, 0, W, H); glClear(GL_DEPTH_BUFFER_BIT); setup(VP, 2); pass = 2; scene(2);
    use(ink); ink.m("uVP", VP); ink.f("uOut", .0075f); ink.v3("uCam", F.eye); ink.f("uAsm", F.asmT); glCullFace(GL_FRONT); pass = 3; scene(3); glCullFace(GL_BACK);
    drawSky(F, 1); flush(VP, true);
    glBindFramebuffer(GL_READ_FRAMEBUFFER, msFbo); glBindFramebuffer(GL_DRAW_FRAMEBUFFER, hdrF); glBlitFramebuffer(0, 0, W, H, 0, 0, W, H, GL_COLOR_BUFFER_BIT, GL_NEAREST);
    glDisable(GL_DEPTH_TEST); glDisable(GL_CULL_FACE);
    use(down); down.i("uA", 0); GLuint src = hdrT; int sw = W, sh = H;
    for (int k = 0; k < 6; k++) { glBindFramebuffer(GL_FRAMEBUFFER, blF[k]); glViewport(0, 0, blW[k], blH[k]); glBindTexture(GL_TEXTURE_2D, src); down.v2("uPx", 1.f / sw, 1.f / sh); down.f("uFirst", k == 0); full(); src = blT[k]; sw = blW[k]; sh = blH[k]; }
    use(up); up.i("uA", 0); glEnable(GL_BLEND); glBlendFunc(GL_ONE, GL_ONE);
    for (int k = 5; k > 0; k--) { glBindFramebuffer(GL_FRAMEBUFFER, blF[k - 1]); glViewport(0, 0, blW[k - 1], blH[k - 1]); glBindTexture(GL_TEXTURE_2D, blT[k]); up.v2("uPx", 1.f / blW[k], 1.f / blH[k]); full(); }
    glDisable(GL_BLEND); glBindFramebuffer(GL_FRAMEBUFFER, 0); glViewport(0, 0, cw, ch); use(post); post.i("uA", 0); post.i("uBl", 1); glActiveTexture(GL_TEXTURE1); glBindTexture(GL_TEXTURE_2D, blT[0]); glActiveTexture(GL_TEXTURE0); glBindTexture(GL_TEXTURE_2D, hdrT);
    post.f("uT", F.t); post.f("uHurt", F.hurt); post.f("uSlow", F.slow); post.f("uPunch", F.punch); post.f("uFade", F.fade); full(); fxq.v.clear();
  }
  void flush(const M4& vp, bool up) {
    if (fxq.v.empty()) return; use(fx); fx.m("uVP", vp); glBindVertexArray(fxVao); glBindBuffer(GL_ARRAY_BUFFER, fxVbo); static bool fresh = false;
    if (!up || !reflect || !fresh) glBufferData(GL_ARRAY_BUFFER, fxq.v.size() * sizeof(FxV), fxq.v.data(), GL_DYNAMIC_DRAW); fresh = !up;
    glEnable(GL_BLEND); glBlendFunc(GL_ONE, GL_ONE_MINUS_SRC_ALPHA); glDisable(GL_CULL_FACE); glDepthMask(0); glDrawArrays(GL_TRIANGLES, 0, (int)fxq.v.size()); glDepthMask(1); glEnable(GL_CULL_FACE); glDisable(GL_BLEND);
  }
};
