// screen-space effects drawn over the traced frames: lit haze, spray, sparks, fire volume. gcc -O3 -fopenmp
#include <math.h>
#include <stdint.h>
#include <string.h>
#include <stdlib.h>
#if defined(__x86_64__)
#include <immintrin.h>
#endif
static inline float cl(float x, float a, float b) { return x < a ? a : x > b ? b : x; }
static inline float ss(float a, float b, float x) { x = cl((x-a)/(b-a), 0, 1); return x*x*(3-2*x); }
#if defined(__aarch64__)
void half2f(const uint16_t* a, float* o, long n) { for (long i = 0; i < n; i++) { __fp16 h; memcpy(&h, a + i, 2); o[i] = h; } }
#else
void half2f(const uint16_t* a, float* o, long n) { long i; for (i = 0; i + 16 <= n; i += 16) _mm512_storeu_ps(o + i, _mm512_cvtph_ps(_mm256_loadu_si256((const __m256i*)(a + i)))); for (; i < n; i++) o[i] = _cvtsh_ss(a[i]); }
#endif
static inline float prof(int k, float p, float c) { if (k == 1) { float g = 1/(c*c + 1e-4f); return (g > 6 ? 6 : g)*ss(.27f, .42f, c); } if (k == 2) return expf(-(1-c)/p) + .012f*ss(.1f, .7f, c); return c > 0 ? c : 0; }
// light scattered by thin haze along each view ray, six equi-angular samples per lamp; lights are 18 floats
void airlight(int w, int h, const float* iz, const float* cam, float tanV, int nl, const float* L, float sig, float g, float* out) {
  float asp = (float)w/h; const float *o = cam, *r = cam+3, *u = cam+6, *f = cam+9;
#pragma omp parallel for schedule(dynamic, 4) num_threads(2)
  for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) {
    float sx = (2*(x+.5f)/w - 1)*asp*tanV, sy = (1 - 2*(y+.5f)/h)*tanV; float d[3]; float l = 0; for (int k = 0; k < 3; k++) { d[k] = r[k]*sx + u[k]*sy + f[k]; l += d[k]*d[k]; } l = 1/sqrtf(l); for (int k = 0; k < 3; k++) d[k] *= l; float zmax = 1/fmaxf(iz[y*w+x], 1/600.f); float acc[3] = {0,0,0}; float jit = fmodf(52.9829189f*fmodf(.06711056f*x + .00583715f*y, 1), 1);
    for (int i = 0; i < nl; i++) { const float* q = L + i*18; float v[3] = {q[0]-o[0], q[1]-o[1], q[2]-o[2]}; float b = v[0]*d[0] + v[1]*d[1] + v[2]*d[2]; float D2 = v[0]*v[0] + v[1]*v[1] + v[2]*v[2] - b*b; float D = sqrtf(fmaxf(D2, .04f)); if (D > 45 || b < -40) continue; float I = q[17]; int pf = (int)q[15];
      float a0 = atan2f(-b, D), a1 = atan2f(zmax - b, D); float s = 0; for (int j = 0; j < 6; j++) { float a = a0 + (a1-a0)*(j + jit)/6; float t = b + D*tanf(a); float px = o[0]+d[0]*t-q[0], py = o[1]+d[1]*t-q[1], pz = o[2]+d[2]*t-q[2]; float di = 1/sqrtf(px*px+py*py+pz*pz+.02f); float c = pf == 3 ? 1 : (px*q[9]+py*q[10]+pz*q[11])*di; if (c <= 0) continue; float ct = -(px*d[0]+py*d[1]+pz*d[2])*di; float ph = (1-g*g)/powf(1+g*g+2*g*ct, 1.5f)*.0796f; s += prof(pf, q[16], c)*(pf == 1 ? c : 1)*ph*expf(-sig*1.2f*t); }
      s *= (a1-a0)/6/D*sig*I; acc[0] += q[12]*s; acc[1] += q[13]*s; acc[2] += q[14]*s; }
    float* p = out + (y*w+x)*3; p[0] = acc[0]; p[1] = acc[1]; p[2] = acc[2]; }
}
// colour of light scattered towards the eye by a puff of droplets
void lightpuffs(int n, float* P, int S, const float* eye, int nl, const float* L, float g, const float* amb) {
#pragma omp parallel for num_threads(2)
  for (int i = 0; i < n; i++) { float* p = P + i*S; float c[3] = {amb[0], amb[1], amb[2]}; float v[3] = {eye[0]-p[0], eye[1]-p[1], eye[2]-p[2]}; float vl = 1/sqrtf(v[0]*v[0]+v[1]*v[1]+v[2]*v[2]+1e-6f);
    for (int k = 0; k < nl; k++) { const float* q = L + k*18; float x = p[0]-q[0], y = p[1]-q[1], z = p[2]-q[2]; float r2 = x*x+y*y+z*z; if (r2 > 8100) continue; float d = 1/sqrtf(r2+1e-4f); int pf = (int)q[15]; float cn = pf == 3 ? 1 : (x*q[9]+y*q[10]+z*q[11])*d; if (cn <= 0) continue; float ct = (x*v[0]+y*v[1]+z*v[2])*d*vl; float ph = (1-g*g)/powf(1+g*g-2*g*ct, 1.5f)*.0796f*.8f + .0796f*.2f; float s = prof(pf, q[16], cn)*(pf == 1 ? cn : 1)*ph*q[17]/(r2+p[6]*p[6]+.3f); c[0] += q[12]*s; c[1] += q[13]*s; c[2] += q[14]*s; }
    p[8] = c[0]; p[9] = c[1]; p[10] = c[2]; }
}
static int proj(const float* c, float tanV, int w, int h, const float* p, float* s) { float v[3] = {p[0]-c[0], p[1]-c[1], p[2]-c[2]}; float z = v[0]*c[9]+v[1]*c[10]+v[2]*c[11]; float k = h/(2*tanV); s[2] = z; if (z < .12f) return 0; s[0] = w*.5f + (v[0]*c[3]+v[1]*c[4]+v[2]*c[5])/z*k; s[1] = h*.5f - (v[0]*c[6]+v[1]*c[7]+v[2]*c[8])/z*k; return 1; }
// puffs: x0 y0 z0 x1.. (3..5 = end of shutter), r, tau, rgb, seed ; accumulates optical depth and light, order independent
void puffs(int w, int h, const float* iz, const float* c0, const float* c1, float tanV, int n, const float* P, int S, const float* nz, float* tau, float* rgb, float nearfade) {
  float k = h/(2*tanV);
#pragma omp parallel num_threads(2)
  {
#ifdef _OPENMP
    extern int omp_get_thread_num(void); int id = omp_get_thread_num();
#else
    int id = -1;
#endif
    int ya = id == 1 ? h/2 : 0, yb = id == 0 ? h/2 : h;      // without OpenMP one pass does the whole picture
    for (int i = 0; i < n; i++) { const float* p = P + i*S; float a[3], b[3]; if (!proj(c0, tanV, w, h, p, a) || !proj(c1, tanV, w, h, p+3, b)) continue; float R = p[6]*k/(.5f*(a[2]+b[2])); if (R < .4f) R = .4f; float dx = b[0]-a[0], dy = b[1]-a[1]; float mv = sqrtf(dx*dx+dy*dy); int m = (int)cl(mv/(R*.5f) + 1, 1, 14); float t0 = p[7]/m*cl((a[2]-.3f)/nearfade, 0, 1); if (t0 < 1e-5f) continue;
      for (int j = 0; j < m; j++) { float f = m == 1 ? .5f : (j+.5f)/m; float cx = a[0]+dx*f, cy = a[1]+dy*f, z = a[2]+(b[2]-a[2])*f; int x0 = (int)fmaxf(cx-R*1.6f, 0), x1 = (int)fminf(cx+R*1.6f+1, w), y0 = (int)fmaxf(cy-R*1.6f, ya), y1 = (int)fminf(cy+R*1.6f+1, yb); float ir = 1/R, izr = 1/(p[6]+.05f); float su = p[11]*37.7f, sv = p[11]*91.3f;
        for (int y = y0; y < y1; y++) { float ey = (y+.5f-cy)*ir; for (int x = x0; x < x1; x++) { float ex = (x+.5f-cx)*ir; float q = ex*ex+ey*ey; if (q > 2.56f) continue; float e = expf(-q*1.9f) - .0077f; int ux = ((int)((ex+su)*52)) & 255, uy = ((int)((ey+sv)*52)) & 255; float no = nz[uy*256+ux]; float zf = cl((1/iz[y*w+x]-z)*izr + .5f, 0, 1); float t = t0*e*(.25f+1.5f*no)*zf; tau[y*w+x] += t; float* o = rgb+(y*w+x)*3; o[0] += t*p[8]; o[1] += t*p[9]; o[2] += t*p[10]; } } } }
  }
}
// glowing streaks: p0 p1 rgb width(m)
void streaks(int w, int h, const float* iz, const float* c0, const float* c1, float tanV, int n, const float* P, float* img) {
  float k = h/(2*tanV);
  for (int i = 0; i < n; i++) { const float* p = P + i*10; float a[3], b[3]; if (!proj(c0, tanV, w, h, p, a) || !proj(c1, tanV, w, h, p+3, b)) continue; float z = .5f*(a[2]+b[2]); float r = fmaxf(p[9]*k/z, .55f); float gain = fminf(1, p[9]*k/z/.55f); float dx = b[0]-a[0], dy = b[1]-a[1], l2 = dx*dx+dy*dy; float len = sqrtf(l2)+2*r; float e = gain*(2*r)/len; e = e*3 < 1 ? e*3 : 1; float pad = r*2.2f+1; int x0 = (int)fmaxf(fminf(a[0], b[0])-pad, 0), x1 = (int)fminf(fmaxf(a[0], b[0])+pad+1, w), y0 = (int)fmaxf(fminf(a[1], b[1])-pad, 0), y1 = (int)fminf(fmaxf(a[1], b[1])+pad+1, h); if ((long)(x1-x0)*(y1-y0) > 4000000) continue;
    for (int y = y0; y < y1; y++) for (int x = x0; x < x1; x++) { float qx = x+.5f-a[0], qy = y+.5f-a[1]; float t = l2 > 1e-4f ? cl((qx*dx+qy*dy)/l2, 0, 1) : 0; float ex = qx-dx*t, ey = qy-dy*t; float q = (ex*ex+ey*ey)/(r*r); if (q > 4.8f) continue; if (1/iz[y*w+x] < (a[2]+(b[2]-a[2])*t)*.985f) continue; float g = expf(-q*1.3f)*e*(.35f+.65f*t); float* o = img+(y*w+x)*3; o[0] += p[6]*g; o[1] += p[7]*g; o[2] += p[8]*g; } }
}
void grade(long n, float* a, const float* v, float ex, float sat, const float* sh, const float* hi, float con, float tint) {
#pragma omp parallel for num_threads(2)
  for (long i = 0; i < n; i++) { float c[3]; for (int k = 0; k < 3; k++) { float x = a[i*3+k]*ex*v[i]; x = x*(2.51f*x+.03f)/(x*(2.43f*x+.59f)+.14f); c[k] = cl(x, 0, 1); } float l = .2126f*c[0]+.7152f*c[1]+.0722f*c[2]; float q = ss(0, .75f, l);
    for (int k = 0; k < 3; k++) { float x = l+(c[k]-l)*sat; x = x*(sh[k]*(1-q)+hi[k]*q); x = powf(cl(x, 0, 1), .4545f); x = x+con*(x-.42f)*x*(1-x)*4; a[i*3+k] = cl(x, 0, 1); } }
}
