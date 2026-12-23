// Daylight path tracer (ISPC + Embree): photographed sky, photo materials, wet road, rain on paint, continuous motion blur.
#include "embree4/rtcore.isph"
#undef PI
#define PI 3.14159265f
#define MW 40
typedef float<3> vec3;
struct Lamp { float p[3], d[3], c[3], w, r, kind; };                       // kind 0 beam, 1 glowing ball, 2 lens disc
struct Ctx {
  int32 W, H, maxB, nl, spp; uint32 seed; float clampI, pixA; float c0[12], c1[12], tanV, focus, lens, time, suno, lampcap;
  int32 ew, eh, pw, ph, gw, gh; int32 tNoise, tBeads, tRipple, tSide, tTop, tRA, tRB, tAsA, tAsN, pad;
  const int32 * uniform tri; const float * uniform N; const float * uniform UV; const float * uniform R; const int32 * uniform tmat; const int32 * uniform mtri;
  const int32 * uniform inst; const float * uniform xf; const float * uniform mat; const int32 * uniform texH; const uint32 * uniform texD;
  const float * uniform envL; const float * uniform envH; const float * uniform gP; const float * uniform gQ; const int32 * uniform gA; const Lamp * uniform lamps;
};
struct Paths { float * uniform ox, * uniform oy, * uniform oz, * uniform dx, * uniform dy, * uniform dz, * uniform tr, * uniform tg, * uniform tb, * uniform pdf, * uniform lr, * uniform lg, * uniform lb;
  float * uniform ar, * uniform ag, * uniform ab, * uniform nx, * uniform ny, * uniform nz, * uniform dep, * uniform tim, * uniform cw, * uniform ca; int32 * uniform bn; int32 * uniform la, * uniform lb2; uint32 * uniform sd; };
inline float dot(vec3 a, vec3 b) { return a.x*b.x + a.y*b.y + a.z*b.z; }
inline vec3 cross(vec3 a, vec3 b) { vec3 r = {a.y*b.z-a.z*b.y, a.z*b.x-a.x*b.z, a.x*b.y-a.y*b.x}; return r; }
inline vec3 V3(float a, float b, float c) { vec3 r = {a,b,c}; return r; }
inline vec3 norm(vec3 a) { return a*rsqrt(max(dot(a,a), 1e-20f)); }
inline float sat(float x) { return clamp(x, 0.0f, 1.0f); }
inline float lum(vec3 c) { return 0.2126f*c.x + 0.7152f*c.y + 0.0722f*c.z; }
inline float maxc(vec3 c) { return max(c.x, max(c.y, c.z)); }
inline float ss(float a, float b, float x) { x = sat((x-a)/(b-a)); return x*x*(3-2*x); }
inline float mix(float a, float b, float t) { return a + t*(b-a); }
inline vec3 mix3(vec3 a, vec3 b, float t) { return a + (b-a)*t; }
inline uint32 hash(uint32 x) { x ^= x >> 16; x *= 0x7feb352d; x ^= x >> 15; x *= 0x846ca68b; x ^= x >> 16; return x; }
inline float u01(uint32 h) { return (float)((int)(h >> 8))*(1.0f/16777216.0f); }
inline float fr(float x) { return x - floor(x); }
inline uint32 rev(uint32 x) { x = (x << 16) | (x >> 16); x = ((x & 0x00ff00ff) << 8) | ((x & 0xff00ff00) >> 8); x = ((x & 0x0f0f0f0f) << 4) | ((x & 0xf0f0f0f0) >> 4); x = ((x & 0x33333333) << 2) | ((x & 0xcccccccc) >> 2); return ((x & 0x55555555) << 1) | ((x & 0xaaaaaaaa) >> 1); }
inline uint32 lk(uint32 x, uint32 s) { x ^= x*0x3d20adea; x += s; x *= (s >> 16) | 1; x ^= x*0x05526c56; x ^= x*0x53a22864; return x; }
inline uint32 scr(uint32 x, uint32 s) { return rev(lk(rev(x), s)); }
inline uint32 lk2(uint32 x, uint32 s) { return rev(lk(rev(x), s)); }
inline void rnd2(uint32 seed, uint32 j, uint32 d, float &u, float &v) {      // scrambled (0,2) points, one independent set per dimension pair
  uint32 h = hash(seed + d*0x9e3779b9); uint32 i = scr(j, h); uint32 a = rev(i), r = 0, k = 0x80000000; uint32 q = i;
  for (uniform int b = 0; b < 8; b++) { if (q & 1) r ^= k; q >>= 1; k ^= k >> 1; }
  u = u01(lk2(a, hash(h ^ 0xa511e9b3))); v = u01(lk2(r, hash(h ^ 0x63d83595)));
}
// textures: RGBA8 mip chains, sides are powers of two
static noinline vec3 tex(const uniform Ctx * uniform C, int id, float u, float v, float lod, float &al) {
  int k = id*5; int off = C->texH[k], w = C->texH[k+1], h = C->texH[k+2], nl = C->texH[k+3]; bool lin = C->texH[k+4] != 0; int l = clamp((int)(lod + 0.5f), 0, nl-1); 
  int wh = w*h; off += (wh - (wh >> (2*l)))/3*4; int wl = w >> l, hl = h >> l;
  float x = fr(u)*wl - 0.5f, y = fr(v)*hl - 0.5f; float fx = floor(x), fy = floor(y); float s = x-fx, t = y-fy; int x0 = ((int)fx) & (wl-1), y0 = ((int)fy) & (hl-1); int x1 = (x0+1) & (wl-1), y1 = (y0+1) & (hl-1);
  uint32 a = C->texD[off + y0*wl + x0], b = C->texD[off + y0*wl + x1], c = C->texD[off + y1*wl + x0], d = C->texD[off + y1*wl + x1]; float wa = (1-s)*(1-t), wb = s*(1-t), wc = (1-s)*t, wd = s*t; vec3 r;
  r.x = ((int)(a&255))*wa + ((int)(b&255))*wb + ((int)(c&255))*wc + ((int)(d&255))*wd; r.y = ((int)((a>>8)&255))*wa + ((int)((b>>8)&255))*wb + ((int)((c>>8)&255))*wc + ((int)((d>>8)&255))*wd;
  r.z = ((int)((a>>16)&255))*wa + ((int)((b>>16)&255))*wb + ((int)((c>>16)&255))*wc + ((int)((d>>16)&255))*wd; al = (((int)(a>>24))*wa + ((int)(b>>24))*wb + ((int)(c>>24))*wc + ((int)(d>>24))*wd)*(1.0f/255);
  r = r*(1.0f/255); if (!lin) r = r*r*(r*0.3053f + 0.6822f) + r*0.0125f; return r;
}
inline float lodOf(const uniform Ctx * uniform C, int id, float fpUV) { return 1.4426950f*log(max(fpUV*C->texH[id*5+1], 1.0f)); }
inline vec3 envat(const uniform float * uniform E, uniform int w, uniform int h, float u, float v) {
  float x = fr(u)*w - 0.5f, y = clamp(v*h - 0.5f, 0.0f, h - 1.001f); float fx = floor(x), fy = floor(y); float s = x-fx, t = y-fy; int x0 = ((int)fx) & (w-1), y0 = (int)fy; int x1 = (x0+1) & (w-1), y1 = min(y0+1, h-1); int a = (y0*w+x0)*3, b = (y0*w+x1)*3, c = (y1*w+x0)*3, d = (y1*w+x1)*3; float wa = (1-s)*(1-t), wb = s*(1-t), wc = (1-s)*t, wd = s*t;
  vec3 r = { E[a]*wa + E[b]*wb + E[c]*wc + E[d]*wd, E[a+1]*wa + E[b+1]*wb + E[c+1]*wc + E[d+1]*wd, E[a+2]*wa + E[b+2]*wb + E[c+2]*wc + E[d+2]*wd }; return r;
}
inline void envuv(const uniform Ctx * uniform C, vec3 d, float &u, float &v) { u = atan2(d.x, d.y)*(0.5f/PI) + C->suno; v = acos(clamp(d.z, -1.0f, 1.0f))*(1.0f/PI); }
static noinline vec3 sky(const uniform Ctx * uniform C, vec3 d, bool fine) { float u, v; envuv(C, d, u, v); vec3 r; if (fine) r = envat(C->envH, C->pw, C->ph, u, v); else r = envat(C->envL, C->ew, C->eh, u, v); return r; }
inline float skypdf(const uniform Ctx * uniform C, vec3 d) { float u, v; envuv(C, d, u, v); int i = clamp((int)(fr(u)*C->gw), 0, C->gw-1), j = clamp((int)(v*C->gh), 0, C->gh-1); return C->gP[j*C->gw+i]/max(sqrt(max(1-d.z*d.z, 0.0f)), 1e-3f); }
struct Surf { vec3 n, nc, F0, diff, t, b; float a, ca, coat, cf, pc, ps, pd; };
inline vec3 schl(vec3 f0, float c) { float m = sat(1-c); float m2 = m*m; float p = m2*m2*m; return f0 + (V3(1,1,1)-f0)*p; }
inline float schl1(float f0, float c) { float m = sat(1-c); float m2 = m*m; return f0 + (1-f0)*m2*m2*m; }
static noinline vec3 evalB(const Surf &s, vec3 wo, vec3 wi, float &pdf) {
  vec3 f = {0,0,0}; pdf = 0; float oz = dot(wo, s.n), iz = dot(wi, s.n); float kc = 1; vec3 h = norm(wo + wi); float oh = max(dot(wo, h), 1e-4f);
  if (s.coat > 0) {
    float cz = max(dot(wo, s.nc), 1e-3f), ciz = dot(wi, s.nc);
    if (ciz > 0) { float hz = max(dot(h, s.nc), 1e-4f); float a2 = s.ca*s.ca; float dd = hz*hz*(a2-1)+1; float D = a2/(PI*dd*dd); float lo = 0.5f*(sqrt(1 + a2*(1-cz*cz)/(cz*cz)) - 1), li = 0.5f*(sqrt(1 + a2*(1-ciz*ciz)/(ciz*ciz)) - 1); float v = s.coat*schl1(s.cf, oh)*D/((1+lo+li)*4*cz); f.x += v; f.y += v; f.z += v; pdf += s.pc*D/((1+lo)*4*cz); }
    kc = 1 - s.coat*schl1(s.cf, cz);
  }
  if (oz > 0 && iz > 0) {
    float hz = max(dot(h, s.n), 1e-4f); float a2 = s.a*s.a; float dd = hz*hz*(a2-1)+1; float D = a2/(PI*dd*dd); float lo = 0.5f*(sqrt(1 + a2*(1-oz*oz)/(oz*oz)) - 1), li = 0.5f*(sqrt(1 + a2*(1-iz*iz)/(iz*iz)) - 1);
    f = f + schl(s.F0, oh)*(D/((1+lo+li)*4*oz)*kc); pdf += s.ps*D/((1+lo)*4*oz); f = f + s.diff*(iz*(1.0f/PI)*kc); pdf += s.pd*iz*(1.0f/PI);
  }
  return f;
}
inline vec3 sampleGGX(vec3 wo, vec3 t, vec3 b, vec3 n, float a, float u, float v) {
  vec3 l = { dot(wo,t)*a, dot(wo,b)*a, max(dot(wo,n), 1e-3f) }; l = norm(l); float phi = 2*PI*u, z = (1-v)*(1+l.z) - l.z; float st = sqrt(sat(1-z*z)); float sp, cp; sincos(phi, &sp, &cp);
  vec3 h = { (st*cp + l.x)*a, (st*sp + l.y)*a, max(z + l.z, 1e-5f) }; h = norm(h); vec3 hw = t*h.x + b*h.y + n*h.z; return norm(hw*(2*dot(wo,hw)) - wo);
}
inline void frame(vec3 n, vec3 &t, vec3 &b) { vec3 e = abs(n.z) > 0.9f ? V3(1,0,0) : V3(0,0,1); t = norm(cross(e, n)); b = cross(n, t); }
inline float nz(const uniform Ctx * uniform C, float x, float y, float f, float fp) { float al; float k = f*(1.0f/16); vec3 c = tex(C, C->tNoise, x*k, y*k, lodOf(C, C->tNoise, fp*k), al); return c.x; }   // about 0..1, f features per metre
inline vec3 hsv(vec3 c, float s, float v) { float l = maxc(c); return mix3(V3(l,l,l), c, s)*v; }
// ------------------------------------------------------------ rain-soaked asphalt
static noinline void asphalt(const uniform Ctx * uniform C, float tu, float tv, vec3 X, vec3 Y, vec3 ng, float fp, float cosv, Surf &s, vec3 &base) {
  float al, al2; float f2 = fp/cosv; float f1 = fp*rsqrt(cosv); const uniform float k1 = 1/2.4f, k2 = 1/3.3f; float cs = 0.4536f, sn = 0.8912f; float ua = tu*k1, va = tv*k1, ub = (tu*cs - tv*sn)*k2 + 0.37f, vb = (tu*sn + tv*cs)*k2 + 0.11f; float bl = ss(0.45f, 0.55f, nz(C, tu, tv, 0.55f, f1));
  float l1 = lodOf(C, C->tAsA, f1*k1), l2 = lodOf(C, C->tAsA, f1*k2); vec3 d1 = tex(C, C->tAsA, ua, va, l1, al), d2 = tex(C, C->tAsA, ub, vb, l2, al2); vec3 dif = mix3(d1, d2, bl); float h = mix(al, al2, bl); vec3 n1 = tex(C, C->tAsN, ua, va, l1, al), n2 = tex(C, C->tAsN, ub, vb, l2, al2); float gx1 = n1.x*2-1, gy1 = n1.y*2-1, gx2 = n2.x*2-1, gy2 = n2.y*2-1; float gx = mix(gx1, gx2*cs + gy2*sn, bl)*1.5f, gy = mix(gy1, -gx2*sn + gy2*cs, bl)*1.5f; float r1 = n1.z;
  float mu = tu*(1/12.0f) + 0.5f, mv = tv*(1/96.0f); vec3 A = tex(C, C->tRA, mu, mv, lodOf(C, C->tRA, f1/12), al), B = tex(C, C->tRB, mu, mv, lodOf(C, C->tRB, f1/12), al); float white = A.x, yel = A.y, tar = A.z, water = B.x, tone = B.y, patch = B.z;
  float grain = ss(0.38f, 0.88f, h); float wet = ss(0.0f, 0.16f, water*1.30f - 0.52f - grain*0.45f); base = hsv(dif, 0.35f, mix(0.42f, 1.0f, tone)*mix(1.0f, 0.62f, patch)); float pg = mix(0.45f, 0.92f, grain); base = mix3(base, V3(0.52f,0.52f,0.49f), white*pg); base = mix3(base, V3(0.60f,0.36f,0.035f), yel*pg); base = mix3(base, V3(0.006f,0.006f,0.0065f), tar*0.93f); base = mix3(base, V3(base.x*0.55f, base.y*0.53f, base.z*0.50f), wet);
  float damp = nz(C, tu + 7, tv, 1.3f, f1); s.a = mix(r1*0.30f + mix(0.10f, 0.26f, damp), 0.17f, max(tar*0.8f, wet)); s.a = max(s.a*s.a*1.0f + 0.012f, 0.02f); float k = (1 - 0.93f*max(wet, tar*0.7f)); vec3 nb = norm(ng - X*(gx*k) - Y*(gy*k)); vec3 rp = tex(C, C->tRipple, tu*0.25f, tv*0.25f, lodOf(C, C->tRipple, f1*0.25f), al); vec3 nw = norm(ng + X*((rp.x*2-1)*0.075f) + Y*((rp.y*2-1)*0.075f));
  s.n = nb; s.nc = norm(mix3(nb, nw, wet)); s.coat = mix(0.45f, 1.0f, wet); float cr = mix(0.17f, 0.045f, wet); s.ca = max(cr*cr + 0.15f*sat(f2*0.02f), 0.0025f); s.cf = 0.020f;
}
static noinline void ground(const uniform Ctx * uniform C, int m, float tu, float tv, vec3 X, vec3 Y, vec3 ns, float fp, float cosv, Surf &s, vec3 &base) {
  const uniform float * uniform M = C->mat; float al; float f1 = fp*rsqrt(cosv); int a1 = (int)M[m+11], b1 = (int)M[m+12], a2 = (int)M[m+27], b2 = (int)M[m+28]; float k1 = M[m+15], k2 = M[m+29]; float cs = 0.8253f, sn = 0.5646f; float ua = tu*k1, va = tv*k1, ub = (tu*cs - tv*sn)*k2 + 0.3f, vb = (tu*sn + tv*cs)*k2 + 0.7f; float f = ss(M[m+30], M[m+31], nz(C, tu, tv, 0.9f, f1)*0.75f + nz(C, tu, tv, 0.13f, f1)*0.25f);
  vec3 c = mix3(tex(C, a1, ua, va, lodOf(C, a1, f1*k1), al), tex(C, a2, ub, vb, lodOf(C, a2, f1*k2), al), f); base = hsv(c, 0.85f, M[m+18]); vec3 n1 = tex(C, b1, ua, va, lodOf(C, b1, f1*k1), al), n2 = tex(C, b2, ub, vb, lodOf(C, b2, f1*k2), al); vec3 n = mix3(n1, V3((n2.x-0.5f)*cs + (n2.y-0.5f)*sn + 0.5f, -(n2.x-0.5f)*sn + (n2.y-0.5f)*cs + 0.5f, n2.z), f);
  s.n = norm(ns*max(n.z*2-1, 0.2f) + X*((n.x*2-1)*1.3f) + Y*((n.y*2-1)*1.3f)); float r = mix(M[m+32], M[m+33], ss(0.35f, 0.65f, nz(C, tu + 3, tv, 0.6f, f1))); s.a = max(r*r, 0.02f); s.coat = 0; s.nc = s.n; s.ca = 0.1f; s.cf = 0.04f;
}
// ------------------------------------------------------------ rain beads, grime and lettering in the car's own coordinates
static noinline vec3 beads(const uniform Ctx * uniform C, vec3 n, vec3 X, vec3 Y, vec3 Z, vec3 p, vec3 no, float fp, float amp, uniform bool glass) {
  float ax = abs(no.x), ay = abs(no.y), az = abs(no.z); float a, b; vec3 ta, tb; if (az > ax && az > ay) { a = p.x; b = p.y; ta = X; tb = Y; } else if (ax > ay) { a = p.y; b = p.z; ta = Y; tb = Z; } else { a = p.x; b = p.z; ta = X; tb = Z; }
  float al; const uniform float k1 = 1/0.22f, k2 = glass ? 1/0.40f : 1/0.47f; vec3 q2 = tex(C, C->tBeads, a*k2 + 0.3f, b*k2 + 0.6f, lodOf(C, C->tBeads, fp*k2), al); float gx = (q2.x*2-1)*1.0f, gy = (q2.y*2-1)*1.0f; if (!glass) { vec3 q1 = tex(C, C->tBeads, a*k1, b*k1, lodOf(C, C->tBeads, fp*k1), al); gx += (q1.x*2-1); gy += (q1.y*2-1); } return norm(n - (ta*gx + tb*gy)*amp);
}
static noinline void carSurf(const uniform Ctx * uniform C, int m, vec3 p, vec3 no, vec3 X, vec3 Y, vec3 Z, vec3 ns, vec3 wo, float fp, Surf &s, vec3 &base, float &metal, float rough) {
  const uniform float * uniform M = C->mat; float al; if (M[m+24] > 0) { float c = max(abs(dot(ns, wo)), 1e-3f); base = base*mix(1.0f, 0.30f, 1 - pow(c, 0.7f)); }
  if (M[m+22] > 0) {
    float f = ss(0.45f, 0.60f, abs(no.x)); float u = p.y*(p.x > 0 ? 1.0f : -1.0f)*(1/5.4f) + 0.5f, v = p.z*(1/1.35f); if (f > 0 && u > 0 && u < 1 && v > 0 && v < 1) { vec3 c = tex(C, C->tSide, u, v, lodOf(C, C->tSide, fp*(1/5.4f)), al); base = mix3(base, c, al*f); metal *= 1 - al*f; }
    f = ss(0.55f, 0.75f, no.z); u = p.x*(1/2.2f) + 0.5f; v = 0.5f - p.y*(1/5.4f); if (f > 0 && u > 0 && u < 1 && v > 0 && v < 1) { vec3 c = tex(C, C->tTop, u, v, lodOf(C, C->tTop, fp*(1/2.2f)), al); base = mix3(base, c, al*f); metal *= 1 - al*f; }
  }
  float a, b; if (abs(no.z) > 0.6f) { a = p.x; b = p.y*0.45f; } else { a = p.y*0.45f; b = p.z*1.2f; if (abs(no.y) > abs(no.x)) a = p.x; } float n1 = nz(C, a, b, 5.5f, fp), n2 = nz(C, a + 3.1f, b, 26.0f, fp); float low = 1 - ss(0.08f, 0.50f, p.z + M[m+36]); float d = ss(0.72f, 1.02f, n1*0.75f + n2*0.30f + low*0.42f)*M[m+20]*0.85f; d = max(d, ss(0.45f, 0.80f, n1)*0.05f*M[m+20]);
  base = mix3(base, V3(0.050f,0.040f,0.031f), d); metal *= 1 - d; rough = mix(rough, 0.62f, d); s.a = max(rough*rough, 0.004f); s.n = ns; s.nc = ns; if (M[m+21] > 0) s.nc = beads(C, ns, X, Y, Z, p, no, fp, M[m+21], false); s.coat = M[m+6]*(1 - 0.75f*d); float cr = mix(0.05f, 0.30f, d); s.ca = max(cr*cr, 0.0025f); s.cf = 0.04f;
}
inline float beam(float c, float w) { return exp(max((c-1)/w, -60.0f)); }

export void render_batch(uniform RTCScene scene, const uniform Ctx * uniform C, uniform int n, const uniform int32 pix[], const uniform int32 smp[], uniform Paths * uniform S, uniform float acc[]) {
  uniform RTCIntersectArguments ia; rtcInitIntersectArguments(&ia); uniform RTCOccludedArguments oa; rtcInitOccludedArguments(&oa); ia.feature_mask = (uniform RTCFeatureFlags)(RTC_FEATURE_FLAG_TRIANGLE | RTC_FEATURE_FLAG_INSTANCE | RTC_FEATURE_FLAG_MOTION_BLUR); oa.feature_mask = ia.feature_mask; ia.flags = RTC_RAY_QUERY_FLAG_INCOHERENT; oa.flags = RTC_RAY_QUERY_FLAG_INCOHERENT;
  uniform float asp = (uniform float)C->W/C->H; const uniform float * uniform M = C->mat; uniform int spp = C->spp;
  foreach (i = 0 ... n) {
    int px = pix[i]; int x = px % C->W, y = px / C->W; uint32 j = smp[i]; uint32 sd = hash((uint32)px*0x9E3779B1 + C->seed*7919); float u1, v1, u2, v2, tt, t2; rnd2(sd, j, 1, u1, v1); rnd2(sd, j, 2, u2, v2); rnd2(sd, j, 3, tt, t2);
    float k = tt; vec3 co = {mix(C->c0[0],C->c1[0],k), mix(C->c0[1],C->c1[1],k), mix(C->c0[2],C->c1[2],k)}, cr = norm(V3(mix(C->c0[3],C->c1[3],k), mix(C->c0[4],C->c1[4],k), mix(C->c0[5],C->c1[5],k))), cu = norm(V3(mix(C->c0[6],C->c1[6],k), mix(C->c0[7],C->c1[7],k), mix(C->c0[8],C->c1[8],k))), cf = norm(V3(mix(C->c0[9],C->c1[9],k), mix(C->c0[10],C->c1[10],k), mix(C->c0[11],C->c1[11],k)));
    float jx = u1 < 0.5f ? sqrt(2*u1)-1 : 1-sqrt(2-2*u1), jy = v1 < 0.5f ? sqrt(2*v1)-1 : 1-sqrt(2-2*v1); float sx = (2*(x + 0.5f + jx*0.75f)/C->W - 1)*asp*C->tanV, sy = (1 - 2*(y + 0.5f + jy*0.75f)/C->H)*C->tanV;
    float r = sqrt(u2)*C->lens, sp, cp; sincos(2*PI*v2, &sp, &cp); float lx = r*cp*0.74f, ly = r*sp; vec3 d = { sx*C->focus - lx, sy*C->focus - ly, C->focus }; vec3 w = norm(cr*d.x + cu*d.y + cf*d.z), o = co + cr*lx + cu*ly;
    S->ox[i] = o.x; S->oy[i] = o.y; S->oz[i] = o.z; S->dx[i] = w.x; S->dy[i] = w.y; S->dz[i] = w.z; S->tr[i] = 1; S->tg[i] = 1; S->tb[i] = 1; S->pdf[i] = -1; S->lr[i] = 0; S->lg[i] = 0; S->lb[i] = 0; S->tim[i] = tt; S->cw[i] = 0; S->ca[i] = C->pixA; S->bn[i] = 0;
    S->ar[i] = 0; S->ag[i] = 0; S->ab[i] = 0; S->nx[i] = 0; S->ny[i] = 0; S->nz[i] = 0; S->dep[i] = 0; S->sd[i] = sd; S->la[i] = i;
  }
  uniform int active = n; int32 * uniform list = S->la, * uniform next = S->lb2;
  for (uniform int it = 0; it < C->maxB + 14 && active > 0; it++) {
    uniform int nn = 0; ia.flags = it == 0 ? RTC_RAY_QUERY_FLAG_COHERENT : RTC_RAY_QUERY_FLAG_INCOHERENT;
    foreach (k = 0 ... active) {
      int i = list[k]; vec3 o = { S->ox[i], S->oy[i], S->oz[i] }, d = { S->dx[i], S->dy[i], S->dz[i] }, T = { S->tr[i], S->tg[i], S->tb[i] }, L = {0,0,0}; int bn = S->bn[i]; float pdfP = S->pdf[i], tim = S->tim[i]; uint32 sd = S->sd[i]; uint32 j = smp[i]; float cw = S->cw[i], ca = S->ca[i];
      RTCRayHit rh; rh.ray.org_x = o.x; rh.ray.org_y = o.y; rh.ray.org_z = o.z; rh.ray.tnear = 0; rh.ray.dir_x = d.x; rh.ray.dir_y = d.y; rh.ray.dir_z = d.z; rh.ray.time = tim; rh.ray.tfar = 1e6f; rh.ray.mask = it == 0 ? 3 : 7; rh.ray.id = 0; rh.ray.flags = 0; rh.hit.geomID = RTC_INVALID_GEOMETRY_ID; rh.hit.instID[0] = RTC_INVALID_GEOMETRY_ID;
      rtcIntersectV(scene, &rh, &ia); bool alive = false;
      if (rh.hit.geomID == RTC_INVALID_GEOMETRY_ID) { vec3 e = sky(C, d, bn == 0); float w = 1; if (pdfP > 0) { float q = skypdf(C, d); w = pdfP*pdfP/(pdfP*pdfP + q*q); } L = V3(e.x*T.x, e.y*T.y, e.z*T.z)*w; if (bn == 0) { float z = min(1.0f, maxc(e)); S->ar[i] = z; S->ag[i] = z; S->ab[i] = z; } }
      else {
        int ii = rh.hit.instID[0]*8; int me = C->inst[ii]; int tr = C->mtri[me] + rh.hit.primID; int i0 = C->tri[3*tr], i1 = C->tri[3*tr+1], i2 = C->tri[3*tr+2]; float bu = rh.hit.u, bv = rh.hit.v; float bw = 1-bu-bv, t = rh.ray.tfar; const uniform float * uniform N = C->N; const uniform float * uniform UV = C->UV; const uniform float * uniform R = C->R;
        vec3 no = { bw*N[3*i0] + bu*N[3*i1] + bv*N[3*i2], bw*N[3*i0+1] + bu*N[3*i1+1] + bv*N[3*i2+1], bw*N[3*i0+2] + bu*N[3*i1+2] + bv*N[3*i2+2] }; no = norm(no); float u0 = UV[2*i0], v0 = UV[2*i0+1], u1 = UV[2*i1], v1 = UV[2*i1+1], u2 = UV[2*i2], v2 = UV[2*i2+1]; float tu = bw*u0 + bu*u1 + bv*u2, tv = bw*v0 + bu*v1 + bv*v2;
        vec3 r0 = { R[3*i0], R[3*i0+1], R[3*i0+2] }, r1 = { R[3*i1], R[3*i1+1], R[3*i1+2] }, r2 = { R[3*i2], R[3*i2+1], R[3*i2+2] }; vec3 po = r0*bw + r1*bu + r2*bv;
        int nt = C->inst[ii+3], x0 = C->inst[ii+2]; float ft = tim*(nt-1); int kt = clamp((int)ft, 0, max(nt-2, 0)); float w1 = nt > 1 ? ft - kt : 0.0f; int xa = x0 + kt*12; int xb = nt > 1 ? xa + 12 : xa; const uniform float * uniform xf = C->xf;
        vec3 X = { mix(xf[xa],xf[xb],w1), mix(xf[xa+1],xf[xb+1],w1), mix(xf[xa+2],xf[xb+2],w1) }, Y = { mix(xf[xa+3],xf[xb+3],w1), mix(xf[xa+4],xf[xb+4],w1), mix(xf[xa+5],xf[xb+5],w1) }, Z = { mix(xf[xa+6],xf[xb+6],w1), mix(xf[xa+7],xf[xb+7],w1), mix(xf[xa+8],xf[xb+8],w1) };
        vec3 P = o + d*t; float sc = sqrt(dot(X, X)); vec3 ng = norm(X*rh.hit.Ng_x + Y*rh.hit.Ng_y + Z*rh.hit.Ng_z), ns = norm(X*no.x + Y*no.y + Z*no.z), wo = d*-1.0f; bool inside = dot(ng, d) > 0; if (inside) ng = ng*-1.0f; if (dot(ns, ng) < 0) ns = ns*-1.0f; if (dot(ns, wo) < 0.02f) ns = norm(ns + ng*(0.05f + max(0.0f, -dot(ns, wo))*1.5f)); vec3 Xn = X*(1/sc), Yn = Y*(1/sc), Zn = Z*(1/sc);
        int m = C->tmat[tr]*MW; int ty = (int)M[m]; float fp = cw + ca*t; float cosv = max(abs(dot(ng, wo)), 0.03f); vec3 base = { M[m+1], M[m+2], M[m+3] }; if (bn == 0 && S->dep[i] == 0) S->dep[i] = 1/t; float al = 1;
        if (ty == 4 && (C->inst[ii+4] & 4)) {
          if (!inside) { float q = sat(dot(ns, wo)); if (pdfP > 0 && pdfP < 60) q = 0; q = q*q*(3-2*q); L = V3(floatbits(C->inst[ii+5])*T.x, floatbits(C->inst[ii+6])*T.y, floatbits(C->inst[ii+7])*T.z)*q; } o = P + d*0.002f; alive = true;
        } else if (ty == 4) {                                                        // glowing things; bounced light from them is sampled at the lamps instead
          vec3 e = { M[m+8], M[m+9], M[m+10] }; if (pdfP > 0 && pdfP < 900 && M[m+35] > 0) e = V3(0,0,0); else if (bn == 0) e = e*min(1.0f, C->lampcap/max(maxc(e), 1e-3f)); L = V3(e.x*T.x, e.y*T.y, e.z*T.z); if (bn == 0) { float z = min(1.0f, maxc(e)); S->ar[i] = z; S->ag[i] = z; S->ab[i] = z; S->nx[i] = ns.x; S->ny[i] = ns.y; S->nz[i] = ns.z; }
        } else if (ty == 3) {                                                 // tinted glass: reflect or look through
          float u, v; rnd2(sd, j, 40+it, u, v); vec3 nn2 = M[m+21] > 0 ? beads(C, ns, Xn, Yn, Zn, po, no, fp, M[m+21], true) : ns; float c = sat(dot(wo, nn2)); float F = schl1(0.043f, c); float pr = inside ? 0.12f : clamp(0.30f + F, 0.0f, 0.85f); if (bn == 0 && S->ar[i] == 0) { S->ar[i] = 0.10f; S->ag[i] = 0.10f; S->ab[i] = 0.10f; S->nx[i] = ns.x; S->ny[i] = ns.y; S->nz[i] = ns.z; }
          if (u < pr) { d = norm(nn2*(2*c) - wo); if (dot(d, ng) < 0.01f) d = norm(d + ng*(0.02f - dot(d, ng))); T = T*(F/pr); o = P + ng*0.002f; bn = max(bn, 1); } else { T = V3(T.x*base.x, T.y*base.y, T.z*base.z)*((1-F)/(1-pr)); o = P - ng*0.002f; } alive = maxc(T) > 0.002f; pdfP = -1; cw = fp;
        } else {
          Surf s; float metal = M[m+5], rough = M[m+4]; vec3 em = { M[m+8], M[m+9], M[m+10] }; s.n = ns; s.nc = ns; s.coat = M[m+6]; s.ca = max(M[m+7]*M[m+7], 0.0025f); s.cf = 0.04f; float f1 = fp*rsqrt(cosv); vec3 TT = {0,0,0}, BB = {0,0,0}; float Lu = 1;
          int tb = (int)M[m+11], tn = (int)M[m+12], tm = (int)M[m+13];
          if (ty <= 1 && (tb >= 0 || tn >= 0 || tm >= 0)) {
            vec3 e1 = r1 - r0, e2 = r2 - r0; float du1 = u1-u0, dv1 = v1-v0, du2 = u2-u0, dv2 = v2-v0; float det = du1*dv2 - du2*dv1; float id = abs(det) < 1e-14f ? 0.0f : 1/det; vec3 a = (e1*dv2 - e2*dv1)*id, b = (e2*du1 - e1*du2)*id; TT = X*a.x + Y*a.y + Z*a.z; BB = X*b.x + Y*b.y + Z*b.z; Lu = max(sqrt(dot(TT,TT)), 1e-5f); float k2 = M[m+15]; float q = f1/Lu*k2; float uu = tu*k2, vv = tv*k2, a2;
            if (tb >= 0) { vec3 c = tex(C, tb, uu, vv, lodOf(C, tb, q), a2); if (M[m+19] > 0) al = a2; c = hsv(c, M[m+17], M[m+18]); base = V3(base.x*c.x, base.y*c.y, base.z*c.z); }
            if (tm >= 0) { vec3 c = tex(C, tm, uu, vv, lodOf(C, tm, q), a2); rough = c.y; if (M[m+14] > 0) metal = c.z; }
            if (tn >= 0) { vec3 c = tex(C, tn, uu, vv, lodOf(C, tn, q), a2); vec3 tt = TT - ns*dot(TT, ns); tt = norm(tt); vec3 bb = BB - ns*dot(BB, ns); bb = norm(bb); s.n = norm(ns*max(c.z*2-1, 0.1f) + (tt*(c.x*2-1) + bb*(c.y*2-1))*M[m+16]); s.nc = s.n; }
            rough *= M[m+23];
          }
          if (al < 0.5f) { o = P + d*0.0008f; alive = true; cw = fp; }       // a gap between leaves: carry on
          else {
            s.a = max(rough*rough, 0.004f);
            if (ty == 1) { carSurf(C, m, po, no, Xn, Yn, Zn, s.n, wo, fp, s, base, metal, rough);
              if (M[m+26] > 0 && tu > 0.01f) { float n1 = nz(C, po.x + po.z*0.7f, po.y, 9.0f, fp), n2 = nz(C, po.x*0.35f + po.z, po.y*2.1f, 34.0f, fp); float g = ss(0.86f, 1.06f, tu*0.75f + n1*0.38f + (n2-0.5f)*0.5f); float g2 = ss(0.55f, 0.95f, tu*0.7f + n2*0.45f); base = mix3(base, V3(0.05f,0.05f,0.052f), g2*0.6f); base = mix3(base, V3(0.42f,0.42f,0.43f), g); metal = mix(metal, 0.9f, g); s.coat *= 1 - max(g, g2*0.75f); float r = mix(mix(rough, 0.55f, g2), 0.34f, g); s.a = max(r*r, 0.004f); } }
            else if (ty == 2) { vec3 fw = norm(V3(-ng.y*0.0f, 0, 0) + Yn - ng*dot(Yn, ng)); float hd = M[m+34]; vec3 e1 = r1 - r0, e2 = r2 - r0; float du1 = u1-u0, dv1 = v1-v0, du2 = u2-u0, dv2 = v2-v0; float det = du1*dv2 - du2*dv1; float id = abs(det) < 1e-12f ? 0.0f : 1/det; vec3 a = norm((e1*dv2 - e2*dv1)*id); asphalt(C, tu, tv, a, cross(ns, a), ns, fp, cosv, s, base); }
            else if (ty == 5) { vec3 e1 = r1 - r0, e2 = r2 - r0; float du1 = u1-u0, dv1 = v1-v0, du2 = u2-u0, dv2 = v2-v0; float det = du1*dv2 - du2*dv1; float id = abs(det) < 1e-12f ? 0.0f : 1/det; vec3 a = norm((e1*dv2 - e2*dv1)*id); a = norm(a - ns*dot(a, ns)); ground(C, m, tu, tv, a, cross(ns, a), ns, fp, cosv, s, base); }
            else if (ty == 6) { float a2; float k = 1.0f/9; vec3 c = tex(C, C->tRipple, P.x*k, P.y*k, lodOf(C, C->tRipple, f1*k), a2), c2 = tex(C, C->tRipple, P.y*k*0.31f + C->time*0.01f, P.x*k*0.31f, lodOf(C, C->tRipple, f1*k*0.31f), a2); s.n = norm(ns + V3((c.x + c2.y - 1)*0.42f, (c.y + c2.x - 1)*0.42f, 0)); if (dot(s.n, wo) < 0.02f) s.n = norm(s.n + wo*0.05f); float foam = ss(0.15f, 0.55f, tu); base = mix3(base, V3(0.55f,0.58f,0.58f), foam); float r = mix(0.06f + 0.16f*sat(f1*0.6f), 0.65f, foam); s.a = max(r*r, 0.004f); s.coat = 0; s.nc = s.n; }
            else if (ty == 7) { float q = fr(po.x*(1.6f/0.75f) + 0.8f + abs(po.z*(1/0.90f))); base = q < 0.5f ? V3(0.55f,0.36f,0.02f) : V3(0.012f,0.012f,0.012f); }
            if (C->inst[ii+4] & 8) { float so = floatbits(C->inst[ii+5]); float n1 = nz(C, po.x + po.z*0.6f, po.y + po.z*0.3f, 3.2f, fp), n2 = nz(C, po.x - po.z*0.5f, po.y, 21.0f, fp); float g = ss(0.30f, 0.62f, so*0.95f - 0.42f + n1*0.55f + (n2-0.5f)*0.35f); vec3 ash = V3(0.020f,0.018f,0.016f) + V3(0.10f,0.095f,0.09f)*ss(0.62f, 0.85f, n2); base = mix3(base, ash, g); metal *= 1-g; s.coat *= 1-g; s.a = mix(s.a, 0.55f, g); em = em*(1-so); }
            if (dot(s.n, wo) < 0.02f) s.n = norm(s.n + wo*(0.03f - dot(s.n, wo))); if (dot(s.nc, wo) < 0.02f) s.nc = norm(s.nc + wo*(0.03f - dot(s.nc, wo))); frame(s.n, s.t, s.b);
            float f0 = ty == 6 ? 0.02f : M[m+25]; s.F0 = mix3(V3(f0,f0,f0), base, metal); s.diff = base*(0.96f*(1 - metal)); L = V3(em.x*T.x, em.y*T.y, em.z*T.z);
            if (bn == 0) { S->ar[i] = min(1.0f, base.x + s.coat*0.04f + em.x); S->ag[i] = min(1.0f, base.y + s.coat*0.04f + em.y); S->ab[i] = min(1.0f, base.z + s.coat*0.04f + em.z); vec3 na = s.coat > 0.5f ? s.nc : s.n; S->nx[i] = na.x; S->ny[i] = na.y; S->nz[i] = na.z; }
            float wc = s.coat*schl1(s.cf, dot(wo, s.nc)); float ws = lum(schl(s.F0, dot(wo, s.n)))*(1-wc), wd = lum(s.diff)*(1-wc); if (bn == 0 && s.coat > 0.2f) wc = max(wc, 0.20f*(ws + wd)); float wt = wc+ws+wd+1e-6f; s.pc = wc/wt; s.ps = ws/wt; s.pd = wd/wt; vec3 po2 = P + ng*(0.0010f + t*2e-6f);
            // the sky, picked by brightness
            { float u, v, u3, v3; rnd2(sd, j, 4+bn*6, u, v); rnd2(sd, j, 5+bn*6, u3, v3); uniform int gn = C->gw*C->gh; float x = u*gn; int q = min((int)x, gn-1); float f = x - q; if (f >= C->gQ[q]) { f = (f - C->gQ[q])/max(1 - C->gQ[q], 1e-6f); q = C->gA[q]; } else f = f/max(C->gQ[q], 1e-6f); int gi = q % C->gw, gj = q / C->gw; float eu = (gi + u3)/C->gw - C->suno, ev = (gj + v3)/C->gh; float sp, cp, st, ct; sincos(eu*2*PI, &sp, &cp); sincos(ev*PI, &st, &ct); vec3 wi = { sp*st, cp*st, ct };
              if (dot(wi, ng) > 0) { float pe = C->gP[q]/max(st, 1e-3f); float pb; vec3 f2 = evalB(s, wo, wi, pb); if (maxc(f2) > 1e-6f && pe > 0) { vec3 e = envat(C->envL, C->ew, C->eh, eu + C->suno, ev); float w = pe/(pe*pe + pb*pb); vec3 q4 = V3(f2.x*e.x*T.x, f2.y*e.y*T.y, f2.z*e.z*T.z)*w; if (maxc(q4) > 1e-4f) { RTCRay sr; sr.org_x = po2.x; sr.org_y = po2.y; sr.org_z = po2.z; sr.tnear = 0; sr.dir_x = wi.x; sr.dir_y = wi.y; sr.dir_z = wi.z; sr.time = tim; sr.tfar = 1e6f; sr.mask = 1; sr.id = 0; sr.flags = 0; rtcOccludedV(scene, &sr, &oa); if (sr.tfar >= 0) L = L + q4; } } } }
            // the lamps: weigh all of them, test one
            if (C->nl > 0 && bn < 2) {
              float ru, rv; rnd2(sd, j, 6+bn*6, ru, rv); uint32 hh = hash(sd ^ (j*0x51633e2d) ^ (bn*0x68bc21eb)); vec3 best = {0,0,0}, bd = {0,0,1}; float wsum = 0, bw2 = 0, bdist = 0;
              for (uniform int l = 0; l < C->nl; l++) { const uniform Lamp * uniform q = &C->lamps[l]; vec3 cc = { q->p[0]-po2.x, q->p[1]-po2.y, q->p[2]-po2.z }; float u = fr(ru + l*0.618034f), v = fr(rv + l*0.381966f), s3, c3; sincos(2*PI*u, &s3, &c3); float rr = sqrt(v)*q->r; vec3 z = q->kind == 2 ? V3(q->d[0], q->d[1], q->d[2]) : norm(cc); vec3 tx, ty2; frame(z, tx, ty2); vec3 dv = cc + tx*(rr*c3) + ty2*(rr*s3); float d2 = max(dot(dv, dv), 1e-4f); float dl = sqrt(d2); vec3 wi = dv*(1/dl); if (dot(wi, ng) <= 0) continue; float cl = -(wi.x*q->d[0] + wi.y*q->d[1] + wi.z*q->d[2]); float g = 0; if (q->kind == 0) g = beam(cl, q->w)/d2; else if (q->kind == 1) g = PI*q->r*q->r/d2; else g = max(cl, 0.0f)*PI*q->r*q->r/d2; if (g < 1e-6f) continue;
                float pb; vec3 f = evalB(s, wo, wi, pb); if (q->kind == 2 && pb >= 900) continue; if (q->kind == 1 && q->w > 0 && pb >= 60) continue; vec3 e = { f.x*q->c[0]*g, f.y*q->c[1]*g, f.z*q->c[2]*g }; float wl = lum(e); wsum += wl; hh = hash(hh + 0x9e3779b9); if (wl > 0 && u01(hh)*wsum <= wl) { best = e; bd = wi; bw2 = wl; bdist = dl; } }
              if (bw2 > 1e-5f) { RTCRay sr; sr.org_x = po2.x; sr.org_y = po2.y; sr.org_z = po2.z; sr.tnear = 0; sr.dir_x = bd.x; sr.dir_y = bd.y; sr.dir_z = bd.z; sr.time = tim; sr.tfar = max(bdist - 0.12f, 0.01f); sr.mask = 1; sr.id = 0; sr.flags = 0; rtcOccludedV(scene, &sr, &oa); if (sr.tfar >= 0) { vec3 q4 = best*(wsum/bw2); L = L + V3(q4.x*T.x, q4.y*T.y, q4.z*T.z); } }
            }
            if (bn < C->maxB) {
              float u, v, u3, v3; rnd2(sd, j, 7+bn*6, u, v); rnd2(sd, j, 8+bn*6, u3, v3); vec3 wi; float ra;
              if (u3 < s.pc) { vec3 t3, b3; frame(s.nc, t3, b3); wi = sampleGGX(wo, t3, b3, s.nc, s.ca, u, v); ra = s.ca; } else if (u3 < s.pc + s.ps) { wi = sampleGGX(wo, s.t, s.b, s.n, s.a, u, v); ra = s.a; } else { float rr = sqrt(u), sp, cp; sincos(2*PI*v, &sp, &cp); wi = s.t*(rr*cp) + s.b*(rr*sp) + s.n*sqrt(1-u); ra = 0.6f; }
              if (dot(wi, ng) > 0) { float pdf; vec3 f = evalB(s, wo, wi, pdf); if (pdf > 1e-7f) { T = V3(T.x*f.x, T.y*f.y, T.z*f.z)*(1/pdf); float mx = maxc(T); float pr = bn < 1 ? min(1.0f, mx*8 + 0.2f) : min(0.95f, mx*1.5f + 0.05f); if (mx > 0.003f && v3 < pr) { T = T*(1/pr); alive = true; d = wi; o = po2; pdfP = pdf; bn++; cw = fp; ca = max(ca, ra*0.35f); } } }
            }
          }
        }
      }
      float lm = maxc(L); float lim = it == 0 ? 600.0f : C->clampI; if (lm > lim) L = L*(lim/lm); if (!(lm >= 0)) { L = V3(0,0,0); alive = false; }
      S->lr[i] += L.x; S->lg[i] += L.y; S->lb[i] += L.z; if (alive) { S->ox[i] = o.x; S->oy[i] = o.y; S->oz[i] = o.z; S->dx[i] = d.x; S->dy[i] = d.y; S->dz[i] = d.z; S->tr[i] = T.x; S->tg[i] = T.y; S->tb[i] = T.z; S->pdf[i] = pdfP; S->bn[i] = bn; S->cw[i] = cw; S->ca[i] = ca; nn += packed_store_active(&next[nn], i); }
    }
    active = nn; int32 * uniform q = list; list = next; next = q;
  }
  for (uniform int i = 0; i < n; i++) { uniform float * uniform a = &acc[pix[i]*12]; uniform float m = max(S->lr[i], max(S->lg[i], S->lb[i])); uniform float k = 1; a[0] += S->lr[i]*k; a[1] += S->lg[i]*k; a[2] += S->lb[i]*k; a[3] += S->ar[i]; a[4] += S->ag[i]; a[5] += S->ab[i]; a[6] += S->nx[i]; a[7] += S->ny[i]; a[8] += S->nz[i]; a[9] += S->dep[i]; a[10] += m; a[11] += m*m; }
}
