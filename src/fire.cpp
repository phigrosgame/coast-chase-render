// threads, pressure solver and light volume for fire.ispc
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <cmath>
#include <algorithm>
#include <thread>
#include <vector>
#include <atomic>
#include "fire_ispc.h"
using namespace std; typedef vector<float> VF;
template<class F> static void par(int n, int nt, F f) { if (nt < 2 || n < 2) { f(0, n); return; } vector<thread> t; int c = max(1, n/(nt*4)); atomic<int> x(0); auto w = [&]() { int k; while ((k = x.fetch_add(c)) < n) f(k, min(k+c, n)); }; for (int i = 1; i < nt; i++) t.emplace_back(w); w(); for (auto& q : t) q.join(); }
struct Sim { int nx, ny, nz, nt; float h; float *A, *B, *C, *E; vector<VF> P, D; vector<int> X, Y, Z; };
extern "C" {
Sim* fire_new(int nx, int ny, int nz, float h, int nt, float amb) { Sim* s = new Sim; s->nx = nx; s->ny = ny; s->nz = nz; s->h = h; s->nt = nt; size_t n = (size_t)nx*ny*nz*8; for (float** p : {&s->A, &s->B, &s->C, &s->E}) { *p = (float*)aligned_alloc(64, n*4); memset(*p, 0, n*4); } for (size_t i = 0; i < n; i += 8) s->A[i+3] = amb; int a = nx, b = ny, c = nz; while (1) { s->X.push_back(a); s->Y.push_back(b); s->Z.push_back(c); s->P.emplace_back((size_t)a*b*c, 0.f); s->D.emplace_back((size_t)a*b*c, 0.f); if (a % 2 || b % 2 || c % 2 || min(a, min(b, c)) <= 4) break; a /= 2; b /= 2; c /= 2; } return s; }
void fire_wind(Sim* s, float u, float v) { size_t n = (size_t)s->nx*s->ny*s->nz*8; for (size_t i = 0; i < n; i += 8) { s->A[i] = u; s->A[i+1] = v; } }
void fire_free(Sim* s) { free(s->A); free(s->B); free(s->C); free(s->E); delete s; }
static void vcyc(Sim* s, int l) { int nx = s->X[l], ny = s->Y[l], nz = s->Z[l], nt = l < 3 ? s->nt : 1; float *P = s->P[l].data(), *D = s->D[l].data(); bool last = l + 1 == (int)s->X.size(); auto sm = [&](int n, float om) { for (int k = 0; k < n; k++) for (int c = 0; c < 2; c++) par(nz, nt, [&](int a, int b) { ispc::smooth(P, D, nx, ny, nz, a, b, c, om); }); };
  if (last) { sm(24, 1.5f); return; } sm(2, 1.f); par(nz/2, nt, [&](int a, int b) { ispc::restrict(P, D, s->D[l+1].data(), nx, ny, nz, a, b); }); fill(s->P[l+1].begin(), s->P[l+1].end(), 0.f); vcyc(s, l+1); par(nz, nt, [&](int a, int b) { ispc::prolong(P, s->P[l+1].data(), nx, ny, nz, a, b); }); sm(2, 1.f); }
void fire_step(Sim* s, ispc::Par* q, const ispc::Src* S, int ns, int cyc) {
  int nx = s->nx, ny = s->ny, nz = s->nz, nt = s->nt; float k = q->dt/s->h; float *D = s->D[0].data(), *P = s->P[0].data();
  par(nz, nt, [&](int a, int b) { ispc::advect(s->A, s->A, s->B, nx, ny, nz, a, b, k); }); par(nz, nt, [&](int a, int b) { ispc::advect(s->B, s->A, s->C, nx, ny, nz, a, b, -k); }); par(nz, nt, [&](int a, int b) { ispc::correct(s->A, s->B, s->C, s->E, nx, ny, nz, a, b, k); }); swap(s->A, s->E);
  par(nz, nt, [&](int a, int b) { ispc::react(s->A, D, nx, ny, nz, a, b, q, S, ns); });
  if (q->conf > 0) { par(nz, nt, [&](int a, int b) { ispc::curlmag(s->A, P, nx, ny, nz, a, b); }); memcpy(s->B, s->A, (size_t)nx*ny*nz*32); par(nz, nt, [&](int a, int b) { ispc::confine(s->A, s->B, P, nx, ny, nz, a, b, q->conf*q->dt*.5f); }); }
  par(nz, nt, [&](int a, int b) { ispc::divergence(s->A, D, nx, ny, nz, a, b, s->h); }); fill(s->P[0].begin(), s->P[0].end(), 0.f); for (int i = 0; i < cyc; i++) vcyc(s, 0); par(nz, nt, [&](int a, int b) { ispc::gradient(s->A, P, nx, ny, nz, a, b, s->h); });
  par(nz, nt, [&](int a, int b) { ispc::soften(s->B, s->A, nx, ny, nz, a, b, .24f, .075f); }); swap(s->A, s->B);
}
// temperature and soot as bytes: T 0..2.55 thousand kelvin, soot as a square root (0..6)
void fire_snap(Sim* s, uint8_t* o) { int nx = s->nx, ny = s->ny, nz = s->nz; size_t Y = nx, Z = (size_t)nx*ny; auto q = [&](size_t c, int k) { const float* p = s->A + c*8; return k ? max(p[4] + p[5]*.35f, 0.f) : p[3]; }; par(nz, s->nt, [&](int a, int b) { for (int k = a; k < b; k++) for (int j = 0; j < ny; j++) for (int i = 0; i < nx; i++) { size_t c = ((size_t)k*ny + j)*nx + i; float v[2]; for (int e = 0; e < 2; e++) v[e] = .5f*q(c, e) + (q(i > 0 ? c-1 : c, e) + q(i < nx-1 ? c+1 : c, e) + q(j > 0 ? c-Y : c, e) + q(j < ny-1 ? c+Y : c, e) + q(k > 0 ? c-Z : c, e) + q(k < nz-1 ? c+Z : c, e))*(1/12.f); o[c*2] = (uint8_t)min(max(v[0]*100.f + .5f, 0.f), 255.f); o[c*2+1] = (uint8_t)min(sqrtf(v[1]/6.f)*255.f + .5f, 255.f); } }); }
float fire_max(Sim* s) { float m = 0; size_t n = (size_t)s->nx*s->ny*s->nz*8; for (size_t i = 0; i < n; i += 8) m = max(m, max(fabsf(s->A[i]), max(fabsf(s->A[i+1]), fabsf(s->A[i+2])))); return m; }
// light inside the cloud on a coarse grid: how much sky gets in, and the glow of the flames spread around. also returns the brightest regions as lamps
void fire_light(const uint8_t* V, int nx, int ny, int nz, int m, float h, float kap, float gain, const float* BB, float* L, int nt, float glow) {
  int a = nx/m, b = ny/m, c = nz/m; size_t n = (size_t)a*b*c; VF S(n), G(n*3); par(c, nt, [&](int k0, int k1) { for (int k = k0; k < k1; k++) for (int j = 0; j < b; j++) for (int i = 0; i < a; i++) { float s = 0, e[3] = {0,0,0}; for (int z = 0; z < m; z++) for (int y = 0; y < m; y++) for (int x = 0; x < m; x++) { const uint8_t* v = V + (((size_t)(k*m+z)*ny + j*m+y)*nx + i*m+x)*2; float q = v[1]*v[1]*(6.f/65025); s += q; float w = q*kap*h; w = 1 - expf(-w); const float* t = BB + v[0]*4*3; for (int r = 0; r < 3; r++) e[r] += t[r]*w; } size_t p = ((size_t)k*b + j)*a + i; S[p] = s/(m*m*m)*kap*h*m; for (int r = 0; r < 3; r++) G[p*3+r] = e[r]*gain/(m*m*m)*m; } });
  par(b, nt, [&](int j0, int j1) { for (int j = j0; j < j1; j++) for (int i = 0; i < a; i++) { float t = 0; for (int k = c-1; k >= 0; k--) { size_t p = ((size_t)k*b + j)*a + i; t += .5f*S[p]; float sd = 0; int cnt = 0; for (int q = 1; q < 6; q++) { if (i+q < a) sd += S[p+q]; if (j+q < b) sd += S[p+(size_t)q*a]; if (i-q >= 0) sd += S[p-q]; if (j-q >= 0) sd += S[p-(size_t)q*a]; } L[p*4] = .55f*expf(-t*.8f) + .45f*expf(-sd*.25f*1.4f); t += .5f*S[p]; } } });
  VF T(n*3); auto box = [&](int ax, int r) { int d[3] = {a,b,c}; size_t st = ax == 0 ? 1 : ax == 1 ? a : (size_t)a*b; int N = d[ax], N1 = d[(ax+1)%3], N2 = d[(ax+2)%3]; size_t s1 = (ax+1)%3 == 0 ? 1 : (ax+1)%3 == 1 ? a : (size_t)a*b, s2 = (ax+2)%3 == 0 ? 1 : (ax+2)%3 == 1 ? a : (size_t)a*b; for (int q = 0; q < N2; q++) for (int w = 0; w < N1; w++) for (int ch = 0; ch < 3; ch++) { float s = 0; for (int i = 0; i < min(r, N); i++) s += G[(q*s2 + w*s1 + i*st)*3+ch]; for (int i = 0; i < N; i++) { if (i + r < N) s += G[(q*s2 + w*s1 + (i+r)*st)*3+ch]; if (i - r - 1 >= 0) s -= G[(q*s2 + w*s1 + (i-r-1)*st)*3+ch]; T[(q*s2 + w*s1 + i*st)*3+ch] = s/(2*r+1); } } swap(G, T); };
  VF K = G; VF Q(n*3, 0.f); for (int pass = 0; pass < 2; pass++) { G = K; int r = pass ? 7 : 2; for (int it = 0; it < 2; it++) for (int ax = 0; ax < 3; ax++) box(ax, r); float w = pass ? 9.f : 2.2f; for (size_t i = 0; i < n*3; i++) Q[i] += G[i]*w; } for (size_t p = 0; p < n; p++) for (int r = 0; r < 3; r++) L[p*4+1+r] = Q[p*3+r]*glow;
}
void fire_draw(const ispc::View* G, const uint8_t* V, const float* L, const float* BB, const float* z, float* img, int nt) { par((G->H + 7)/8, nt, [&](int a, int b) { for (int k = a; k < b; k++) ispc::picture(G, V, L, BB, z, img, k*8, min(k*8+8, G->H)); }); }
}
