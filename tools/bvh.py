import numpy as np,os,pickle
def load(s):
    c=f'cache/{s}.pkl'
    if os.path.exists(c):return pickle.load(open(c,'rb'))
    L=open(f'bvh/{s}.bvh').read().split('MOTION');nm=[];par=[];off=[];st=[];end=0
    for l in L[0].split('\n'):
        t=l.split()
        if not t:continue
        if t[0] in('ROOT','JOINT'):nm.append(t[1]);par.append(st[-1] if st else -1);off.append([0,0,0]);cur=len(nm)-1;end=0
        elif t[0]=='End':cur=-9
        elif t[0]=='{':st.append(cur)
        elif t[0]=='}':st.pop()
        elif t[0]=='OFFSET' and cur>=0:off[cur]=[float(x) for x in t[1:]]
    D=np.array([x.split() for x in L[1].strip().split('\n')[2:]],float);D=D[1::2] # drop the T-pose, 60 fps
    n=len(nm);R=np.zeros((len(D),n,3,3));P=np.zeros((len(D),n,3));off=np.array(off)
    def rz(a):c,s=np.cos(a),np.sin(a);o=0*a;return np.stack([c,-s,o,s,c,o,o,o,o+1],-1).reshape(-1,3,3)
    def ry(a):c,s=np.cos(a),np.sin(a);o=0*a;return np.stack([c,o,s,o,o+1,o,-s,o,c],-1).reshape(-1,3,3)
    def rx(a):c,s=np.cos(a),np.sin(a);o=0*a;return np.stack([o+1,o,o,o,c,-s,o,s,c],-1).reshape(-1,3,3)
    for j in range(n):
        a=np.radians(D[:,3+3*j:6+3*j]);l=rz(a[:,0])@ry(a[:,1])@rx(a[:,2])
        if par[j]<0:R[:,j]=l;P[:,j]=D[:,:3]
        else:R[:,j]=R[:,par[j]]@l;P[:,j]=P[:,par[j]]+(R[:,par[j]]@off[j])
    r=(nm,R,P,off,par);os.makedirs('cache',exist_ok=True);pickle.dump(r,open(c,'wb'));return r
