# can one sound be heard through the others? In every critical band, how far does it stand above everything else that plays (spread as the ear spreads it)
from kit import *
FC=np.array([60,100,150,250,350,450,570,700,840,1000,1170,1370,1600,1850,2150,2500,2900,3400,4000,4800,5800,7000,8500,10500])
def bark(x,a,b,h=.04):
    y=x[:,int(a*SR):int(b*SR)]; n=2048; k=int(h*SR); m=(y.shape[1]-n)//k; w=np.hanning(n); f=np.fft.rfftfreq(n,1/SR); e=np.zeros((m,24)); ed=np.r_[20,np.sqrt(FC[1:]*FC[:-1]),12500]
    for i in range(m): P=sum(np.abs(np.fft.rfft(c[i*k:i*k+n]*w))**2 for c in y); e[i]=[P[(f>=ed[j])&(f<ed[j+1])].sum()+1e-9 for j in range(24)]
    return e
SP=np.array([[10**(-((j-i)*10. if j>i else (i-j)*25.)/10) for i in range(24)] for j in range(24)])    # masking falls 10 dB a band upwards, 25 downwards
def margin(x,rest,a,b): X=bark(x,a,b); R=bark(rest,a,b)@SP.T; d=10*np.log10(X/R+1e-9); return np.median(d,0),np.percentile(d,90,0)
def report(x,rest,ST,shots,nm):
    for i in shots: m,p=margin(x,rest,ST[i-1]/24,ST[i]/24); k=np.argsort(m)[::-1][:3]; print('%s S%02d bands heard %2d of 24 (above -3 dB), best %s | loudest moments %s'%(nm,i,(m>-3).sum(),' '.join('%dHz %+.0f'%(FC[j],m[j]) for j in k),' '.join('%dHz %+.0f'%(FC[j],p[j]) for j in np.argsort(p)[::-1][:2])))
