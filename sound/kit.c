// small sound makers that never play the same thing twice
// gcc -O3 -march=native -ffast-math -shared -fPIC -o libkit.so kit.c -lm
#include <math.h>
#include <stdint.h>
#include <stdlib.h>
static inline double ru(uint64_t*s){*s^=*s<<13;*s^=*s>>7;*s^=*s<<17;return (double)(*s>>11)*(1.0/9007199254740992.0);}
static double rn(uint64_t*s){double u,v,q;do{u=2*ru(s)-1;v=2*ru(s)-1;q=u*u+v*v;}while(q>=1||q==0);return u*sqrt(-2*log(q)/q);}
// many short damped tones: time (samples), frequency, decay time (s), level, attack (s), level left, level right
void ticks(float*L,float*R,long n,long m,const double*q,double sr){
    for(long k=0;k<m;k++,q+=7){long a=(long)q[0];double w=2*M_PI*q[1]/sr,d=exp(-1/(q[2]*sr)),g=q[3],at=q[4]*sr;long len=(long)(q[2]*sr*7.5);if(a<0||a>=n)continue;if(a+len>n)len=n-a;double re=0,im=g,c=cos(w)*d,s=sin(w)*d;                       // starts at zero crossing
        double x=0,y=g;for(long i=0;i<len;i++){double e=at>1&&i<at?(double)i/at:1;float v=(float)(x*e);L[a+i]+=v*(float)q[5];R[a+i]+=v*(float)q[6];double nx=x*c+y*s,ny=y*c-x*s;x=nx;y=ny;}(void)re;(void)im;}}
// rubber (or steel) dragged over a rough surface: modes that the friction itself keeps ringing (stick and slip)
void stickslip(float*out,long n,int nm,const double*f0,const double*zeta,const double*gain,const float*vs,const float*load,const float*pitch,double vstr,double mus,double muk,double rough,double fr,double kick,uint64_t seed,double sr){
    uint64_t s=seed*2654435761ULL+88172645463325252ULL;for(int i=0;i<9;i++)ru(&s);double x[16]={0},v[16]={0},r1=0,r2=0;
    for(long i=0;i<n;i++){double vt=0;for(int k=0;k<nm;k++)vt+=v[k];double z=rn(&s);r1+=(z-r1)*fr;r2+=(r1-r2)*.02;double N=load[i]*(1+rough*(r1-r2)*3);if(N<0)N=0;double vr=vs[i]-vt;double mu=(muk+(mus-muk)*exp(-fabs(vr)/vstr))*tanh(vr/.02);double F=mu*N+kick*z*load[i];double o=0;
        for(int k=0;k<nm;k++){double w=2*M_PI*f0[k]*pitch[i];double a=F*gain[k]*w*w*1e-0-2*zeta[k]*w*v[k]-w*w*x[k];v[k]+=a/sr;x[k]+=v[k]/sr;o+=v[k];}
        out[i]=(float)o;}}
// a bank of resonators whose tuning moves (a car body sliding along steel): excitation in, sum out
void bank(const float*in,float*out,long n,int nm,const float*f,const float*amp,const float*dec,int hop,double sr){       // f, amp: nm rows of n/hop+2 values
    long H=n/hop+2;for(int k=0;k<nm;k++){double y1=0,y2=0,b1=0,b2=0,g=0;for(long i=0;i<n;i++){if(i%16==0){long h=i/hop;double t=(double)(i%hop)/hop;double fr=f[k*H+h]*(1-t)+f[k*H+h+1]*t,am=amp[k*H+h]*(1-t)+amp[k*H+h+1]*t,r=exp(-1/(dec[k]*sr)),w=2*M_PI*fr/sr;b1=2*r*cos(w);b2=-r*r;g=am*(1-r)*2*sin(w);if(fr>sr*.46)g=0;}double y=g*in[i]+b1*y1+b2*y2;y2=y1;y1=y;out[i]+=(float)y;}}}
// many short bursts of noise, each with its own colour: time (samples), centre frequency, bandwidth (octaves), decay (s), level, attack (s), left, right
void grains(float*L,float*R,long n,long m,const double*q,double sr,uint64_t seed){
    uint64_t s=seed*2654435761ULL+88172645463325252ULL;for(int i=0;i<9;i++)ru(&s);
    for(long k=0;k<m;k++,q+=8){long a=(long)q[0];if(a<0||a>=n)continue;double w=2*M_PI*q[1]/sr;if(w>2.8)w=2.8;double al=sin(w)*sinh(.34657*q[2]*w/sin(w));double b0=al/(1+al),a1=-2*cos(w)/(1+al),a2=(1-al)/(1+al),d=exp(-1/(q[3]*sr)),e=1,x1=0,x2=0,y1=0,y2=0,at=q[5]*sr,g=q[4]/sqrt(b0);long len=(long)(q[3]*sr*6.5);if(a+len>n)len=n-a;
        for(long i=0;i<len;i++){double x=(ru(&s)*2-1)*e*(at>1&&i<at?i/at:1);double y=b0*(x-x2)-a1*y1-a2*y2;x2=x1;x1=x;y2=y1;y1=y;e*=d;float v=(float)(y*g);L[a+i]+=v*(float)q[6];R[a+i]+=v*(float)q[7];}}}
