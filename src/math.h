// Small vector/matrix library used by the whole game.
#pragma once
#include <cmath>
#include <cstdlib>
#include <algorithm>
constexpr float PI = 3.14159265f, D2R = PI / 180.f;
struct V3 { float x = 0, y = 0, z = 0; };
inline V3 operator+(V3 a, V3 b) { return {a.x + b.x, a.y + b.y, a.z + b.z}; }
inline V3 operator-(V3 a, V3 b) { return {a.x - b.x, a.y - b.y, a.z - b.z}; }
inline V3 operator*(V3 a, float s) { return {a.x * s, a.y * s, a.z * s}; }
inline V3& operator+=(V3& a, V3 b) { a = a + b; return a; }
inline float dot(V3 a, V3 b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
inline V3 cross(V3 a, V3 b) { return {a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x}; }
inline float len(V3 a) { return sqrtf(dot(a, a)); }
inline V3 norm(V3 a) { float l = len(a); return l > 1e-6f ? a * (1 / l) : V3{0, 1, 0}; }
inline float lenXZ(V3 a) { return sqrtf(a.x * a.x + a.z * a.z); }
template <class T> inline T mix(T a, T b, float t) { return a + (b - a) * t; }
inline float clampf(float v, float a, float b) { return v < a ? a : v > b ? b : v; }
inline float smooth(float t) { t = clampf(t, 0, 1); return t * t * (3 - 2 * t); }
inline float damp(float a, float b, float k, float dt) { return a + (b - a) * (1 - expf(-k * dt)); }
inline V3 damp(V3 a, V3 b, float k, float dt) { return a + (b - a) * (1 - expf(-k * dt)); }
inline float wrapA(float a) { return remainderf(a, 2 * PI); }
inline float rnd() { return rand() / (float)RAND_MAX; }
inline float rnd(float a, float b) { return a + (b - a) * rnd(); }
inline V3 rndDir() { return norm({rnd(-1, 1), rnd(-1, 1), rnd(-1, 1)}); }
inline V3 fwd(float yaw) { return {sinf(yaw), 0, cosf(yaw)}; }

struct M4 { float m[16] = {1,0,0,0, 0,1,0,0, 0,0,1,0, 0,0,0,1}; };
inline M4 operator*(const M4& a, const M4& b) {
  M4 r;
  for (int c = 0; c < 4; c++) for (int i = 0; i < 4; i++) {
    float s = 0; for (int k = 0; k < 4; k++) s += a.m[k * 4 + i] * b.m[c * 4 + k];
    r.m[c * 4 + i] = s;
  }
  return r;
}
inline M4 perspective(float fov, float asp, float n, float f) {
  M4 r; float t = 1 / tanf(fov / 2);
  r.m[0] = t / asp; r.m[5] = t; r.m[10] = (f + n) / (n - f); r.m[11] = -1; r.m[14] = 2 * f * n / (n - f); r.m[15] = 0; return r;
}
inline M4 ortho(float s, float n, float f) { M4 r; r.m[0] = r.m[5] = 1 / s; r.m[10] = -2 / (f - n); r.m[14] = -(f + n) / (f - n); return r; }
inline M4 lookAt(V3 e, V3 c, V3 up) {
  V3 f = norm(c - e), s = norm(cross(f, up)), u = cross(s, f); M4 r;
  r.m[0] = s.x; r.m[4] = s.y; r.m[8] = s.z; r.m[1] = u.x; r.m[5] = u.y; r.m[9] = u.z;
  r.m[2] = -f.x; r.m[6] = -f.y; r.m[10] = -f.z; r.m[12] = -dot(s, e); r.m[13] = -dot(u, e); r.m[14] = dot(f, e); return r;
}
// Rigid/affine transform as three basis columns plus translation.
struct Xf { V3 x{1,0,0}, y{0,1,0}, z{0,0,1}, t{}; };
inline V3 rotv(const Xf& a, V3 v) { return a.x * v.x + a.y * v.y + a.z * v.z; }
inline V3 apply(const Xf& a, V3 v) { return rotv(a, v) + a.t; }
inline Xf operator*(const Xf& a, const Xf& b) { return {rotv(a, b.x), rotv(a, b.y), rotv(a, b.z), apply(a, b.t)}; }
inline Xf trans(V3 t) { Xf r; r.t = t; return r; }
inline Xf scaleX(float s) { Xf r; r.x.x = r.y.y = r.z.z = s; return r; }
// Rotation Ry * Rx * Rz, angles in degrees.
inline Xf euler(float ex, float ey, float ez) {
  float cx = cosf(ex * D2R), sx = sinf(ex * D2R), cy = cosf(ey * D2R), sy = sinf(ey * D2R), cz = cosf(ez * D2R), sz = sinf(ez * D2R);
  Xf X, Y, Z;
  X.y = {0, cx, sx}; X.z = {0, -sx, cx};
  Y.x = {cy, 0, -sy}; Y.z = {sy, 0, cy};
  Z.x = {cz, sz, 0}; Z.y = {-sz, cz, 0};
  return Y * X * Z;
}
