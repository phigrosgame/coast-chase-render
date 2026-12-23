// Host: loads a scene, places the moving parts for each frame, traces, denoises and stores half-float frames.
#include <embree4/rtcore.h>
#include <OpenImageDenoise/oidn.hpp>
#if defined(__x86_64__)
#include <immintrin.h>
#endif
#include <unistd.h>
#include <atomic>
#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <thread>
#include <vector>
#include "ct2_ispc.h"
#if defined(__x86_64__)
static inline void fast_zero() { _MM_SET_FLUSH_ZERO_MODE(_MM_FLUSH_ZERO_ON); _MM_SET_DENORMALS_ZERO_MODE(_MM_DENORMALS_ZERO_ON); }
static inline void half4(uint16_t* o, float a, float b, float c, float d) { _mm_storel_epi64((__m128i*)o, _mm_cvtps_ph(_mm_set_ps(d, c, b, a), 0)); }
#else
static inline void fast_zero() { uint64_t f; asm volatile("mrs %0, fpcr" : "=r"(f)); f |= 1ull << 24; asm volatile("msr fpcr, %0" : : "r"(f)); }
static inline void half4(uint16_t* o, float a, float b, float c, float d) { __fp16 v[4] = {(__fp16)a, (__fp16)b, (__fp16)c, (__fp16)d}; memcpy(o, v, 8); }
#endif
using namespace std; typedef chrono::steady_clock Clk; static double sec(Clk::time_point a) { return chrono::duration<double>(Clk::now() - a).count(); }
static double envd(const char* k, double d) { const char* v = getenv(k); return v ? atof(v) : d; }
static vector<char> slurp(const char* p) { FILE* f = fopen(p, "rb"); if (!f) { perror(p); exit(1); } fseek(f, 0, SEEK_END); size_t n = ftell(f); rewind(f); vector<char> b(n); if (fread(b.data(), 1, n, f) != n) exit(1); fclose(f); return b; }
struct Mesh { vector<char> last; int nv, nt, vb, tb, lat; const float *P; RTCScene s = nullptr, dyn = nullptr; RTCGeometry dg = nullptr; bool dirty = false; };
// ---- crushed sheet metal: every point of a part is pushed by a list of dents given in the car's own coordinates
struct Dent { float p[3], type, d[3], depth, r[3], fold, freq, seed, soft, pad; };
static inline float vn(int x, int y, int z) { uint32_t h = (uint32_t)x*0x8da6b343u ^ (uint32_t)y*0xd8163841u ^ (uint32_t)z*0xcb1ab31fu; h ^= h >> 15; h *= 0x7feb352du; h ^= h >> 14; return (h >> 8)*(2.f/16777216.f) - 1.f; }
static float gn(float x, float y, float z) { float fx = floorf(x), fy = floorf(y), fz = floorf(z); int i = (int)fx, j = (int)fy, k = (int)fz; x -= fx; y -= fy; z -= fz; float u = x*x*x*(x*(x*6-15)+10), v = y*y*y*(y*(y*6-15)+10), w = z*z*z*(z*(z*6-15)+10); auto L = [](float a, float b, float t) { return a + (b-a)*t; }; return L(L(L(vn(i,j,k),vn(i+1,j,k),u), L(vn(i,j+1,k),vn(i+1,j+1,k),u), v), L(L(vn(i,j,k+1),vn(i+1,j,k+1),u), L(vn(i,j+1,k+1),vn(i+1,j+1,k+1),u), v), w); }
static inline float rdg(float n) { float a = fabsf(n); return 1 - 2*(a*a/(a + .09f)); }                       // sharp creases between smooth bulges
static void push(const Dent* D, int n, const float* x, float* o, float* dam) {
  float ax = 0, ay = 0, az = 0, dm = 0;
  for (int i = 0; i < n; i++) { const Dent& q = D[i]; float vx = x[0]-q.p[0], vy = x[1]-q.p[1], vz = x[2]-q.p[2];
    if (q.type < .5f) { float a = vx/q.r[0], b = vy/q.r[1], c = vz/q.r[2]; float r2 = a*a + b*b + c*c; if (r2 >= 1) continue; float w = (1-r2)*(1-r2); float f = rdg(gn(x[0]*q.freq + q.seed, x[1]*q.freq, x[2]*q.freq))*q.fold*w; float k = q.depth*w + f; ax += q.d[0]*k; ay += q.d[1]*k; az += q.d[2]*k; dm += w*(fabsf(q.depth)*2.6f + fmaxf(f, 0.f)*5); }
    else { float t = vx*q.d[0] + vy*q.d[1] + vz*q.d[2]; float L = q.r[0]; if (t >= L) continue; if (t < 0) t = 0; float s = 1 - t/L; float e = (x[0]-q.r[1])/q.r[2]; float dep = q.depth*(.62f + .38f*expf(-e*e))*(1 + .22f*gn(x[0]*2.1f + q.seed, x[2]*2.3f, 3.7f)); float k = dep*s*s; ax += q.d[0]*k; ay += q.d[1]*k; az += q.d[2]*k;
      float st = s*dep/L; float ex = x[0]*.55f, ez = x[2] - .32f; float il = 1/sqrtf(ex*ex + ez*ez + 1e-3f); float w = fminf(t*5, 1.f); float f1 = rdg(gn(t*q.freq + q.seed, x[0]*q.freq*.42f, x[2]*q.freq*.42f)), f2 = rdg(gn(t*q.freq*2.3f, x[0]*q.freq*1.3f + q.seed, x[2]*q.freq*1.3f)); float f3 = rdg(gn(t*q.freq*4.9f + 7, x[0]*q.freq*3.7f, x[2]*q.freq*3.7f + q.seed)); float f = (f1 + .48f*f2 + .16f*f3)*q.fold*st*2.4f*(.35f + .65f*w); ax += ex*il*f; az += ez*il*f; ay += q.d[1]*f*.35f; dm += st*.95f + fmaxf(f1*.6f + f2*.5f + f3*.25f, 0.f)*fminf(st*2.2f, 1.f)*.62f; } }
  o[0] = x[0]+ax; o[1] = x[1]+ay; o[2] = x[2]+az; if (o[2] < .05f && x[2] >= .05f) o[2] = .05f; if (dam) *dam = fminf(dm, 1.15f);
}
int main(int argc, char** argv) {
  if (argc < 9) { fprintf(stderr, "ct2 scene frames outdir W H f0 f1 step\n"); return 1; }
  string out = argv[3]; int W = atoi(argv[4]), H = atoi(argv[5]), f0 = atoi(argv[6]), f1 = atoi(argv[7]), fst = atoi(argv[8]); const int NTH = envd("NTH", max(1u, thread::hardware_concurrency())), SPP = envd("SPP", 16), BNC = envd("BNC", 2);
  auto t0 = Clk::now(); auto sb = slurp(argv[1]); const char* p = sb.data(); const int* hd = (const int*)p; p += 128; int nTex = hd[1], nTxl = hd[2], nMat = hd[3], nMesh = hd[4], nIns = hd[5]; const int ew = hd[6], eh = hd[7], pw = hd[8], ph = hd[9]; float suno = ((const float*)hd)[10]; const int* sp = hd + 11;
  auto take = [&](size_t bytes) { const char* q = p; p += (bytes + 15)/16*16; return q; };
  const int* texH = (const int*)take(nTex*20); const uint32_t* texD = (const uint32_t*)take((size_t)nTxl*4); const float* mat = (const float*)take((size_t)nMat*160); const float* envL = (const float*)take((size_t)ew*eh*12); const float* envH = (const float*)take((size_t)pw*ph*12);
  char cfg[96]; snprintf(cfg, 96, "threads=%d%s", NTH, getenv("ISA") ? getenv("ISA") :
#if defined(__x86_64__)
    ",isa=avx512,frequency_level=simd512"
#else
    ""
#endif
    ); RTCDevice dev = rtcNewDevice(cfg); vector<Mesh> ms(nMesh); vector<float> vN, vU, vR; vector<int> tI, tM, mT;
  for (auto& m : ms) {
    const int* h = (const int*)take(16); m.nv = h[0]; m.nt = h[1]; m.lat = h[2]; m.P = (const float*)take((size_t)m.nv*12); const float* N = (const float*)take((size_t)m.nv*12); const float* U = (const float*)take((size_t)m.nv*8); const int* T = (const int*)take((size_t)m.nt*12); const int* M = (const int*)take((size_t)m.nt*4);
    m.vb = vN.size()/3; m.tb = tM.size(); mT.push_back(m.tb); vN.insert(vN.end(), N, N + (size_t)m.nv*3); vR.insert(vR.end(), m.P, m.P + (size_t)m.nv*3); vU.insert(vU.end(), U, U + (size_t)m.nv*2); for (size_t i = 0; i < (size_t)m.nt*3; i++) tI.push_back(T[i] + m.vb); tM.insert(tM.end(), M, M + m.nt);
    m.s = rtcNewScene(dev); rtcSetSceneBuildQuality(m.s, RTC_BUILD_QUALITY_HIGH); RTCGeometry g = rtcNewGeometry(dev, RTC_GEOMETRY_TYPE_TRIANGLE); memcpy(rtcSetNewGeometryBuffer(g, RTC_BUFFER_TYPE_VERTEX, 0, RTC_FORMAT_FLOAT3, 12, m.nv), m.P, (size_t)m.nv*12); memcpy(rtcSetNewGeometryBuffer(g, RTC_BUFFER_TYPE_INDEX, 0, RTC_FORMAT_UINT3, 12, m.nt), T, (size_t)m.nt*12); rtcCommitGeometry(g); rtcAttachGeometry(m.s, g); rtcReleaseGeometry(g); rtcCommitScene(m.s);
  }
  vector<float> N0s; const int* iM = (const int*)take((size_t)nIns*8); const float* iX = (const float*)take((size_t)nIns*48);
  // sky: table for picking directions by brightness
  const int gw = 256, gh = 128; vector<float> gP(gw*gh), gQ(gw*gh); vector<int> gA(gw*gh); { double tot = 0; vector<double> q(gw*gh); for (int j = 0; j < gh; j++) for (int i = 0; i < gw; i++) { double s = 0; int n = 0; for (int y = j*eh/gh; y < (j+1)*eh/gh; y++) for (int x = i*ew/gw; x < (i+1)*ew/gw; x++) { const float* e = envL + ((size_t)y*ew + x)*3; s += .2126*e[0] + .7152*e[1] + .0722*e[2]; n++; } q[j*gw+i] = (s/n + 1e-4)*sin((j + .5)/gh*M_PI); tot += q[j*gw+i]; }
    vector<int> lo, hi; for (int k = 0; k < gw*gh; k++) { q[k] = q[k]/tot*gw*gh; gP[k] = q[k]/(2*M_PI*M_PI); (q[k] < 1 ? lo : hi).push_back(k); } while (!lo.empty() && !hi.empty()) { int a = lo.back(), b = hi.back(); lo.pop_back(); gQ[a] = q[a]; gA[a] = b; q[b] -= 1 - q[a]; if (q[b] < 1) { hi.pop_back(); lo.push_back(b); } } for (int k : lo) gQ[k] = 1, gA[k] = k; for (int k : hi) gQ[k] = 1, gA[k] = k; }
  fprintf(stderr, "%d meshes, %.2fM triangles, %d placed, %.0f MB textures, loaded in %.1f s, %d threads\n", nMesh, tM.size()/1e6, nIns, nTxl*4e-6, sec(t0), NTH);
  auto fb = slurp(argv[2]); const char* fh = fb.data(); int nfr; memcpy(&nfr, fh, 4); const int64_t* off = (const int64_t*)(fh + 8);
  const int TILE = 32; int tw = (W + TILE - 1)/TILE, th = (H + TILE - 1)/TILE, nt = tw*th, cap = TILE*TILE*SPP + 64; vector<float> acc((size_t)W*H*12);
  oidn::DeviceRef od = oidn::newDevice(oidn::DeviceType::CPU); od.set("numThreads", NTH); od.commit(); oidn::BufferRef bc = od.newBuffer((size_t)W*H*12), ba = od.newBuffer((size_t)W*H*12), bn = od.newBuffer((size_t)W*H*12), bo = od.newBuffer((size_t)W*H*12); float *col = (float*)bc.getData(), *alb = (float*)ba.getData(), *nor = (float*)bn.getData(), *den = (float*)bo.getData();
  oidn::FilterRef flt = od.newFilter("RT"); flt.setImage("color", bc, oidn::Format::Float3, W, H); flt.setImage("albedo", ba, oidn::Format::Float3, W, H); flt.setImage("normal", bn, oidn::Format::Float3, W, H); flt.setImage("output", bo, oidn::Format::Float3, W, H); flt.set("hdr", true); flt.set("quality", envd("OQ", 0) > 0 ? oidn::Quality::High : envd("OQ", 0) < 0 ? oidn::Quality::Fast : oidn::Quality::Balanced); flt.commit();
  struct TD { ispc::Paths s; vector<float> mem; vector<int> pix, smp; }; vector<TD> td(NTH); for (auto& t : td) { t.mem.resize((size_t)cap*27 + 64); float** f = (float**)&t.s; for (int i = 0; i < 27; i++) f[i] = t.mem.data() + (size_t)i*cap; t.pix.resize(cap); t.smp.resize(cap); }
  vector<int> ord(TILE*TILE); for (int i = 0; i < TILE*TILE; i++) { int x = 0, y = 0; for (int b = 0; b < 5; b++) x |= ((i >> (2*b)) & 1) << b, y |= ((i >> (2*b + 1)) & 1) << b; ord[i] = y*TILE + x; }
  for (int fr = f0; fr < f1 && fr < nfr; fr += fst) {
    char fn[512], ft[520]; snprintf(fn, 512, "%s/%05d.rgbd", out.c_str(), fr); snprintf(ft, 520, "%s.part", fn); if (access(fn, F_OK) == 0 && !getenv("FORCE")) continue;
    auto tf = Clk::now(); const char* q = fh + off[fr]; ispc::Ctx C; memset(&C, 0, sizeof C); memcpy(C.c0, q, 96); q += 96; const float* g = (const float*)q; q += 32; C.tanV = g[0]; C.focus = g[1]; C.lens = g[2]; C.time = g[3]; C.lampcap = g[4]; const int* h = (const int*)q; q += 16; int nl = h[0], nd = h[1], nf = h[2]; vector<ispc::Lamp> Ls(nl + 1); memcpy(Ls.data(), q, nl*48); q += nl*48;
    int ni = nIns + nd; vector<int> II(ni*8 + 8); vector<float> xf(iX, iX + (size_t)nIns*12); for (int i = 0; i < nIns; i++) { II[i*8] = iM[i*2]; II[i*8+2] = i*12; II[i*8+3] = 1; II[i*8+4] = iM[i*2+1]; }
    for (int k = 0; k < nd; k++) { const int* r = (const int*)q; q += 16; int i = nIns + k; II[i*8] = r[0]; II[i*8+2] = xf.size(); II[i*8+3] = r[1]; II[i*8+4] = r[2]; xf.insert(xf.end(), (const float*)q, (const float*)q + r[1]*12); q += r[1]*48; }
    for (int i = nIns; i < ni; i++) if (II[i*8+4] & 12) { memcpy(&II[i*8+5], q, 12); q += 16; }
    vector<char> isdyn(nMesh, 0);
    for (int k = 0; k < nf; k++) {                                            // bent meshes: new points at the start and end of the exposure
      const int* r = (const int*)q; q += 16; Mesh& m = ms[r[0]];
      if (r[3] == 1) {                                                        // dents: move the points and tilt the normals here
        size_t nb = (size_t)r[1]*64; isdyn[r[0]] = 1; if (m.last.size() == nb && m.dyn && !memcmp(m.last.data(), q, nb)) { q += nb; continue; } m.last.assign(q, q + nb); vector<Dent> D(r[1]); memcpy((void*)D.data(), q, nb); q += nb; const int* T = &tI[(size_t)m.tb*3];
        if (!m.dyn) { m.dyn = rtcNewScene(dev); rtcSetSceneBuildQuality(m.dyn, RTC_BUILD_QUALITY_MEDIUM); m.dg = rtcNewGeometry(dev, RTC_GEOMETRY_TYPE_TRIANGLE); rtcSetNewGeometryBuffer(m.dg, RTC_BUFFER_TYPE_VERTEX, 0, RTC_FORMAT_FLOAT3, 12, m.nv); int* t = (int*)rtcSetNewGeometryBuffer(m.dg, RTC_BUFFER_TYPE_INDEX, 0, RTC_FORMAT_UINT3, 12, m.nt); for (int i = 0; i < m.nt*3; i++) t[i] = T[i] - m.vb; rtcCommitGeometry(m.dg); rtcAttachGeometry(m.dyn, m.dg); }
        if (N0s.empty()) N0s = vN; vector<char> pm(m.nv, 1); for (int i = 0; i < m.nt; i++) if (mat[(size_t)tM[m.tb+i]*40+26] <= 0) for (int c = 0; c < 3; c++) pm[T[i*3+c]-m.vb] = 0;
        float* V = (float*)rtcGetGeometryBufferData(m.dg, RTC_BUFFER_TYPE_VERTEX, 0); auto job = [&](int id) { for (int i = id; i < m.nv; i += NTH) { const float* x = m.P + i*3; const float* n = &N0s[(size_t)(m.vb+i)*3]; float o[3], dm; push(D.data(), D.size(), x, o, &dm); float ax = fabsf(n[0]) > .8f ? 0.f : 1.f, ay = 1 - ax; float t[3] = { ay*n[2], -ax*n[2], ax*n[1] - ay*n[0] }; float l = 1/sqrtf(t[0]*t[0]+t[1]*t[1]+t[2]*t[2]+1e-12f); for (float& v : t) v *= l; float b[3] = { n[1]*t[2]-n[2]*t[1], n[2]*t[0]-n[0]*t[2], n[0]*t[1]-n[1]*t[0] }; const float h = .004f; float p1[3], p2[3], a1[3], a2[3]; for (int c = 0; c < 3; c++) p1[c] = x[c]+t[c]*h, p2[c] = x[c]+b[c]*h; push(D.data(), D.size(), p1, a1, nullptr); push(D.data(), D.size(), p2, a2, nullptr); for (int c = 0; c < 3; c++) a1[c] -= o[c], a2[c] -= o[c]; float* N = &vN[(size_t)(m.vb+i)*3]; N[0] = a1[1]*a2[2]-a1[2]*a2[1]; N[1] = a1[2]*a2[0]-a1[0]*a2[2]; N[2] = a1[0]*a2[1]-a1[1]*a2[0]; l = 1/sqrtf(N[0]*N[0]+N[1]*N[1]+N[2]*N[2]+1e-20f); for (int c = 0; c < 3; c++) N[c] *= l, V[i*3+c] = o[c]; if (pm[i]) vU[(size_t)(m.vb+i)*2] = dm; } };
        vector<thread> tj; for (int k2 = 1; k2 < NTH; k2++) tj.emplace_back(job, k2); job(0); for (auto& t : tj) t.join(); rtcUpdateGeometryBuffer(m.dg, RTC_BUFFER_TYPE_VERTEX, 0); rtcCommitGeometry(m.dg); rtcCommitScene(m.dyn); continue;
      }
      const float *P0 = (const float*)q, *P1 = P0 + (size_t)m.nv*3; q += (size_t)m.nv*24; isdyn[r[0]] = 1; m.dirty = true; const int* T = &tI[(size_t)m.tb*3];
      if (!m.dyn) { m.dyn = rtcNewScene(dev); rtcSetSceneBuildQuality(m.dyn, RTC_BUILD_QUALITY_MEDIUM); rtcSetSceneFlags(m.dyn, RTC_SCENE_FLAG_DYNAMIC); m.dg = rtcNewGeometry(dev, RTC_GEOMETRY_TYPE_TRIANGLE); rtcSetGeometryTimeStepCount(m.dg, 2); for (int s = 0; s < 2; s++) rtcSetNewGeometryBuffer(m.dg, RTC_BUFFER_TYPE_VERTEX, s, RTC_FORMAT_FLOAT3, 12, m.nv); int* t = (int*)rtcSetNewGeometryBuffer(m.dg, RTC_BUFFER_TYPE_INDEX, 0, RTC_FORMAT_UINT3, 12, m.nt); for (int i = 0; i < m.nt*3; i++) t[i] = T[i] - m.vb; rtcCommitGeometry(m.dg); rtcAttachGeometry(m.dyn, m.dg); }
      memcpy(rtcGetGeometryBufferData(m.dg, RTC_BUFFER_TYPE_VERTEX, 0), P0, (size_t)m.nv*12); memcpy(rtcGetGeometryBufferData(m.dg, RTC_BUFFER_TYPE_VERTEX, 1), P1, (size_t)m.nv*12); rtcUpdateGeometryBuffer(m.dg, RTC_BUFFER_TYPE_VERTEX, 0); rtcUpdateGeometryBuffer(m.dg, RTC_BUFFER_TYPE_VERTEX, 1); rtcCommitGeometry(m.dg); rtcCommitScene(m.dyn);
      const float* N0 = (const float*)q; q += (size_t)m.nv*12; memcpy(&vN[(size_t)m.vb*3], N0, (size_t)m.nv*12); }
    RTCScene tl = rtcNewScene(dev); rtcSetSceneBuildQuality(tl, RTC_BUILD_QUALITY_MEDIUM);
    for (int i = 0; i < ni; i++) { RTCGeometry g = rtcNewGeometry(dev, RTC_GEOMETRY_TYPE_INSTANCE); Mesh& m = ms[II[i*8]]; rtcSetGeometryInstancedScene(g, isdyn[II[i*8]] ? m.dyn : m.s); rtcSetGeometryTimeStepCount(g, II[i*8+3]); for (int k = 0; k < II[i*8+3]; k++) rtcSetGeometryTransform(g, k, RTC_FORMAT_FLOAT3X4_COLUMN_MAJOR, &xf[II[i*8+2] + k*12]); rtcSetGeometryMask(g, II[i*8+4] & 4 ? 4 : II[i*8+4] & 1 ? 2 : 3); rtcCommitGeometry(g); rtcAttachGeometryByID(tl, g, i); rtcReleaseGeometry(g); } rtcCommitScene(tl);
    C.W = W; C.H = H; C.maxB = BNC; C.nl = nl; C.spp = SPP; C.seed = fr + 1 + (int)envd("SEED", 0); C.clampI = envd("CLAMP", 10); C.pixA = 2*C.tanV/H*.7f; C.ew = ew; C.eh = eh; C.pw = pw; C.ph = ph; C.gw = gw; C.gh = gh; memcpy(&C.tNoise, sp, 36); C.suno = suno; C.tri = tI.data(); C.N = vN.data(); C.UV = vU.data(); C.R = vR.data(); C.tmat = tM.data(); C.mtri = mT.data(); C.inst = II.data(); C.xf = xf.data(); C.mat = mat; C.texH = texH; C.texD = texD; C.envL = envL; C.envH = envH; C.gP = gP.data(); C.gQ = gQ.data(); C.gA = gA.data(); C.lamps = Ls.data();
    fill(acc.begin(), acc.end(), 0.f); double tb = sec(tf); atomic<int> nx(0);
    auto work = [&](int id) { fast_zero(); TD& T = td[id]; int ti; while ((ti = nx++) < nt) { int xa = (ti % tw)*TILE, ya = (ti/tw)*TILE, n = 0; for (int j = 0; j < SPP; j++) for (int o : ord) { int x = xa + o % TILE, y = ya + o/TILE; if (x < W && y < H) { T.pix[n] = y*W + x; T.smp[n++] = j; } } ispc::render_batch(tl, &C, n, T.pix.data(), T.smp.data(), &T.s, acc.data()); } };
    vector<thread> ts; for (int k = 1; k < NTH; k++) ts.emplace_back(work, k); work(0); for (auto& t : ts) t.join();
    double tr = sec(tf); vector<float> dep((size_t)W*H); const float k = 1.f/SPP; for (size_t i = 0; i < (size_t)W*H; i++) { const float* a = &acc[i*12]; for (int c = 0; c < 3; c++) { col[i*3+c] = a[c]*k; alb[i*3+c] = a[3+c]*k; nor[i*3+c] = a[6+c]*k; } dep[i] = a[9]*k; }
    const float* res = col; if (!getenv("NODN")) { flt.execute(); res = den; } if (getenv("AUX")) res = getenv("AUX")[0] == 'n' ? nor : alb; { const char* e; if (od.getError(e) != oidn::Error::None) { fprintf(stderr, "oidn: %s\n", e); return 1; } }
    vector<uint16_t> hb((size_t)W*H*4); for (size_t i = 0; i < (size_t)W*H; i++) { half4(&hb[i*4], res[i*3], res[i*3+1], res[i*3+2], dep[i]*64); } FILE* f = fopen(ft, "wb"); fwrite(hb.data(), 2, hb.size(), f); fclose(f); rename(ft, fn); rtcReleaseScene(tl);
    for (int me = 0; me < nMesh; me++) if (ms[me].dirty && !isdyn[me]) ms[me].dirty = false;
    fprintf(stderr, "frame %d: setup %.2f trace %.2f total %.2f s\n", fr, tb, tr - tb, sec(tf));
  }
}
