# arm / torso distance fields of both characters, used to blend shoulder weights
import re,numpy as np
from core import *
def _load(f,sho):
    s=open(f).read();g={k:v for k,v in globals().items() if not k.startswith('__')};g['SHO']=sho
    for n in('torso','arm'):
        i=s.index('def %s(q):'%n);j=s.index('\n',s.index('return',i));exec(s[i:j],g)
    return g['torso'],g['arm']
SH={'warden':V(.232,1.51,0),'brokk':V(.232,1.51,0),'hero':V(.200,1.494,-.02)}
FN={k:_load(k+'.py',SH[k]) for k in SH if __import__('os').path.exists(k+'.py')}
def armw(who,p,ed=None,it=10):
    T,A=FN[who];q=ab(p);t=(q-SH[who])@AD;w=ss(-.03,.085,t)*ss(.030,-.012,A(q)-T(q));w=np.maximum(w,ss(.15,.20,t)*(A(q)<.075)*(T(q)>.02))
    if ed is not None:
        for _ in range(it):a=np.zeros(len(w));k=np.zeros(len(w));np.add.at(a,ed[:,0],w[ed[:,1]]);np.add.at(a,ed[:,1],w[ed[:,0]]);np.add.at(k,ed.ravel(),1);w=.4*w+.6*a/np.maximum(k,1)
    return w,t
