from eng import *; from ana import order_spec,cyc,third; from cmp import show
def jet(u,seed,g=1.,fl=900,fh=7500):                 # the roar of the gas tearing into still air, strongest inside every pulse
    n=len(u); z=noise(n,seed); z=bp(z,fl,None,1); z=bp(z,None,fh,1); z/=z.std(); a=np.abs(u)/140.; return z*a**2.2*g
def mixv(o,seed=1,gj=260.,b=(1.,.62)):
    y=0
    for k in(0,1): u=dn(o['ex%d_u'%k]); y=y+(dn(o['ex%d_p'%k])+jet(u,seed*10+k,gj))*b[k]
    return y
if __name__=='__main__':
    import sys
    for name,mk,rs,real in(('v12',v12,(3000,5000,6000,7000,8000),'svj_on_%d'),('v8',v8,(2808,3446,4425,5338,6360),'v8_on_%d')):
        for r in rs:
            net=mk(muf=.0008); net.cy.update(cov=.065,covph=3.5,turb=.6); o,st,N=run(net,np.full(1702,r)*(1+.0025*np.interp(np.arange(1702),np.arange(0,1800,37),np.random.default_rng(1).normal(0,1,49))),np.ones(1702)); e=mixv(o)[33600:]; e=np.nan_to_num(e); print(name,r,'hp %.0f'%st[1],'exh %.0f'%e.std(),'jet share %.2f'%(np.std(mixv(o)[33600:]-mixv(o,gj=0)[33600:])/e.std())); show(e,r,'  SIM')
            for f in glob.glob(SRC+real%r+'.ogg'): show(load(f),r,'  REAL')
