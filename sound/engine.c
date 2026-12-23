// A piston engine as a machine: cylinders that burn a slightly different charge every cycle, and the gas in every intake and
// exhaust pipe solved as a one-dimensional compressible flow (MUSCL-Hancock, HLLC). What leaves the pipe ends is the sound.
// gcc -O3 -march=native -ffast-math -shared -fPIC -o libengine.so engine.c -lm
#include <math.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <stdio.h>
#define MAXC 6000
#define MAXP 80
#define MAXJ 24
#define MAXCY 16
#define PA 101325.0
#define RG 287.0
typedef struct{uint64_t s;double sp;int has;}rng;
static inline double ru(rng*r){r->s^=r->s<<13;r->s^=r->s>>7;r->s^=r->s<<17;return (double)(r->s>>11)*(1.0/9007199254740992.0);}
static double rn(rng*r){if(r->has){r->has=0;return r->sp;}double u,v,q;do{u=2*ru(r)-1;v=2*ru(r)-1;q=u*u+v*v;}while(q>=1||q==0);q=sqrt(-2*log(q)/q);r->sp=v*q;r->has=1;return u*q;}
enum{B_WALL,B_VALVE,B_JUNC,B_OPEN};
typedef struct{int a,n;double dx,A,D,fr,ht,Tw,g;int t[2],i[2];}pipe_t;       // first cell, cells, end types and what they join
typedef struct{double V,m,E,g,Tw,h;}junc;
typedef struct{double V,m,E,mb,Q,x,off,q50,dur,cd,spark,nz,nz2,pkp,lastp,str;int burnt;}cyl;
static float r_[MAXC]__attribute__((aligned(64))),u_[MAXC]__attribute__((aligned(64))),p_[MAXC]__attribute__((aligned(64))),U0[MAXC]__attribute__((aligned(64))),U1[MAXC]__attribute__((aligned(64))),U2[MAXC]__attribute__((aligned(64))),
 G[MAXC]__attribute__((aligned(64))),L[MAXC]__attribute__((aligned(64))),LD[MAXC]__attribute__((aligned(64))),FR[MAXC]__attribute__((aligned(64))),HT[MAXC]__attribute__((aligned(64))),TW[MAXC]__attribute__((aligned(64))),
 rm[MAXC]__attribute__((aligned(64))),um[MAXC]__attribute__((aligned(64))),pm[MAXC]__attribute__((aligned(64))),rp[MAXC]__attribute__((aligned(64))),up[MAXC]__attribute__((aligned(64))),pp[MAXC]__attribute__((aligned(64))),
 F0[MAXC]__attribute__((aligned(64))),F1[MAXC]__attribute__((aligned(64))),F2[MAXC]__attribute__((aligned(64)));
static inline float lim(float a,float b){float s=a*b;float q=2*s/(a+b+(a+b>=0?1e-20f:-1e-20f));return s>0?q:0;}                                                      // van Leer
static inline double orif(double A,double pu,double Tu,double pd){                                  // mass flow through an opening, choked when it has to be (the ellipse law)
    double q=(pd/pu-.535)/.465; if(q<0)q=0; if(q>1)q=1; return A*.68*pu/sqrt(RG*Tu)*sqrt(1-q*q);}
// opening of area A between a vessel (pv,Tv) and a pipe end (r1,u1 into the pipe,p1): the pressure pb behind it so that flow and wave agree
static inline double mouth(double A,double pv,double Tv,double Ap,double r1,double u1,double p1,double g,double*pbo,double*ubo,double*rbo){
    double z=r1*sqrt(g*p1/r1),T1=p1/r1/RG,lo=.03*p1,hi=(pv>p1?pv:p1)*1.6+z*fabs(u1),m=0,pb=p1,ub=0,rb=r1;
    for(int i=0;i<17;i++){pb=.5*(lo+hi);ub=u1+(pb-p1)/z;m=pv>pb?orif(A,pv,Tv,pb):-orif(A,pb,T1,pv);rb=ub>0?pb/RG/Tv:r1*pb/p1;double f=rb*ub*Ap-m;if(f>0)hi=pb;else lo=pb;}
    *pbo=pb;*ubo=ub;*rbo=rb;return rb*ub*Ap;}
// pipes: nP rows of [cells, dx, area, friction, heat, wall T, gamma, type0, index0, type1, index1]; junctions: rows of [volume, gamma, wall T, h]
// cylinders: rows of [firing offset deg, exhaust pipe, intake pipe, strength]; tracks at rate/ktr: rpm, throttle area 0..1, fuel 0..1, pop probability, intake pressure ratio
int run(int nP,const double*P,int nJ,const double*J,int nC,const double*C,const double*geo,int fs,long n,int ktr,const float*rpm,const float*thr,const float*fuel,const float*pop,const float*boost,
        int nO,const int*op,float*out,int nT,const int*tp,uint64_t seed,double*stat){
    static pipe_t pi[MAXP];static junc ju[MAXJ];static cyl cy[MAXCY]; double dt=1.0/fs; int c=2;
    double B=geo[0],S=geo[1],rod=geo[2],CR=geo[3],evo=geo[4],evc=geo[5],ivo=geo[6],ivc=geo[7],Ae=geo[8],Ai=geo[9],cov=geo[10],turb=geo[11],Ath=geo[12],popE=geo[13],covph=geo[14],popj0=geo[15],popj1=geo[16],lag=geo[17];
    rng R={seed*2654435761ULL+88172645463325252ULL,0,0}; for(int i=0;i<20;i++)ru(&R); double Ap=M_PI*B*B/4,Vd=Ap*S,Vc=Vd/(CR-1);
    for(int i=0;i<nP;i++){const double*q=P+i*11;pipe_t*p=pi+i;p->n=(int)q[0];p->dx=q[1];p->A=q[2];p->D=sqrt(4*q[2]/M_PI);p->fr=q[3];p->ht=q[4];p->Tw=q[5];p->g=q[6];p->t[0]=(int)q[7];p->i[0]=(int)q[8];p->t[1]=(int)q[9];p->i[1]=(int)q[10];p->a=c+2;c+=p->n+4;}
    int N=(c+2+15)&~15; if(N>MAXC-32)return -1;
    for(int i=0;i<N+16;i++){G[i]=1.4f;L[i]=0;LD[i]=0;FR[i]=0;HT[i]=0;TW[i]=300;U0[i]=1.2f;U1[i]=0;U2[i]=PA/.4;}
    for(int k=0;k<nP;k++){pipe_t*p=pi+k;double T=p->Tw>450?p->Tw+150:p->Tw,ro=PA/RG/T;for(int i=p->a-2;i<p->a+p->n+2;i++){G[i]=p->g;L[i]=dt/p->dx;LD[i]=(i>=p->a&&i<p->a+p->n)?dt/p->dx:0;FR[i]=p->fr/(2*p->D)*dt;HT[i]=p->ht*4/p->D*dt;TW[i]=p->Tw;U0[i]=ro;U1[i]=0;U2[i]=PA/(p->g-1);}}
    for(int k=0;k<nJ;k++){const double*q=J+k*4;ju[k].V=q[0];ju[k].g=q[1];ju[k].Tw=q[2];ju[k].h=q[3];double T=q[2]>450?q[2]+150:q[2];ju[k].m=PA*q[0]/RG/T;ju[k].E=PA*q[0]/(q[1]-1);}
    for(int k=0;k<nC;k++){const double*q=C+k*4;memset(cy+k,0,sizeof(cyl));cy[k].off=q[0];cy[k].str=q[3];cy[k].V=Vc+Vd*.5;cy[k].m=PA*cy[k].V/RG/400;cy[k].E=PA*cy[k].V/.35;cy[k].q50=1;}
    static double rad[MAXP][2]; memset(rad,0,sizeof rad); static double hpi[MAXCY]; double th=0,pb=1,Tex=0; long nex=0; double wk=0; long pops=0; double mth[8]={0}; static double pcell[MAXJ]; memset(pcell,0,sizeof pcell);
    double fx[8],fs_[8],fl[8],fT[8];int fp[8];int hk=0; 
    for(long s=0;s<n;s++){
        long q=s/ktr; double f=(double)(s%ktr)/ktr; double w=rpm[q]*(1-f)+rpm[q+1]*f,tv=thr[q]*(1-f)+thr[q+1]*f,fu=fuel[q]*(1-f)+fuel[q+1]*f,bo=boost[q]*(1-f)+boost[q+1]*f,pq=pop[q]; double dth=w*6*dt; th+=dth; if(th>=720)th-=720;
        #pragma omp simd
        for(int i=0;i<N;i++){float ir=1.f/U0[i];r_[i]=U0[i];u_[i]=U1[i]*ir;p_[i]=(G[i]-1)*(U2[i]-.5f*U1[i]*U1[i]*ir);}
        // ends of the pipes
        for(int k=0;k<nP;k++){pipe_t*p=pi+k;for(int e=0;e<2;e++){int i0=e?p->a+p->n-1:p->a,d=e?1:-1,g1=i0+d,g2=i0+2*d,i1=i0-d;double sg=e?1:-1;
            if(p->t[e]==B_JUNC){junc*j=ju+p->i[e];double ro=j->m/j->V,pr=j->E/j->V*(j->g-1),un=u_[i0]*sg;double pg=pr,rg;if(un>0)rg=r_[i0]*(1+(pg/p_[i0]-1)/p->g);else{double d=.5*ro*un*un;if(d>.4*pr)d=.4*pr;pg=pr-d;rg=ro*(1-d/pr/p->g);}if(rg<.03)rg=.03;
                r_[g1]=r_[g2]=rg;p_[g1]=p_[g2]=pg;u_[g1]=u_[g2]=u_[i0];}
            else if(p->t[e]==B_OPEN){double un=u_[i0]*sg,ro=r_[i0],pr=p_[i0],cc=sqrt(p->g*pr/ro),tau=.6133*p->D*.5/cc;double al=tau/(tau+dt);double*rd=rad[p->i[e]];double ul=un>.9*cc?.9*cc:un<-.9*cc?-.9*cc:un;double pe=al*(rd[0]+ro*cc*(ul-rd[1]));if(pe>5.5e4)pe=5.5e4;if(pe<-5.5e4)pe=-5.5e4;rd[0]=pe;rd[1]=ul;double pt=PA+pe;double rg=un>0?ro*pow(pt/pr,1/p->g):PA/RG/300;
                r_[g1]=r_[g2]=rg;p_[g1]=p_[g2]=pt;double ug=u_[i0]+(pr-pt)/(ro*cc)*sg;if(ug>cc)ug=cc;if(ug<-cc)ug=-cc;u_[g1]=u_[g2]=ug;}
            else{r_[g1]=r_[i0];r_[g2]=r_[i1];p_[g1]=p_[i0];p_[g2]=p_[i1];u_[g1]=-u_[i0];u_[g2]=-u_[i1];}}}
        #pragma omp simd
        for(int i=1;i<N-1;i++){float dr=lim(r_[i]-r_[i-1],r_[i+1]-r_[i]),du=lim(u_[i]-u_[i-1],u_[i+1]-u_[i]),dp=lim(p_[i]-p_[i-1],p_[i+1]-p_[i]),h=.5f*L[i];
            float a=r_[i]-h*(u_[i]*dr+r_[i]*du),b=u_[i]-h*(u_[i]*du+dp/r_[i]),d=p_[i]-h*(u_[i]*dp+G[i]*p_[i]*du);
            rm[i]=a-.5f*dr;um[i]=b-.5f*du;pm[i]=d-.5f*dp;rp[i]=a+.5f*dr;up[i]=b+.5f*du;pp[i]=d+.5f*dp;}
        #pragma omp simd
        for(int i=1;i<N-2;i++){                                                                       // HLLC between cell i and i+1
            float g=G[i],rl=rp[i],ul=up[i],pl=pp[i],rr=rm[i+1],ur=um[i+1],pr=pm[i+1]; rl=rl<.02f?.02f:rl;rr=rr<.02f?.02f:rr;pl=pl<2e3f?2e3f:pl;pr=pr<2e3f?2e3f:pr;
            float cl=sqrtf(g*pl/rl),cr=sqrtf(g*pr/rr),sl=fminf(ul-cl,ur-cr),sr=fmaxf(ul+cl,ur+cr),el=pl/(g-1)+.5f*rl*ul*ul,er=pr/(g-1)+.5f*rr*ur*ur;
            float kl=rl*(sl-ul),kr=rr*(sr-ur),sm=(pr-pl+kl*ul-kr*ur)/(kl-kr),ps=pl+kl*(sm-ul);
            float ql=kl/(sl-sm),qr=kr/(sr-sm);
            float f0l=rl*ul,f1l=f0l*ul+pl,f2l=ul*(el+pl),f0r=rr*ur,f1r=f0r*ur+pr,f2r=ur*(er+pr);
            float esl=((sl-ul)*el-pl*ul+ps*sm)/(sl-sm),esr=((sr-ur)*er-pr*ur+ps*sm)/(sr-sm);
            float a0=f0l+sl*(ql-rl),a1=f1l+sl*(ql*sm-rl*ul),a2=f2l+sl*(esl-el),b0=f0r+sr*(qr-rr),b1=f1r+sr*(qr*sm-rr*ur),b2=f2r+sr*(esr-er);
            F0[i]=sl>=0?f0l:sm>=0?a0:sr>=0?b0:f0r;F1[i]=sl>=0?f1l:sm>=0?a1:sr>=0?b1:f1r;F2[i]=sl>=0?f2l:sm>=0?a2:sr>=0?b2:f2r;}
        // cylinders
        for(int k=0;k<nC;k++){cyl*y=cy+k;double ph=th-y->off;if(ph<0)ph+=720;double a=ph*M_PI/180,sn=sin(a),cs=cos(a),l=rod/(S/2);double x=(S/2)*(1-cs+l-sqrt(l*l-sn*sn)),V=Vc+Ap*x,dV=V-y->V;if(!s){y->V=V;y->m=PA*V/RG/400;y->E=PA*V/.33;dV=0;} double p=y->E/y->V*(.33),T=p*y->V/(y->m*RG);
            // the charge is lit about 25 degrees before the top; how strong and how fast is a matter of luck
            if(ph>690&&!y->burnt){y->burnt=1;double fr=1-y->mb/y->m;if(fr<0)fr=0;double lo=y->m*fr/(PA*(Vd+Vc)/RG/330);double cv=cov*(1+1.6*fmax(.55-lo,0)*2);int fire=fu>.97||ru(&R)<fu;double late=fu<.97&&fu>.02?1:0;double e=fire?1+cv*rn(&R)-(ru(&R)<.5*cv?.25*ru(&R):0)+late*.45*rn(&R):0;if(e<0)e=0;y->Q=fire?y->m*fr*2.75e6*e*y->str:0;       // off the throttle only some cylinders fire, late and unevenly: the burble
                y->q50=covph*rn(&R)+late*(34+30*ru(&R));y->dur=52+18*fmax(.6-lo,0)+3*rn(&R)+late*14;y->x=0;}
            if(ph>100&&ph<680)y->burnt=0;
            double dq=0;if(y->Q>0){double z=ph>600?ph-720:ph;double b=(z+24-y->q50)/y->dur;if(b>0&&b<1.3){double xb=1-exp(-5*b*b*b);dq=y->Q*(xb-y->x);if(dq<0)dq=0;y->x=xb;y->mb=y->m*fmax(y->mb/y->m,xb);}if(b>=1.3){y->Q=0;y->mb=y->m;}}
            double Sp=2*S*w/60,Aw=2*Ap+M_PI*B*x;double hw=3.26*pow(B,-.2)*pow(p*1e-3,.8)*pow(T,-.55)*pow(2.28*Sp+3,.8);double ql=hw*Aw*(T-470)*dt;
            // valves
            int ie=(int)C[k*4+1],ii=(int)C[k*4+2];double me=0,mi=0,he=0,hi=0;
            pipe_t*pe=pi+ie;int c0=pe->a;double fe0=0,fe1=p_[c0],fe2=0;
            if(ph>evo&&ph<evc){double z=(ph-evo)/(evc-evo),li=sin(M_PI*z);li=li*li;li=li/(li+.18*(1-li));double At=Ae*li;y->nz+=(rn(&R)-y->nz)*.55;y->nz2+=(y->nz-y->nz2)*.06;double pt=p_[c0],Tp=pt/r_[c0]/RG,pb_,ub,rb;
                if(p>pt){double q=1+turb*(y->nz-y->nz2)*fmin((p-pt)/2e5+.15,1.6);At*=q<.25?.25:q>2?2:q;}
                me=mouth(At,p,T,pe->A,r_[c0],u_[c0],pt,pe->g,&pb_,&ub,&rb);he=me>0?1.33/.33*RG*T:pe->g/(pe->g-1)*RG*Tp;
                fe0=me/pe->A;fe1=pb_+rb*ub*ub;fe2=fe0*he;}
            F0[c0-1]=fe0;F1[c0-1]=fe1;F2[c0-1]=fe2;if(ph>evo&&ph<evo+60){Tex+=T;nex++;}
            pipe_t*pn=pi+ii;c0=pn->a;fe0=0;fe1=p_[c0];fe2=0;
            if(ph>ivo&&ph<ivc){double z=(ph-ivo)/(ivc-ivo),li=sin(M_PI*z);li=li*li;li=li/(li+.18*(1-li));double At=Ai*li,pt=p_[c0],Tp=pt/r_[c0]/RG,pb_,ub,rb;
                mi=-mouth(At,p,T,pn->A,r_[c0],u_[c0],pt,1.4,&pb_,&ub,&rb);hi=mi>0?1.4/.4*RG*Tp:1.35/.35*RG*T;fe0=-mi/pn->A;fe1=pb_+rb*ub*ub;fe2=fe0*hi;}
            F0[c0-1]=fe0;F1[c0-1]=fe1;F2[c0-1]=fe2;
            double bf=y->mb/y->m;y->mb-=(me>0?me:me)*bf*dt; if(mi<0)y->mb+=mi*bf*dt; if(me<0)y->mb+=-me*(1-bf)*dt; if(y->mb<0)y->mb=0;
            y->m+=(mi-me)*dt;if(y->m<2e-6)y->m=2e-6;y->E+=dq-ql-p*dV-me*he*dt+mi*hi*dt;double Em=y->m*RG*220/.33;if(y->E<Em)y->E=Em;y->V=V;wk+=p*dV;
            double np=y->E/y->V*.33;y->pkp+=(np-y->lastp-y->pkp)*.5;y->lastp=np;}
        // throttles: an opening between the end of the intake duct and its plenum (or the air under pressure)
        // junctions collect what the pipes bring
        static double jm[MAXJ],je[MAXJ];for(int k=0;k<nJ;k++){jm[k]=0;je[k]=0;}
        for(int k=0;k<nP;k++){pipe_t*p=pi+k;for(int e=0;e<2;e++)if(p->t[e]==B_JUNC){int fi=e?p->a+p->n-1:p->a-1;double sg=e?1:-1;jm[p->i[e]]+=sg*F0[fi]*p->A*dt;je[p->i[e]]+=sg*F2[fi]*p->A*dt;}}
        for(int k=0;k<nT;k++){int jp=tp[k*3],pk=tp[k*3+1],e=tp[k*3+2];pipe_t*p=pi+pk;int i0=e?p->a+p->n-1:p->a,fi=e?i0:p->a-1;double sg=e?1:-1;junc*j=ju+jp;double pj=j->E/j->V*(j->g-1)/bo,Tj=pj*bo*j->V/j->m/RG,Tp=p_[i0]/r_[i0]/RG,pb_,ub,rb;double At=Ath*(.004+.996*tv);
            double m=-mouth(At*.85,pj,Tj,p->A,r_[i0],-sg*u_[i0],p_[i0],1.4,&pb_,&ub,&rb),h=m>0?1.4/.4*RG*Tp*(1+(bo-1)*.12):1.4/.4*RG*Tj;            // bo: a compressor multiplies the pressure on the way in
            jm[jp]+=m*dt;je[jp]+=m*h*dt;F0[fi]=sg*m/p->A;F1[fi]=pb_+rb*ub*ub;F2[fi]=sg*m*1.4/.4*RG*(m>0?Tp:Tj)/p->A;}
        // fuel that went out unburnt catches fire in the hot pipe
        if(pq>0&&ru(&R)<pq*dt&&hk<7){int k=(int)popj0+(int)(ru(&R)*(popj1-popj0+1));if(k>(int)popj1)k=(int)popj1;pipe_t*p=pi+k;double st=popE*exp(.45*rn(&R)),x0=p->n*(.05+.6*ru(&R)),sp=(180+320*ru(&R))*dt/p->dx,len=p->n*(.25+.6*ru(&R));          // a flame runs both ways from where it starts
            for(int e=-1;e<2;e+=2){fx[hk]=x0;fs_[hk]=e*sp;fl[hk]=len;fp[hk]=k;fT[hk]=st>1900?1900:st;hk++;}pops++;}
        for(int k=0;k<hk;k++){pipe_t*p=pi+fp[k];int i=(int)floor(fx[k]);if(i<0||i>=p->n||fl[k]<=0){hk--;fx[k]=fx[hk];fs_[k]=fs_[hk];fl[k]=fl[hk];fp[k]=fp[hk];fT[k]=fT[hk];k--;continue;}
            i+=p->a;double Tg=p_[i]/r_[i]/RG,q=(2500-Tg)/1500,uu=u_[i];q=q<0?0:q>1?1:q;uu=uu>120?120:uu<-120?-120:uu;double rr=U0[i]<.45?U0[i]:.45;U2[i]+=rr*820.*fT[k]*q*fabs(fs_[k]);fx[k]+=fs_[k]+uu*dt/p->dx;fl[k]-=fabs(fs_[k]);}
        for(int k=0;k<nJ;k++){junc*j=ju+k;j->m+=jm[k];j->E+=je[k];if(j->m<1e-7)j->m=1e-7;double pj=j->E/j->V*(j->g-1),T=pj*j->V/j->m/RG;j->E-=j->h*(T-j->Tw)*dt;if(j->E<2e3*j->V/(j->g-1))j->E=2e3*j->V/(j->g-1);}
        #pragma omp simd
        for(int i=2;i<N-2;i++){float a=U0[i]-LD[i]*(F0[i]-F0[i-1]),b=U1[i]-LD[i]*(F1[i]-F1[i-1]),d=U2[i]-LD[i]*(F2[i]-F2[i-1]);a=a<.02f?.02f:a;float u=b/a;float k=1.f/(1.f+FR[i]*fabsf(u));float b2=b*k;d-=0.f;float ke=.5f*b2*b2/a,Ei=d-.5f*b*b/a+(.5f*b*b/a-ke);float T=(G[i]-1)*Ei/(a*287.f);Ei-=HT[i]*(fabsf(u)+8.f)*a*1000.f*.0035f*(T-TW[i]);float em=3e3f/(G[i]-1);Ei=Ei<em?em:Ei;Ei=Ei>4e6f?4e6f:Ei;float am=(G[i]-1)*Ei/(287.f*3300.f);a=a<am?am:a;float um_=b2/a;um_=um_>1100.f?1100.f:um_<-1100.f?-1100.f:um_;U0[i]=a;U1[i]=a*um_;U2[i]=Ei+.5f*a*um_*um_;}
        for(int o=0;o<nO;o++){int k=op[o*2],w_=op[o*2+1];float v=0;if(w_==0)v=rad[pi[k].i[1]][0];else if(w_==1){pipe_t*p=pi+k;v=u_[p->a+p->n-1];}else if(w_==2){for(int z=0;z<nC;z++)v+=cy[z].pkp*(1+.35*((z*5)%7-3)/3.);}else if(w_==3)v=p_[pi[k].a+pi[k].n/2]-PA;else if(w_==4)v=cy[k].lastp;out[o*n+s]=v;}
    }
    for(int i=0;i<N;i++){uint32_t z;memcpy(&z,&U2[i],4);if((z&0x7f800000)==0x7f800000){return -100-i;}}
    if(stat){stat[0]=nex?Tex/nex:0;stat[1]=wk/(n*dt)/745.7;stat[2]=pops;} return N;}
