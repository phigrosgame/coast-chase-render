// air: height haze, tyre spray and lamp beams, marched along every view ray over a finished picture
#undef PI
#define PI 3.14159265f
#define NS 128
struct Car { float x, y, z, yaw, amt, seed, adv, kap; };                     // position on the road, heading, how much spray
struct Lamp { float p[3], d[3], c[3], w; };
struct Air { int32 W, H, nc, nl; float cam[12]; float tx, ty; float haze, hh, seed, far; float amb[3]; float sun[3]; float eta, beam, hz[3]; };
inline float sat(float x) { return clamp(x, 0.0f, 1.0f); }
inline float ss(float a, float b, float x) { x = sat((x-a)/(b-a)); return x*x*(3-2*x); }
inline float noise(const uniform float * uniform N, float x, float y, float z) {
  x = x*NS; y = y*NS; z = z*NS; float fx = floor(x), fy = floor(y), fz = floor(z); int i = (int)fx, j = (int)fy, k = (int)fz; float a = x-fx, b = y-fy, c = z-fz; int i0 = i & (NS-1), i1 = (i+1) & (NS-1), j0 = (j & (NS-1))*NS, j1 = ((j+1) & (NS-1))*NS, k0 = (k & (NS-1))*NS*NS, k1 = ((k+1) & (NS-1))*NS*NS;
  float p = N[k0+j0+i0]*(1-a) + N[k0+j0+i1]*a, q = N[k0+j1+i0]*(1-a) + N[k0+j1+i1]*a, r = N[k1+j0+i0]*(1-a) + N[k1+j0+i1]*a, s = N[k1+j1+i0]*(1-a) + N[k1+j1+i1]*a; p = p*(1-b) + q*b; r = r*(1-b) + s*b; return p*(1-c) + r*c;
}
inline void env(const uniform float * uniform E, float x, float y, float z, float &r, float &g, float &b) {   // softened sky, 64 x 32
  float u = (atan2(x, y)*(0.5f/PI) + 0.5f)*64 - 0.5f, v = acos(clamp(z, -1.0f, 1.0f))*(1.0f/PI)*32 - 0.5f; int i = (int)floor(u), j = clamp((int)floor(v), 0, 30); float a = u - i, c = clamp(v - j, 0.0f, 1.0f); int i0 = (i & 63)*3, i1 = ((i+1) & 63)*3; int o = j*192; int q = o + 192; float w0 = (1-a)*(1-c), w1 = a*(1-c), w2 = (1-a)*c, w3 = a*c;
  r = E[o+i0]*w0 + E[o+i1]*w1 + E[q+i0]*w2 + E[q+i1]*w3; g = E[o+i0+1]*w0 + E[o+i1+1]*w1 + E[q+i0+1]*w2 + E[q+i1+1]*w3; b = E[o+i0+2]*w0 + E[o+i1+2]*w1 + E[q+i0+2]*w2 + E[q+i1+2]*w3;
}
inline float fract_(int x, int y, uniform float s) { float f = 0.06711056f*x + 0.00583715f*y + s; f = f - floor(f); f = 52.9829189f*f; return f - floor(f); }
inline float g2(float x, float s) { x = x/s; return exp(-min(0.5f*x*x, 60.0f)); }
// optical density of the spray behind one car; x across, y backwards from the middle of the car, z up
static float plume(float x, float y, float z) {
  if (z < 0) return 0; float r = 0, ax = abs(x); float d = y - 1.36f;
  if (d > 0.0f) { float xc = 0.83f + 0.040f*d, zc = 0.10f + 0.24f*(1-exp(-d*0.8f)) + 0.045f*d, sx = 0.15f + 0.085f*d, sz = 0.10f + 0.080f*d; float a = ss(0.05f, 0.9f, d)*exp(-d*0.085f)/(0.05f + sx*sz)*0.18f; r += a*(g2(ax-xc, sx) + g2(ax+xc, sx))*g2(z-zc, sz);
    float e = d - 0.9f; if (e > 0) { float s1 = 0.70f + 0.07f*e, s2 = 0.30f + 0.075f*e; r += 0.75f*ss(0.0f, 2.0f, e)*exp(-e*0.05f)/(0.6f + s1*s2)*0.45f*g2(x, s1)*g2(z - 0.40f - 0.05f*e, s2); } }
  float f = y + 1.39f; if (f > 0.15f) { float xc = 1.07f + 0.075f*f, zc = 0.12f + 0.045f*f, sx = 0.07f + 0.055f*f, sz = 0.10f + 0.055f*f; r += ss(0.15f, 0.9f, f)*exp(-f*0.16f)/(0.03f + sx*sz)*0.030f*g2(ax-xc, sx)*g2(z-zc, sz)*ss(0.86f, 1.02f, ax); }
  return r;
}
export void march(const uniform Air * uniform A, uniform int y0, uniform int y1, const uniform float depth[], uniform float img[], const uniform float E[], const uniform float Et[], const uniform float N[], const uniform Car cars[], const uniform Lamp lamps[], uniform float outT[], uniform float outL[], uniform int n) {
  const uniform float * uniform c = A->cam;
  foreach (y = y0 ... y1, x = 0 ... A->W) {
    float sx = (2*(x+0.5f)/A->W - 1)*A->tx, sy = (1 - 2*(y+0.5f)/A->H)*A->ty; float dx = c[3]*sx + c[6]*sy + c[9], dy = c[4]*sx + c[7]*sy + c[10], dz = c[5]*sx + c[8]*sy + c[11]; float l = sqrt(dx*dx + dy*dy + dz*dz); float zz = depth[y*A->W + x]; float tm = min(zz*l, A->far); dx /= l; dy /= l; dz /= l;
    float er, eg, eb; env(Et, dx, dy, max(dz, 0.02f), er, eg, eb); float fr_, fg, fb; env(E, dx, dy, max(dz, 0.05f), fr_, fg, fb);
    float jit = fract_(x, y, A->seed); float Tr = 1, Lr = 0, Lg = 0, Lb = 0;
    // nearest and farthest places where spray can be
    float ta = 1e9f, tb = -1; for (uniform int k = 0; k < A->nc; k++) { if (cars[k].amt <= 0) continue; uniform float cs = cos(cars[k].yaw), sn = sin(cars[k].yaw); uniform float ex = c[0]-cars[k].x, ey = c[1]-cars[k].y; uniform float ox = ex*cs + ey*sn, oy = -ex*sn + ey*cs, oz = c[2]-cars[k].z; float ddx = dx*cs + dy*sn, ddy = -dx*sn + dy*cs; uniform float cu = 0.5f*cars[k].kap*46*46; uniform float yy0 = -1.6f, yy1 = 46, xx0 = min(0.0f, cu) - 5.5f, xx1 = max(0.0f, cu) + 5.5f; float ix = 1/(abs(ddx) < 1e-5f ? 1e-5f : ddx), iy = 1/(abs(ddy) < 1e-5f ? 1e-5f : ddy), iz = 1/(abs(dz) < 1e-5f ? 1e-5f : dz); float a0 = (xx0-ox)*ix, a1 = (xx1-ox)*ix, b0 = (yy0-oy)*iy, b1 = (yy1-oy)*iy, g0 = (0.0f-oz)*iz, g1 = (5.5f-oz)*iz; float t0 = max(max(min(a0,a1), min(b0,b1)), max(min(g0,g1), 0.0f)), t1 = min(min(max(a0,a1), max(b0,b1)), max(g0,g1)); if (t1 > t0) { ta = min(ta, t0); tb = max(tb, t1); } }
    tb = min(tb, tm);
    if (tb > ta) {
      float q = pow((tb + 1.0f)/(ta + 1.0f), 1.0f/n); float t = ta; float w = ta + 1.0f;
      for (uniform int s = 0; s < n; s++) {
        float w2 = w*q; float dt = w2 - w; float tt = w + dt*jit - 1.0f; w = w2; if (tt > tb || Tr < 0.01f) continue; float px = c[0] + dx*tt, py = c[1] + dy*tt, pz = c[2] + dz*tt; float den = 0;
        for (uniform int k = 0; k < A->nc; k++) { uniform float cs = cos(cars[k].yaw), sn = sin(cars[k].yaw); float ux = px - cars[k].x, uy = py - cars[k].y; float qx = ux*cs + uy*sn, qy = -ux*sn + uy*cs; { float q0 = max(qy, 0.0f); qx -= 0.5f*cars[k].kap*q0*q0; } float pl = plume(qx, qy, pz - cars[k].z)*cars[k].amt; if (pl > 0.0015f) { uniform float o = cars[k].seed; float yy = max(qy - 0.75f, 0.05f)*(1/6.0f); float adv = 6.0f*log(exp(yy) - 1) - cars[k].adv; float wy = adv*0.50f + o; float n1 = noise(N, qx*0.36f + o*0.37f, wy*0.36f, pz*0.42f + o*0.11f - qy*0.02f), n2 = noise(N, qx*1.05f + o, wy*0.9f, pz*1.2f + o*0.7f); float f = n1*0.62f + n2*0.38f; den += pl*(0.10f + 2.3f*ss(0.36f, 0.70f, f)); } }
        if (den > 0.0008f) {
          float ext = den*A->eta; float a = 1 - exp(-ext*dt); float hr = 0, hg_ = 0, hb = 0;
          for (uniform int k = 0; k < A->nl; k++) { const uniform Lamp * uniform q3 = &lamps[k]; float vx = px - q3->p[0], vy = py - q3->p[1], vz = pz - q3->p[2]; float r2 = vx*vx + vy*vy + vz*vz + 0.05f; float ir = rsqrt(r2); float co = (vx*q3->d[0] + vy*q3->d[1] + vz*q3->d[2])*ir; float I = exp(max((co-1)/q3->w, -60.0f))/r2; float ct = -(vx*dx + vy*dy + vz*dz)*ir; float ph = 0.27f/pow(1.64f - 1.6f*ct, 1.5f)*(1.0f/(4*PI))*0.75f + 0.25f/(4*PI); hr += I*ph*q3->c[0]; hg_ += I*ph*q3->c[1]; hb += I*ph*q3->c[2]; }
          float up = 0.55f + 0.45f*sat(pz*0.6f); float g = Tr*a; Lr += g*((fr_*A->sun[0] + A->amb[0]*A->sun[1])*up + hr); Lg += g*((fg*A->sun[0] + A->amb[1]*A->sun[1])*up + hg_); Lb += g*((fb*A->sun[0] + A->amb[2]*A->sun[1])*up + hb); Tr *= 1 - a;
        }
      }
    }
    // thin haze, denser near the ground, analytic; brighter towards the glow
    float h0 = exp(-max(c[2], 0.0f)/A->hh)*A->haze; float k1 = dz/A->hh; float od = h0*(abs(k1*tm) < 1e-3f ? tm : (1 - exp(-min(k1*tm, 40.0f)))/k1); od = max(od, 0.0f); float Th = exp(-od); 
    float br = 0, bg = 0, bb = 0; if (A->beam > 0) for (uniform int k = 0; k < A->nl; k++) { const uniform Lamp * uniform q3 = &lamps[k]; float vx = c[0]-q3->p[0], vy = c[1]-q3->p[1], vz = c[2]-q3->p[2]; float b = -(vx*dx + vy*dy + vz*dz); float D2 = vx*vx + vy*vy + vz*vz - b*b; float D = sqrt(max(D2, 0.02f)); float a0 = atan2(-b, D), a1 = atan2(min(tm, 200.0f) - b, D); float s = 0; for (uniform int j = 0; j < 8; j++) { float a = a0 + (a1-a0)*(j + jit)*0.125f; float t = b + D*tan(a); float x2 = vx + dx*t, y2 = vy + dy*t, z2 = vz + dz*t; float ir = rsqrt(x2*x2 + y2*y2 + z2*z2 + 0.02f); float co = (x2*q3->d[0] + y2*q3->d[1] + z2*q3->d[2])*ir; float ct = -(x2*dx + y2*dy + z2*dz)*ir; s += exp(max((co-1)/q3->w, -60.0f))*(0.27f/pow(1.64f - 1.6f*ct, 1.5f)*0.0796f*0.8f + 0.016f); } s *= (a1-a0)*0.125f/D*A->beam; br += s*q3->c[0]; bg += s*q3->c[1]; bb += s*q3->c[2]; }
    uniform float * uniform o = img; int i = (y*A->W + x)*3; float r = o[i], g = o[i+1], b = o[i+2]; bool sky = zz > 1e6f; float hv = sky ? 0.35f : 1.0f; Th = 1 - (1-Th)*hv;
    r = r*Th + er*A->hz[0]*(1-Th); g = g*Th + eg*A->hz[1]*(1-Th); b = b*Th + eb*A->hz[2]*(1-Th); Lr += br*Tr; Lg += bg*Tr; Lb += bb*Tr;
    o[i] = r; o[i+1] = g; o[i+2] = b; outT[y*A->W + x] = Tr; outL[i] = Lr; outL[i+1] = Lg; outL[i+2] = Lb;
  }
}
