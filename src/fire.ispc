// burning gas on a grid: movement, pressure and the picture. Cells hold u v w, temperature (kelvin/1000), soot, fuel (AoS, 8 floats)
#undef PI
#define PI 3.14159265f
#define CH 6
inline float sat(float x) { return clamp(x, 0.0f, 1.0f); }
inline float ss(float a, float b, float x) { x = sat((x-a)/(b-a)); return x*x*(3-2*x); }
static inline void lerp8(const uniform float * uniform A, uniform int nx, uniform int ny, uniform int nz, float x, float y, float z, float o[CH]) {
  x = clamp(x, 0.0f, nx - 1.001f); y = clamp(y, 0.0f, ny - 1.001f); z = clamp(z, 0.0f, nz - 1.001f); int i = (int)x, j = (int)y, k = (int)z; float a = x-i, b = y-j, c = z-k; int p = ((k*ny + j)*nx + i)*8; uniform int dy = nx*8, dz = nx*ny*8; float w0 = (1-a)*(1-b)*(1-c), w1 = a*(1-b)*(1-c), w2 = (1-a)*b*(1-c), w3 = a*b*(1-c), w4 = (1-a)*(1-b)*c, w5 = a*(1-b)*c, w6 = (1-a)*b*c, w7 = a*b*c;
  for (uniform int q = 0; q < CH; q++) { int e = p + q; o[q] = A[e]*w0 + A[e+8]*w1 + A[e+dy]*w2 + A[e+dy+8]*w3 + A[e+dz]*w4 + A[e+dz+8]*w5 + A[e+dz+dy]*w6 + A[e+dz+dy+8]*w7; }
}
// one step along the flow; dir +1 traces back in time, -1 forward (for the error estimate)
export void advect(const uniform float A[], const uniform float V[], uniform float O[], uniform int nx, uniform int ny, uniform int nz, uniform int k0, uniform int k1, uniform float s) {
  foreach (k = k0 ... k1, j = 0 ... ny, i = 0 ... nx) { int p = ((k*ny + j)*nx + i)*8; float u = V[p]*s, v = V[p+1]*s, w = V[p+2]*s; float mv = max(abs(u), max(abs(v), abs(w))); float o[CH];
    if (mv > 0.8f) { float m[CH]; lerp8(V, nx, ny, nz, i - 0.5f*u, j - 0.5f*v, k - 0.5f*w, m); u = m[0]*s; v = m[1]*s; w = m[2]*s; }
    lerp8(A, nx, ny, nz, i-u, j-v, k-w, o); for (uniform int q = 0; q < CH; q++) O[p+q] = o[q]; O[p+6] = 0; O[p+7] = 0; }
}
// second-order correction, kept inside the range of the cells it came from
export void correct(const uniform float A[], const uniform float H[], const uniform float B[], uniform float O[], uniform int nx, uniform int ny, uniform int nz, uniform int k0, uniform int k1, uniform float s) {
  foreach (k = k0 ... k1, j = 0 ... ny, i = 0 ... nx) { int p = ((k*ny + j)*nx + i)*8; float x = clamp(i - A[p]*s, 0.0f, nx - 1.001f), y = clamp(j - A[p+1]*s, 0.0f, ny - 1.001f), z = clamp(k - A[p+2]*s, 0.0f, nz - 1.001f); int e0 = (((int)z*ny + (int)y)*nx + (int)x)*8; uniform int dy = nx*8, dz = nx*ny*8;
    for (uniform int q = 0; q < CH; q++) { int e = e0 + q; float a = A[e], b = A[e+8], c = A[e+dy], d = A[e+dy+8], f = A[e+dz], g = A[e+dz+8], h = A[e+dz+dy], m = A[e+dz+dy+8]; float lo = min(min(min(a,b),min(c,d)),min(min(f,g),min(h,m))), hi = max(max(max(a,b),max(c,d)),max(max(f,g),max(h,m))); float r = H[p+q] + 0.5f*(A[p+q] - B[p+q]); O[p+q] = (r < lo || r > hi) ? H[p+q] : r; } }
}
inline uint32 hs(uint32 x) { x ^= x >> 16; x *= 0x7feb352d; x ^= x >> 15; x *= 0x846ca68b; x ^= x >> 16; return x; }
inline float hf(int i, int j, int k) { return ((int)(hs((uint32)i*0x8da6b343 ^ (uint32)j*0xd8163841 ^ (uint32)k*0xcb1ab31f) >> 8))*(2.0f/16777216.0f) - 1; }
static float vn(float x, float y, float z) { float fx = floor(x), fy = floor(y), fz = floor(z); int i = (int)fx, j = (int)fy, k = (int)fz; x -= fx; y -= fy; z -= fz; x = x*x*(3-2*x); y = y*y*(3-2*y); z = z*z*(3-2*z); float a = hf(i,j,k)*(1-x) + hf(i+1,j,k)*x, b = hf(i,j+1,k)*(1-x) + hf(i+1,j+1,k)*x, c = hf(i,j,k+1)*(1-x) + hf(i+1,j,k+1)*x, d = hf(i,j+1,k+1)*(1-x) + hf(i+1,j+1,k+1)*x; a = a*(1-y) + b*y; c = c*(1-y) + d*y; return a*(1-z) + c*z; }
struct Src { float x, y, z, r, t0, t1, fuel, temp, soot, vx, vy, vz, burst, noise; };
struct Par { float h, dt, t, burn, heat, soot, expand, cool, buoy, conf, damp, amb, drag, cx, cy, cz; };
// burning, cooling, lift, sources; writes the wanted divergence
export void react(uniform float A[], uniform float D[], uniform int nx, uniform int ny, uniform int nz, uniform int k0, uniform int k1, const uniform Par * uniform P, const uniform Src S[], uniform int ns) {
  uniform float dt = P->dt, h = P->h;
  foreach (k = k0 ... k1, j = 0 ... ny, i = 0 ... nx) { int p = ((k*ny + j)*nx + i)*8; float u = A[p], v = A[p+1], w = A[p+2], T = A[p+3], s = A[p+4], f = A[p+5]; float x = (i+0.5f)*h, y = (j+0.5f)*h, z = (k+0.5f)*h; float dv = 0;
    for (uniform int q = 0; q < ns; q++) { const uniform Src * uniform c = &S[q]; if (P->t < c->t0 || P->t > c->t1) continue; float dx = x-c->x, dy = y-c->y, dz = z-c->z; float r = sqrt(dx*dx+dy*dy+dz*dz)/c->r; if (r > 1.35f) continue; float n = vn(x*1.7f/c->r + c->t0*37, y*1.7f/c->r, z*1.7f/c->r + P->t*c->noise) + 0.55f*vn(x*3.9f/c->r, y*3.9f/c->r + c->t0*11, z*3.9f/c->r + P->t*c->noise*2); float n2 = vn(x*8.5f/c->r + 3, y*8.5f/c->r, z*8.5f/c->r + c->t0*29); float g = 1 - ss(0.55f, 1.0f, r - 0.34f*n - 0.16f*n2); if (g <= 0) continue; float a = g*min(dt*55.0f, 1.0f); f += (c->fuel*max(0.15f, 1 + 0.75f*n + 0.35f*n2) - f)*a*(c->fuel > f ? 1.0f : 0.0f); T = max(T, T + (c->temp - T)*a); s = max(s, s + (c->soot - s)*a); float ir = c->burst/max(r, 0.12f)*max(0.15f, 0.8f + 1.0f*n + 0.5f*n2); u += (c->vx + dx/c->r*ir - u)*a; v += (c->vy + dy/c->r*ir - v)*a; w += (c->vz + dz/c->r*ir - w)*a; }
    float air = sat(1.06f - 0.80f*f - 0.055f*s); float hot = ss(0.50f, 0.90f, T); float b = f*(1 - exp(-dt*P->burn*hot*air)); f -= b; T += b*P->heat*(0.55f + 0.45f*air); s += b*P->soot; dv += b*P->expand/dt; T = min(T, 2.30f); float e = T - P->amb; T -= dt*P->cool*e*(0.10f + 0.16f*T*T*T*sat(0.35f + s)); T = max(T, P->amb); w += dt*P->buoy*(1 - P->amb/T); float dm = 1 - dt*P->drag; u *= dm; v *= dm; w *= dm; s *= 1 - dt*P->damp;
    float act = ss(0.36f, 0.9f, T)*P->cx*dt; if (act > 0) { uniform float q = P->t*2.3f; uniform float a1 = 1/P->cy; float X = x*a1, Y = y*a1, Z = z*a1 - q; u += act*(vn(X, Y+17, Z) + 0.8f*vn(X*2.7f, Y*2.7f, Z*2.7f+31)); v += act*(vn(X+41, Y, Z) + 0.8f*vn(X*2.7f+5, Y*2.7f, Z*2.7f)); w += act*(vn(X, Y, Z+73) + 0.8f*vn(X*2.7f, Y*2.7f+9, Z*2.7f)); }
    if (f < 1e-4f) f = 0; if (s < 1e-4f) s = 0;
    A[p] = u; A[p+1] = v; A[p+2] = w; A[p+3] = T; A[p+4] = s; A[p+5] = f; D[(k*ny + j)*nx + i] = dv; }
}
export void curlmag(const uniform float A[], uniform float C[], uniform int nx, uniform int ny, uniform int nz, uniform int k0, uniform int k1) {
  uniform int X = 8, Y = nx*8, Z = nx*ny*8; foreach (k = k0 ... k1, j = 0 ... ny, i = 0 ... nx) { int c = (k*ny + j)*nx + i; if (i == 0 || j == 0 || k == 0 || i == nx-1 || j == ny-1 || k == nz-1) C[c] = 0; else { int p = c*8; float a = (A[p+Y+2]-A[p-Y+2]) - (A[p+Z+1]-A[p-Z+1]), b = (A[p+Z]-A[p-Z]) - (A[p+X+2]-A[p-X+2]), d = (A[p+X+1]-A[p-X+1]) - (A[p+Y]-A[p-Y]); C[c] = sqrt(a*a + b*b + d*d); } }
}
export void confine(uniform float A[], const uniform float B[], const uniform float C[], uniform int nx, uniform int ny, uniform int nz, uniform int k0, uniform int k1, uniform float e) {   // gives small whirls back their spin
  uniform int X = 8, Y = nx*8, Z = nx*ny*8, cy = nx, cz = nx*ny; foreach (k = max(k0,1) ... min(k1,nz-1), j = 1 ... ny-1, i = 1 ... nx-1) { int c = (k*ny + j)*nx + i; float gx = C[c+1]-C[c-1], gy = C[c+cy]-C[c-cy], gz = C[c+cz]-C[c-cz]; float l = rsqrt(gx*gx + gy*gy + gz*gz + 1e-6f)*e; gx *= l; gy *= l; gz *= l; int p = c*8; float a = (B[p+Y+2]-B[p-Y+2]) - (B[p+Z+1]-B[p-Z+1]), b = (B[p+Z]-B[p-Z]) - (B[p+X+2]-B[p-X+2]), d = (B[p+X+1]-B[p-X+1]) - (B[p+Y]-B[p-Y]); A[p] += gy*d - gz*b; A[p+1] += gz*a - gx*d; A[p+2] += gx*b - gy*a; }
}
export void divergence(uniform float A[], uniform float D[], uniform int nx, uniform int ny, uniform int nz, uniform int k0, uniform int k1, uniform float h) {      // D: wanted minus present, times h*h ; ground is solid, the rest open
  uniform int X = 8, Y = nx*8, Z = nx*ny*8; foreach (k = k0 ... k1, j = 0 ... ny, i = 0 ... nx) { int c = (k*ny + j)*nx + i; int p = c*8; float a = A[i < nx-1 ? p+X : p] - A[i > 0 ? p-X : p], b = A[(j < ny-1 ? p+Y : p)+1] - A[(j > 0 ? p-Y : p)+1]; float w1 = A[(k < nz-1 ? p+Z : p)+2], w0 = k > 0 ? A[p-Z+2] : -A[p+2]; D[c] = (0.5f*(a + b + w1 - w0)/h - D[c])*h*h; }
}
// red-black smoothing of the pressure; outside is 0, the ground lets nothing through
export void smooth(uniform float P[], const uniform float D[], uniform int nx, uniform int ny, uniform int nz, uniform int k0, uniform int k1, uniform int col, uniform float om) {
  uniform int Y = nx, Z = nx*ny; for (uniform int k = k0; k < k1; k++) for (uniform int j = 0; j < ny; j++) { uniform int r = (k*ny + j)*nx, st = (k + j + col) & 1; foreach (q = 0 ... (nx - st + 1)/2) { int i = 2*q + st; int c = r + i; float s = 0, d = 6; s += i > 0 ? P[c-1] : -P[c]; s += i < nx-1 ? P[c+1] : -P[c]; s += j > 0 ? P[c-Y] : -P[c]; s += j < ny-1 ? P[c+Y] : -P[c]; if (k > 0) s += P[c-Z]; else d -= 1; s += k < nz-1 ? P[c+Z] : -P[c]; P[c] += om*((s - D[c])/d - P[c]); } }
}
export void restrict(const uniform float P[], const uniform float D[], uniform float E[], uniform int nx, uniform int ny, uniform int nz, uniform int k0, uniform int k1) {   // residual to the next coarser grid
  uniform int Y = nx, Z = nx*ny, mx = nx/2, my = ny/2; foreach (k = k0 ... k1, j = 0 ... my, i = 0 ... mx) { float t = 0; for (uniform int a = 0; a < 8; a++) { int x = 2*i + (a&1), y = 2*j + ((a>>1)&1), z = 2*k + (a>>2); int c = (z*ny + y)*nx + x; float p = P[c]; float s = (x > 0 ? P[c-1] : -p) + (x < nx-1 ? P[c+1] : -p) + (y > 0 ? P[c-Y] : -p) + (y < ny-1 ? P[c+Y] : -p) + (z < nz-1 ? P[c+Z] : -p) - 6*p; s += z > 0 ? P[c-Z] : p; t += D[c] - s; } E[(k*my + j)*mx + i] = t*0.5f; }
}
export void prolong(uniform float P[], const uniform float E[], uniform int nx, uniform int ny, uniform int nz, uniform int k0, uniform int k1) {
  uniform int mx = nx/2, my = ny/2, mz = nz/2; foreach (k = k0 ... k1, j = 0 ... ny, i = 0 ... nx) { int a = i>>1, b = j>>1, c = k>>1; int a2 = clamp(a + ((i&1) ? 1 : -1), 0, mx-1), b2 = clamp(b + ((j&1) ? 1 : -1), 0, my-1), c2 = clamp(c + ((k&1) ? 1 : -1), 0, mz-1); float e = 0; e += 0.4219f*E[(c*my+b)*mx+a] + 0.1406f*(E[(c*my+b)*mx+a2] + E[(c*my+b2)*mx+a] + E[(c2*my+b)*mx+a]) + 0.0469f*(E[(c*my+b2)*mx+a2] + E[(c2*my+b)*mx+a2] + E[(c2*my+b2)*mx+a]) + 0.0156f*E[(c2*my+b2)*mx+a2]; P[(k*ny+j)*nx+i] += e; }
}
export void gradient(uniform float A[], const uniform float P[], uniform int nx, uniform int ny, uniform int nz, uniform int k0, uniform int k1, uniform float h) {
  uniform int Y = nx, Z = nx*ny; foreach (k = k0 ... k1, j = 0 ... ny, i = 0 ... nx) { int c = (k*ny + j)*nx + i; int p = c*8; float q = P[c]; A[p] -= 0.5f/h*((i < nx-1 ? P[c+1] : -q) - (i > 0 ? P[c-1] : -q)); A[p+1] -= 0.5f/h*((j < ny-1 ? P[c+Y] : -q) - (j > 0 ? P[c-Y] : -q)); A[p+2] -= 0.5f/h*((k < nz-1 ? P[c+Z] : -q) - (k > 0 ? P[c-Z] : q)); }
}
// a touch of smoothing against the chequered pattern that central differences cannot see
export void soften(uniform float A[], const uniform float B[], uniform int nx, uniform int ny, uniform int nz, uniform int k0, uniform int k1, uniform float a, uniform float b) {
  uniform int X = 8, Y = nx*8, Z = nx*ny*8; foreach (k = k0 ... k1, j = 0 ... ny, i = 0 ... nx) { int p = ((k*ny + j)*nx + i)*8; int xm = i > 0 ? p-X : p, xp = i < nx-1 ? p+X : p, ym = j > 0 ? p-Y : p, yp = j < ny-1 ? p+Y : p, zm = k > 0 ? p-Z : p, zp = k < nz-1 ? p+Z : p;
    for (uniform int q = 0; q < CH; q++) { uniform float w = q < 3 ? a : b; float c = B[p+q]; float m = B[xm+q] + B[xp+q] + B[ym+q] + B[yp+q] + B[zm+q] + B[zp+q]; if (q == 2 && k == 0) m += -2*c; A[p+q] = c + w*(m*(1/6.0f) - c); } }
}
// ------------------------------------------------------------------ the picture
struct View { float cam[12]; float tx, ty, h, ox, oy, oz, ax[3], ay[3]; float kap, alb, gain, seed; float amb[3], dir[3], sun[3]; int32 W, H, nx, ny, nz, m; };       // ax, ay: the grid's own axes on the map
inline float tri1(const uniform uint8 * uniform V, uniform int nx, uniform int ny, uniform int nz, float x, float y, float z, uniform int o) {
  x = clamp(x, 0.0f, nx - 1.001f); y = clamp(y, 0.0f, ny - 1.001f); z = clamp(z, 0.0f, nz - 1.001f); int i = (int)x, j = (int)y, k = (int)z; float a = x-i, b = y-j, c = z-k; int p = ((k*ny + j)*nx + i)*2 + o; uniform int dy = nx*2, dz = nx*ny*2;
  float q = (float)(int)V[p]*(1-a) + (float)(int)V[p+2]*a, r = (float)(int)V[p+dy]*(1-a) + (float)(int)V[p+dy+2]*a, s = (float)(int)V[p+dz]*(1-a) + (float)(int)V[p+dz+2]*a, t = (float)(int)V[p+dz+dy]*(1-a) + (float)(int)V[p+dz+dy+2]*a; q = q*(1-b) + r*b; s = s*(1-b) + t*b; return q*(1-c) + s*c;
}
inline void light(const uniform float * uniform L, uniform int nx, uniform int ny, uniform int nz, float x, float y, float z, float &a, float &r, float &g, float &b) {
  x = clamp(x - 0.5f, 0.0f, nx - 1.001f); y = clamp(y - 0.5f, 0.0f, ny - 1.001f); z = clamp(z - 0.5f, 0.0f, nz - 1.001f); int i = (int)x, j = (int)y, k = (int)z; float u = x-i, v = y-j, w = z-k; int p = ((k*ny + j)*nx + i)*4; uniform int dy = nx*4, dz = nx*ny*4; float w0 = (1-u)*(1-v)*(1-w), w1 = u*(1-v)*(1-w), w2 = (1-u)*v*(1-w), w3 = u*v*(1-w), w4 = (1-u)*(1-v)*w, w5 = u*(1-v)*w, w6 = (1-u)*v*w, w7 = u*v*w;
  a = L[p]*w0 + L[p+4]*w1 + L[p+dy]*w2 + L[p+dy+4]*w3 + L[p+dz]*w4 + L[p+dz+4]*w5 + L[p+dz+dy]*w6 + L[p+dz+dy+4]*w7; p++; r = L[p]*w0 + L[p+4]*w1 + L[p+dy]*w2 + L[p+dy+4]*w3 + L[p+dz]*w4 + L[p+dz+4]*w5 + L[p+dz+dy]*w6 + L[p+dz+dy+4]*w7; p++; g = L[p]*w0 + L[p+4]*w1 + L[p+dy]*w2 + L[p+dy+4]*w3 + L[p+dz]*w4 + L[p+dz+4]*w5 + L[p+dz+dy]*w6 + L[p+dz+dy+4]*w7; p++; b = L[p]*w0 + L[p+4]*w1 + L[p+dy]*w2 + L[p+dy+4]*w3 + L[p+dz]*w4 + L[p+dz+4]*w5 + L[p+dz+dy]*w6 + L[p+dz+dy+4]*w7;
}
export void picture(const uniform View * uniform G, const uniform uint8 V[], const uniform float L[], const uniform float BB[], const uniform float depth[], uniform float img[], uniform int y0, uniform int y1) {
  const uniform float * uniform c = G->cam; uniform float ih = 1/G->h; uniform int nx = G->nx, ny = G->ny, nz = G->nz, m = G->m; uniform float ox = c[0]-G->ox, oy = c[1]-G->oy; uniform float gx = (ox*G->ax[0] + oy*G->ax[1])*ih + nx*0.5f, gy = (ox*G->ay[0] + oy*G->ay[1])*ih + ny*0.5f, gz = (c[2]-G->oz)*ih;
  foreach (y = y0 ... y1, x = 0 ... G->W) {
    float sx = (2*(x+0.5f)/G->W - 1)*G->tx, sy = (1 - 2*(y+0.5f)/G->H)*G->ty; float dx = c[3]*sx + c[6]*sy + c[9], dy = c[4]*sx + c[7]*sy + c[10], dz = c[5]*sx + c[8]*sy + c[11]; float l = sqrt(dx*dx + dy*dy + dz*dz); float tm = depth[y*G->W + x]*l*ih; dx /= l; dy /= l; dz /= l; float vx = dx*G->ax[0] + dy*G->ax[1], vy = dx*G->ay[0] + dy*G->ay[1], vz = dz;
    float ix = 1/(abs(vx) < 1e-6f ? 1e-6f : vx), iy = 1/(abs(vy) < 1e-6f ? 1e-6f : vy), iz = 1/(abs(vz) < 1e-6f ? 1e-6f : vz); float a0 = -gx*ix, a1 = (nx-gx)*ix, b0 = -gy*iy, b1 = (ny-gy)*iy, c0 = -gz*iz, c1 = (nz-gz)*iz; float ta = max(max(min(a0,a1), min(b0,b1)), max(min(c0,c1), 0.0f)), tb = min(min(max(a0,a1), max(b0,b1)), min(max(c0,c1), tm)); if (tb <= ta) continue;
    float f = 0.06711056f*x + 0.00583715f*y + G->seed; f = f - floor(f); f = 52.9829189f*f; float jit = f - floor(f); float Tr = 1, R = 0, Gg = 0, B = 0; float st = 0.75f; float cs = dx*G->dir[0] + dy*G->dir[1] + dz*G->dir[2]; float c2 = max(cs, 0.0f); c2 = c2*c2; float ph = 0.45f + 2.0f*c2*c2*c2;
    for (float t = ta + jit*st; t < tb && Tr > 0.004f; t += st) { float px = gx + vx*t - 0.5f, py = gy + vy*t - 0.5f, pz = gz + vz*t - 0.5f; float s = tri1(V, nx, ny, nz, px, py, pz, 1); if (s < 0.7f) { if (s < 0.05f) t += st*0.8f; continue; } s = s*s*(1.0f/(255*255))*6.0f; { float e = min(min(px + 0.5f, nx - px), min(py + 0.5f, ny - py))*G->h*(1/2.2f); if (e < 1) s *= ss(0.0f, 1.0f, e); } float T = tri1(V, nx, ny, nz, px, py, pz, 0); float ext = s*G->kap*G->h; float a = 1 - exp(-ext*st); int q = min((int)(T*4), 1022); float fq = T*4 - q; float e0 = BB[q*3]*(1-fq) + BB[q*3+3]*fq, e1 = BB[q*3+1]*(1-fq) + BB[q*3+4]*fq, e2 = BB[q*3+2]*(1-fq) + BB[q*3+5]*fq; float la, lr, lg, lb; light(L, nx/m, ny/m, nz/m, (px+0.5f)/m, (py+0.5f)/m, (pz+0.5f)/m, la, lr, lg, lb);
      float k = Tr*a, al = G->alb; R += k*(e0*G->gain*(1-al) + al*(la*(G->amb[0] + G->sun[0]*ph) + lr)); Gg += k*(e1*G->gain*(1-al) + al*(la*(G->amb[1] + G->sun[1]*ph) + lg)); B += k*(e2*G->gain*(1-al) + al*(la*(G->amb[2] + G->sun[2]*ph) + lb)); Tr *= 1-a; }
    int i = (y*G->W + x)*3; img[i] = img[i]*Tr + R; img[i+1] = img[i+1]*Tr + Gg; img[i+2] = img[i+2]*Tr + B;
  }
}
