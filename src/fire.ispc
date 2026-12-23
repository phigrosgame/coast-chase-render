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
    float air = sat(1.06f - 0.80f*f - 0.055f*s); float hot = ss(0.50f, 0.90f, T); float b = f*(1 - exp(-dt*P->burn*hot*air)); f -= b; T += b*P->heat*(0.55f + 0.45f*air); s += b*P->soot; dv += b*P->expand/dt; T = min(T, P->cz); float e = T - P->amb; T -= dt*P->cool*e*(0.10f + 0.16f*T*T*T*sat(0.35f + s)); T = max(T, P->amb); w += dt*P->buoy*(1 - P->amb/T); float dm = 1 - dt*P->drag; u *= dm; v *= dm; w *= dm; s *= 1 - dt*P->damp;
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
// takes out the chequered pattern that central differences cannot see (fourth-order, so that eddies of a few cells survive)
export void soften(uniform float A[], const uniform float B[], uniform int nx, uniform int ny, uniform int nz, uniform int k0, uniform int k1, uniform float a, uniform float b) {
  uniform int X = 8, Y = nx*8, Z = nx*ny*8; foreach (k = k0 ... k1, j = 0 ... ny, i = 0 ... nx) { int p = ((k*ny + j)*nx + i)*8; int x1 = i > 0 ? p-X : p, x2 = i < nx-1 ? p+X : p, y1 = j > 0 ? p-Y : p, y2 = j < ny-1 ? p+Y : p, z1 = k > 0 ? p-Z : p, z2 = k < nz-1 ? p+Z : p; int x0 = i > 1 ? p-2*X : x1, x3 = i < nx-2 ? p+2*X : x2, y0 = j > 1 ? p-2*Y : y1, y3 = j < ny-2 ? p+2*Y : y2, z0 = k > 1 ? p-2*Z : z1, z3 = k < nz-2 ? p+2*Z : z2;
    for (uniform int q = 0; q < CH; q++) { uniform float w = (q < 3 ? a : b)*(1/16.0f); float c = B[p+q]; float n = B[x1+q] + B[x2+q] + B[y1+q] + B[y2+q] + B[z2+q], f = B[x0+q] + B[x3+q] + B[y0+q] + B[y3+q] + B[z3+q]; float g = B[z1+q], h = B[z0+q]; if (q == 2 && k == 0) { g = -c; h = -B[z2+q]; } A[p+q] = c + w*(4*(n + g) - (f + h) - 18*c); } }
}
// ------------------------------------------------------------------ the picture
struct View { float cam[12]; float tx, ty, h, ox, oy, oz, ax[3], ay[3]; float kap, alb, gain, seed; float amb[3], dir[3], sun[3]; int32 W, H, nx, ny, nz, m; float amp, wob, tmod; float p1[6], p2[6], w1[6], s1[18], s2[18]; };       // ax, ay: the grid's own axes on the map
inline void tri2(const uniform uint8 * uniform V, uniform int nx, uniform int ny, uniform int nz, float x, float y, float z, float &T, float &S) {
  x = clamp(x, 0.0f, nx - 1.001f); y = clamp(y, 0.0f, ny - 1.001f); z = clamp(z, 0.0f, nz - 1.001f); int i = (int)x, j = (int)y, k = (int)z; float a = x-i, b = y-j, c = z-k; int p = ((k*ny + j)*nx + i)*2; uniform int dy = nx*2, dz = nx*ny*2; float w0 = (1-a)*(1-b)*(1-c), w1 = a*(1-b)*(1-c), w2 = (1-a)*b*(1-c), w3 = a*b*(1-c), w4 = (1-a)*(1-b)*c, w5 = a*(1-b)*c, w6 = (1-a)*b*c, w7 = a*b*c;
  T = V[p]*w0 + V[p+2]*w1 + V[p+dy]*w2 + V[p+dy+2]*w3 + V[p+dz]*w4 + V[p+dz+2]*w5 + V[p+dz+dy]*w6 + V[p+dz+dy+2]*w7; p++; S = V[p]*w0 + V[p+2]*w1 + V[p+dy]*w2 + V[p+dy+2]*w3 + V[p+dz]*w4 + V[p+dz+2]*w5 + V[p+dz+dy]*w6 + V[p+dz+dy+2]*w7;
}
inline void light(const uniform float * uniform L, uniform int nx, uniform int ny, uniform int nz, float x, float y, float z, float o[7]) {      // coarse grid: sky, glow (3), velocity (3), anything near?
  x = clamp(x - 0.5f, 0.0f, nx - 1.001f); y = clamp(y - 0.5f, 0.0f, ny - 1.001f); z = clamp(z - 0.5f, 0.0f, nz - 1.001f); int i = (int)x, j = (int)y, k = (int)z; float u = x-i, v = y-j, w = z-k; int p = ((k*ny + j)*nx + i)*8; uniform int dy = nx*8, dz = nx*ny*8; float w0 = (1-u)*(1-v)*(1-w), w1 = u*(1-v)*(1-w), w2 = (1-u)*v*(1-w), w3 = u*v*(1-w), w4 = (1-u)*(1-v)*w, w5 = u*(1-v)*w, w6 = (1-u)*v*w, w7 = u*v*w;
  for (uniform int q = 0; q < 7; q++) { int e = p + q; o[q] = L[e]*w0 + L[e+8]*w1 + L[e+dy]*w2 + L[e+dy+8]*w3 + L[e+dz]*w4 + L[e+dz+8]*w5 + L[e+dz+dy]*w6 + L[e+dz+dy+8]*w7; }
}
inline void vn3(float x, float y, float z, float &a, float &b, float &c) {
  float fx = floor(x), fy = floor(y), fz = floor(z); int i = (int)fx, j = (int)fy, k = (int)fz; x -= fx; y -= fy; z -= fz; x = x*x*(3-2*x); y = y*y*(3-2*y); z = z*z*(3-2*z); float s0 = 0, s1 = 0, s2 = 0;
  for (uniform int q = 0; q < 8; q++) { uniform int qx = q & 1, qy = (q >> 1) & 1, qz = q >> 2; uint32 h = hs((uint32)(i+qx)*0x8da6b343 ^ (uint32)(j+qy)*0xd8163841 ^ (uint32)(k+qz)*0xcb1ab31f); float w = (qx ? x : 1-x)*(qy ? y : 1-y)*(qz ? z : 1-z); s0 += w*(float)((int)(h & 1023)); s1 += w*(float)((int)((h >> 10) & 1023)); s2 += w*(float)((int)((h >> 20) & 1023)); }
  a = s0*(2/1023.0f) - 1; b = s1*(2/1023.0f) - 1; c = s2*(2/1023.0f) - 1;
}
#define OCT 5
static const uniform float LAM[6] = {1.15f, 0.52f, 0.235f, 0.107f, 0.05f, 3.3f}, TW[OCT] = {0.85f, 1.0f, 0.95f, 0.75f, 0.5f};
static const uniform float ROT[45] = {-0.69724f, -0.70550f, 0.12694f, 0.19397f, -0.35616f, -0.91407f, 0.69009f, -0.61271f, 0.38518f, -0.98966f, 0.00579f, 0.14329f, 0.08377f, -0.78763f, 0.61042f, 0.11639f, 0.61612f, 0.77901f, -0.52404f, 0.48842f, 0.69773f, -0.84580f, -0.39467f, -0.35897f, 0.10004f, -0.77826f, 0.61993f, -0.24661f, 0.86366f, -0.43963f, -0.81081f, 0.06460f, 0.58174f, 0.53082f, 0.49992f, 0.68433f, -0.85348f, 0.22806f, 0.46858f, -0.50355f, -0.12932f, -0.85423f, -0.13422f, -0.96502f, 0.22521f};
// F: glow (3) and what is left of the light from behind
export void picture(const uniform View * uniform G, const uniform uint8 V[], const uniform float L[], const uniform float BB[], const uniform float depth[], uniform float F[], uniform int y0, uniform int y1) {
  const uniform float * uniform c = G->cam; uniform float H = G->h, ih = 1/G->h; uniform int nx = G->nx, ny = G->ny, nz = G->nz, m = G->m; uniform int mx = nx/m, my = ny/m, mz = nz/m; uniform float im = 1.0f/m, foot = 2*G->tx/G->W; uniform float ox = c[0]-G->ox, oy = c[1]-G->oy; uniform float gx = (ox*G->ax[0] + oy*G->ax[1])*ih + nx*0.5f, gy = (ox*G->ay[0] + oy*G->ay[1])*ih + ny*0.5f, gz = (c[2]-G->oz)*ih;
  foreach (y = y0 ... y1, x = 0 ... G->W) {
    float sx = (2*(x+0.5f)/G->W - 1)*G->tx, sy = (1 - 2*(y+0.5f)/G->H)*G->ty; float dx = c[3]*sx + c[6]*sy + c[9], dy = c[4]*sx + c[7]*sy + c[10], dz = c[5]*sx + c[8]*sy + c[11]; float l = sqrt(dx*dx + dy*dy + dz*dz); float tm = depth[y*G->W + x]*l*ih; dx /= l; dy /= l; dz /= l; float vx = dx*G->ax[0] + dy*G->ax[1], vy = dx*G->ay[0] + dy*G->ay[1], vz = dz;
    float ix = 1/(abs(vx) < 1e-6f ? 1e-6f : vx), iy = 1/(abs(vy) < 1e-6f ? 1e-6f : vy), iz = 1/(abs(vz) < 1e-6f ? 1e-6f : vz); float a0 = -gx*ix, a1 = (nx-gx)*ix, b0 = -gy*iy, b1 = (ny-gy)*iy, c0 = -gz*iz, c1 = (nz-gz)*iz; float ta = max(max(min(a0,a1), min(b0,b1)), max(min(c0,c1), 0.0f)), tb = min(min(max(a0,a1), max(b0,b1)), min(max(c0,c1), tm)); if (tb <= ta) continue;
    float f = 0.06711056f*x + 0.00583715f*y + G->seed; f = f - floor(f); f = 52.9829189f*f; float jit = f - floor(f); float Tr = 1, R = 0, Gg = 0, B = 0; uniform float st = 0.5f; float cs = dx*G->dir[0] + dy*G->dir[1] + dz*G->dir[2]; float c2 = max(cs, 0.0f); c2 = c2*c2; float ph = 0.45f + 2.0f*c2*c2*c2;
    for (float t = ta + jit*st; t < tb && Tr > 0.004f; t += st) {
      float px = gx + vx*t, py = gy + vy*t, pz = gz + vz*t; int cp = ((clamp((int)(pz*im), 0, mz-1)*my + clamp((int)(py*im), 0, my-1))*mx + clamp((int)(px*im), 0, mx-1))*8; if (L[cp+7] <= 0) { t += m*0.7f; continue; }
      float q[7]; light(L, mx, my, mz, px*im, py*im, pz*im, q); float X = px*H, Y = py*H, Z = pz*H, dl = 0, tn = 0, ux = 0, uy = 0, uz = 0; float vl = rsqrt(q[4]*q[4] + q[5]*q[5] + q[6]*q[6] + 0.3f); float fp = foot*t*H;
      for (uniform int o = 0; o < OCT; o++) { float vis = ss(1.8f, 5.0f, LAM[o]/fp); if (vis <= 0) break; uniform float fr = 1/LAM[o], w1 = G->w1[o], w2 = 1 - G->w1[o], p1 = G->p1[o], p2 = G->p2[o]; const uniform float * uniform s1 = &G->s1[o*3]; const uniform float * uniform s2 = &G->s2[o*3]; float a, b, d, e, g, r; float X1 = (X - q[4]*p1 + s1[0])*fr, Y1 = (Y - q[5]*p1 + s1[1])*fr, Z1 = (Z - q[6]*p1 + s1[2])*fr, X2 = (X - q[4]*p2 + s2[0])*fr, Y2 = (Y - q[5]*p2 + s2[1])*fr, Z2 = (Z - q[6]*p2 + s2[2])*fr; const uniform float * uniform M = &ROT[o*9];
        vn3(M[0]*X1 + M[1]*Y1 + M[2]*Z1, M[3]*X1 + M[4]*Y1 + M[5]*Z1, M[6]*X1 + M[7]*Y1 + M[8]*Z1, a, b, d); vn3(M[0]*X2 + M[1]*Y2 + M[2]*Z2, M[3]*X2 + M[4]*Y2 + M[5]*Z2, M[6]*X2 + M[7]*Y2 + M[8]*Z2, e, g, r); float n = (abs(a) - 0.27f)*w1 + (abs(e) - 0.27f)*w2; dl += n*LAM[o]*vis; tn += n*TW[o]*vis; uniform float wl = LAM[o]; ux += (b*w1 + g*w2)*wl*vis; uy += (d*w1 + r*w2)*wl*vis; uz += ((b-d)*w1 + (g-r)*w2)*0.7f*wl*vis; }
      dl *= -G->amp*vl; float qx = px - 0.5f + (q[4]*dl + ux*G->wob)*ih, qy = py - 0.5f + (q[5]*dl + uy*G->wob)*ih, qz = pz - 0.5f + (q[6]*dl + uz*G->wob)*ih; float T, s; tri2(V, nx, ny, nz, qx, qy, qz, T, s); if (s < 0.7f) continue;
      s = s*s*(1.0f/(255*255))*6.0f; s *= 1 - 0.55f*sat(tn*1.2f) + 0.4f*sat(-tn*1.6f); { float e = min(min(min(px, nx - px), min(py, ny - py)), nz - pz)*H; if (e < 7) {      // the end of the grid must not show: the smoke frays out in large wisps
          float a, b, d, g, r, u; vn3((X - q[4]*G->p1[5] + G->s1[15])*(1/3.3f), (Y - q[5]*G->p1[5] + G->s1[16])*(1/3.3f), (Z - q[6]*G->p1[5] + G->s1[17])*(1/3.3f), a, b, d); vn3((X - q[4]*G->p2[5] + G->s2[15])*(1/3.3f), (Y - q[5]*G->p2[5] + G->s2[16])*(1/3.3f), (Z - q[6]*G->p2[5] + G->s2[17])*(1/3.3f), g, r, u); float v = a*G->w1[5] + g*(1 - G->w1[5]); s *= ss(0.4f, 4.6f, e - 1.0f + 2.6f*v + 1.0f*tn); } float zg = Z + G->oz; s *= 0.35f + 0.65f*ss(0.0f, 0.7f, zg + 0.5f*tn); }
      T *= 1 + G->tmod*tn; float ext = s*G->kap*H; float a = 1 - exp(-ext*st); int qi = clamp((int)(T*4), 0, 1022); float fq = clamp(T*4 - qi, 0.0f, 1.0f); float e0 = BB[qi*3]*(1-fq) + BB[qi*3+3]*fq, e1 = BB[qi*3+1]*(1-fq) + BB[qi*3+4]*fq, e2 = BB[qi*3+2]*(1-fq) + BB[qi*3+5]*fq;
      float k = Tr*a, al = G->alb, la = q[0]; R += k*(e0*G->gain*(1-al) + al*(la*(G->amb[0] + G->sun[0]*ph) + q[1])); Gg += k*(e1*G->gain*(1-al) + al*(la*(G->amb[1] + G->sun[1]*ph) + q[2])); B += k*(e2*G->gain*(1-al) + al*(la*(G->amb[2] + G->sun[2]*ph) + q[3])); Tr *= 1-a; }
    int i = (y*G->W + x)*4; F[i] = R; F[i+1] = Gg; F[i+2] = B; F[i+3] = Tr;
  }
}
