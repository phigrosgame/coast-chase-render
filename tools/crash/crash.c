// rigid body tumbling along the coast road: a crushed car touching the ground at many points
#include <math.h>
#include <string.h>
#define R1 270.0
static double ground(double x, double y, double* n) {            // height and slope of road, ditch and bank; n points up
  double dx = R1 - x, dy = -14 - y, r = sqrt(dx*dx+dy*dy), u = R1 - r, a; if (y > -14) { u = x; dx = 1; dy = 0; r = 1; } double h, k; double ux = dx/r, uy = dy/r;      // moving along -u is (ux... ) so gradient sign below
  if (fabs(u) < 4.95) { h = -.018*fabs(u); k = u > 0 ? -.018 : .018; }
  else if (u > 0) { a = u-4.95; h = -.109-.02*a-(a > 1.7 ? (a-1.7)*.62 : 0)-(a > 3.2 ? (a-3.2)*.35 : 0); k = -.02-(a > 1.7 ? .62 : 0)-(a > 3.2 ? .35 : 0); }
  else { a = -u-4.95; double q = (a-1.25)/.55, e = .26*exp(-q*q); h = -.109-e+(a > 1.9 ? (a-1.9)*.42 : 0); k = -( e*2*q/.55 + (a > 1.9 ? .42 : 0) ); if (a > 7) { h += (a-7)*2.5; k -= 2.5; } }
  // k = dh/du ; du/dx = dx/r , du/dy = dy/r  (u grows towards the centre of the bend)
  double gx = k*ux, gy = k*uy; double l = 1/sqrt(1+gx*gx+gy*gy); n[0] = -gx*l; n[1] = -gy*l; n[2] = l; return h; }
static void rot(const double* q, double R[9]) { double w=q[0],x=q[1],y=q[2],z=q[3]; R[0]=1-2*(y*y+z*z);R[1]=2*(x*y-w*z);R[2]=2*(x*z+w*y);R[3]=2*(x*y+w*z);R[4]=1-2*(x*x+z*z);R[5]=2*(y*z-w*x);R[6]=2*(x*z-w*y);R[7]=2*(y*z+w*x);R[8]=1-2*(x*x+y*y); }
// s0: p(3) v(3) q(4) w(3, world). np points in body axes from the centre of mass. out: every `ev` steps 3+4+3+3+1 (contact force)
int sim(const double* s0, int np, const double* P, double m, const double* I, double T, double dt, int ev, double mu, double k, double e, const double* kick, double* out) {
  double p[3], v[3], q[4], w[3]; memcpy(p, s0, 24); memcpy(v, s0+3, 24); memcpy(q, s0+6, 32); memcpy(w, s0+10, 24); int n = (int)(T/dt), o = 0; double c = 2*e*sqrt(k*m*.25);
  for (int i = 0; i < n; i++) {
    double t = i*dt, R[9]; rot(q, R); double F[3] = {0,0,-9.81*m}, M[3] = {0,0,0}, N = 0;
    if (t < kick[0]) { double g = 6*(t/kick[0])*(1-t/kick[0])/kick[0]; for (int a = 0; a < 3; a++) F[a] += kick[1+a]*m*g; double L[3], b[3]; for (int a = 0; a < 3; a++) L[a] = I[a]*(R[a]*kick[4]+R[3+a]*kick[5]+R[6+a]*kick[6])*g; for (int a = 0; a < 3; a++) b[a] = R[3*a]*L[0]+R[3*a+1]*L[1]+R[3*a+2]*L[2]; for (int a = 0; a < 3; a++) M[a] += b[a]; }
    for (int j = 0; j < np; j++) { const double* b = P+3*j; double r[3]; for (int a = 0; a < 3; a++) r[a] = R[3*a]*b[0]+R[3*a+1]*b[1]+R[3*a+2]*b[2]; double z = p[2]+r[2]; if (z > 1.2 && p[2] > 3) continue; double nn[3]; double h = ground(p[0]+r[0], p[1]+r[1], nn); double d = (h-z)*nn[2]; if (d <= 0) continue; double vp[3] = { v[0]+w[1]*r[2]-w[2]*r[1], v[1]+w[2]*r[0]-w[0]*r[2], v[2]+w[0]*r[1]-w[1]*r[0] }; double vn = vp[0]*nn[0]+vp[1]*nn[1]+vp[2]*nn[2]; double f = k*d*(1+d*4) - c*vn; if (f <= 0) continue; double vt[3], l = 0; for (int a = 0; a < 3; a++) { vt[a] = vp[a]-vn*nn[a]; l += vt[a]*vt[a]; } l = sqrt(l); double mf = mu*f/(l > .4 ? l : .4); double Q[3]; for (int a = 0; a < 3; a++) Q[a] = f*nn[a]-mf*vt[a]; for (int a = 0; a < 3; a++) F[a] += Q[a]; M[0] += r[1]*Q[2]-r[2]*Q[1]; M[1] += r[2]*Q[0]-r[0]*Q[2]; M[2] += r[0]*Q[1]-r[1]*Q[0]; N += f; }
    if (i % ev == 0) { double* u = out+14*o++; memcpy(u, p, 24); memcpy(u+3, q, 32); memcpy(u+7, v, 24); memcpy(u+10, w, 24); u[13] = N; }
    double wb[3], Mb[3]; for (int a = 0; a < 3; a++) { wb[a] = R[a]*w[0]+R[3+a]*w[1]+R[6+a]*w[2]; Mb[a] = R[a]*M[0]+R[3+a]*M[1]+R[6+a]*M[2]; } double ab[3] = { (Mb[0]-(I[2]-I[1])*wb[1]*wb[2])/I[0], (Mb[1]-(I[0]-I[2])*wb[2]*wb[0])/I[1], (Mb[2]-(I[1]-I[0])*wb[0]*wb[1])/I[2] }; for (int a = 0; a < 3; a++) wb[a] = (wb[a]+ab[a]*dt)*(1-.02*dt); for (int a = 0; a < 3; a++) w[a] = R[3*a]*wb[0]+R[3*a+1]*wb[1]+R[3*a+2]*wb[2];
    for (int a = 0; a < 3; a++) { v[a] += F[a]/m*dt; p[a] += v[a]*dt; } double dq[4] = { -.5*(w[0]*q[1]+w[1]*q[2]+w[2]*q[3]), .5*(w[0]*q[0]+w[1]*q[3]-w[2]*q[2]), .5*(w[1]*q[0]+w[2]*q[1]-w[0]*q[3]), .5*(w[2]*q[0]+w[0]*q[2]-w[1]*q[1]) }; double l = 0; for (int a = 0; a < 4; a++) { q[a] += dq[a]*dt; l += q[a]*q[a]; } l = 1/sqrt(l); for (int a = 0; a < 4; a++) q[a] *= l;
    if (!(fabs(p[2]) < 60)) return -1; }
  return o; }
