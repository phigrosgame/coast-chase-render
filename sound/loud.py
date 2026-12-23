# how loud two sounds are to the ear while they play together: each is partly hidden by the other (after Moore, Glasberg and Baer, simplified)
from hear import *
AL=.2; K=.5
def part(Es,Em):                                    # loudness left of a sound with excitation Es next to one with Em, band by band
    E0=1e-7*Es.max()+1e-9; T=K*Em+E0; full=(Es+Em)**AL-E0**AL; hid=((Em*(1+K)+E0)**AL-E0**AL)*(T/np.maximum(Es,T))**.3; a=np.maximum(full-hid,0); b=(2*Es/(Es+T))**1.5*np.maximum((T+Em)**AL-(Em*(1+K)+E0)**AL+1e-3*(T**AL),0); return np.where(Es>T,a,np.minimum(b,a+1e-9*0+b))
def pair(x,y,rest,a,b):                             # loudness of x and of y in the mix
    X,Y,R=(bark(q,a,b) for q in(x,y,rest)); s=lambda E:E@SP.T; return part(s(X),s(Y)+s(R)).sum(1),part(s(Y),s(X)+s(R)).sum(1)
