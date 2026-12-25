# Turns CMU motion captures (mocap.cs.cmu.edu, BVH) into assets/mocap.bin on the game's skeleton.
# Run in a folder holding bvh/*.bvh and tools/bvh.py. Usage: python3 mocap.py out.bin
import numpy as np,sys,struct
from bvh import load
from scipy.ndimage import gaussian_filter1d as G
NAMES='HIPS SPINE CHEST HEAD LA LF LH RA RF RH LT LS LFT RT RS RFT'.split();PAR=[-1,0,1,2,2,4,5,2,7,8,0,10,11,0,13,14]
SRC=['Hips','Spine','Spine1','Head','LeftArm','LeftForeArm','LeftHand','RightArm','RightForeArm','RightHand','LeftUpLeg','LeftLeg','LeftFoot','RightUpLeg','RightLeg','RightFoot']
KID={4:'LeftForeArm',5:'LeftHand',6:'LeftHandIndex1',7:'RightForeArm',8:'RightHand',9:'RightHandIndex1',10:'LeftLeg',11:'LeftFoot',13:'RightLeg',14:'RightFoot',12:'LeftToeBase',15:'RightToeBase'}
def arc(a,b):
    a=a/np.linalg.norm(a);b=b/np.linalg.norm(b);c=np.cross(a,b);d=a@b;K=np.array([[0,-c[2],c[1]],[c[2],0,-c[0]],[-c[1],c[0],0]]);return np.eye(3)+K+K@K/(1+d)
def rz(a):c,s=np.cos(a),np.sin(a);return np.array([[c,-s,0],[s,c,0],[0,0,1.]])
def ry(a):c,s=np.cos(a),np.sin(a);return np.array([[c,0,s],[0,1,0],[-s,0,c]])
def quat(M):
    t=np.trace(M,axis1=-2,axis2=-1);q=np.empty(M.shape[:-2]+(4,));K=np.zeros(M.shape[:-2]+(4,4));m=M
    K[...,0,0]=m[...,0,0]-m[...,1,1]-m[...,2,2];K[...,1,1]=m[...,1,1]-m[...,0,0]-m[...,2,2];K[...,2,2]=m[...,2,2]-m[...,0,0]-m[...,1,1];K[...,3,3]=t
    for i,j in((0,1),(0,2),(1,2)):K[...,i,j]=K[...,j,i]=m[...,j,i]+m[...,i,j]
    K[...,0,3]=K[...,3,0]=m[...,2,1]-m[...,1,2];K[...,1,3]=K[...,3,1]=m[...,0,2]-m[...,2,0];K[...,2,3]=K[...,3,2]=m[...,1,0]-m[...,0,1]
    w,v=np.linalg.eigh(K/3);return v[...,-1]
def retarget(s,mirror=False):
    nm,R,P,off,par=load(s);J={n:i for i,n in enumerate(nm)};A=[]
    for b,n in enumerate(SRC):
        M=R[:,J[n]]
        if b in KID and b not in(12,15):
            d=off[J[KID[b]]];
            if b in(4,5,6):M=M@rz(np.pi/2)          # arms: captured in a T, ours hang
            elif b in(7,8,9):M=M@rz(-np.pi/2)
            else:M=M@arc(np.array([0,-1.,0]),d)
        elif b in(12,15):d=off[J[KID[b]]]*1.;d[0]=0;M=M@arc(np.array([0,0,1.]),d)
        A.append(M)
    W=np.stack(A,1);H=np.median(P[:,J['Head'],1])-P[:,J['LeftToeBase'],1].min();hip=P[:,J['Hips']]/H*1.55;Q={n:P[:,J[m]]/H*1.55 for n,m in(('RH','RightHand'),('LH','LeftHand'),('RF','RightFoot'),('LF','LeftFoot'),('C','Spine1'))}
    if mirror:
        S=np.diag([-1.,1,1]);W=S@W@S;W=W[:,[0,1,2,3,7,8,9,4,5,6,13,14,15,10,11,12]];hip=hip*[-1,1,1];Q={k:v*[-1,1,1] for k,v in Q.items()};Q['RH'],Q['LH'],Q['RF'],Q['LF']=Q['LH'],Q['RH'],Q['LF'],Q['RF']
    return W,hip,Q
def clip(s,f,limb,a,b,mirror=False,yaw=None):
    W,hip,Q=retarget(s,mirror);h=hip[f]
    if mirror:limb={'R':'L','L':'R'}[limb[0]]+limb[1]
    d=Q[limb][f]-(Q['C'][f] if limb[1]=='H' else h);y=np.arctan2(d[0],d[2]) if yaw is None else yaw
    T=ry(-y);i=np.clip(np.arange(f-a,f+b+1),0,len(W)-1);W=T@W[i];p=(hip[i]-h)@T.T;n=len(i);u=np.linspace(0,1,n)[:,None];p=p-(p[:1]*(1-u)+p[-1:]*u)+0;p-=p[min(a,n-1)];p=np.clip(p*[.6,0,.6],-.22,.22)
    L=W.copy()
    for k in range(16):
        if PAR[k]>=0:L[:,k]=np.swapaxes(W[:,PAR[k]],-1,-2)@W[:,k]
    q=quat(L)
    for t in range(1,n):sg=np.sign((q[t]*q[t-1]).sum(-1));sg[sg==0]=1;q[t]*=sg[:,None]
    return q,p,a,y
def loop(s,near,limb,L0=70,L1=150,mirror=False,rng=None):
    W,hip,Q=retarget(s,mirror);qw=W.reshape(len(W),-1);v=G(np.abs(np.gradient(qw,axis=0)).sum(1),6);best=(1e9,0,0);reach=np.maximum(*[np.linalg.norm(Q[h]-Q['C'],axis=1) for h in('LH','RH')]);hv=np.maximum(*[np.linalg.norm(np.gradient(G(Q[h]-hip,1.2,axis=0),axis=0),axis=1)*60 for h in('LH','RH')]);r=rng or(0,len(W)-L1-1)
    for i in range(r[0],min(r[1],len(W)-L1-1),3):
        for n in range(L0,L1,4):
            if reach[i:i+n+15].max()>.52 or hv[i:i+n+15].max()>1.9:continue # a stance must never contain a punch
            c=np.abs(qw[i]-qw[i+n]).sum()+.012*v[i:i+n].max()*n**.0*60
            if c<best[0]:best=(c,i,n)
    _,i,n=best;q,p,_,y=clip(s,near,limb,0,1,mirror);q,p,_,_=clip(s,i,limb,0,n+14,mirror,yaw=y);x=14 # cross-fade the seam
    for t in range(x):
        k=t/x;k=k*k*(3-2*k);a=q[n+t];b=q[t];sg=np.sign((a*b).sum(-1));m=a*sg[:,None]*(1-k)+b*k;q[t]=m/np.linalg.norm(m,axis=-1,keepdims=True);p[t]=p[n+t]*(1-k)+p[t]*k
    print('loop',s,i,n,round(best[0],2),'reach %.2f hand speed %.1f'%(reach[i:i+n+15].max(),hv[i:i+n+15].max()));return q[:n],p[:n]*.6,0,0
BIND=np.array([[0,1.,0],[0,1.14,0],[0,1.34,0],[0,1.6,0],[.232,1.51,0],[.232,1.22,0],[.232,.95,0],[-.232,1.51,0],[-.232,1.22,0],[-.232,.95,0],[.1,.97,0],[.1,.53,0],[.1,.09,0],[-.1,.97,0],[-.1,.53,0],[-.1,.09,0]])
RAD=np.array([.13,.12,.13,.12,.09,.05,.06,.09,.05,.06,.10,.07,.075,.10,.07,.075])
def acro(s,f,a,b,face,mirror=False):
    # flips and rolls: real height above the floor in p.y, real distance travelled in p.z
    W,hip,Q=retarget(s,mirror);i=np.clip(np.arange(f-a,f+b+1),0,len(W)-1);W=W[i];hp=hip[i];n=len(i);nm,R,P,off,par=load(s);J={m:k for k,m in enumerate(nm)};H=np.median(P[:,J['Head'],1])-P[:,J['LeftToeBase'],1].min();raw=np.stack([P[i][:,J[m],1] for m in SRC],1)/H*1.55;fl=np.percentile(np.minimum(P[:,J['LeftFoot'],1],P[:,J['RightFoot'],1])/H*1.55,4)
    if face:h=W[:6,0].mean(0)[:,2];y=np.arctan2(h[0],h[2])
    else:d=hp[-1]-hp[0];y=np.arctan2(d[0],d[2])
    T=ry(-y);W=T@W;p=(hp-hp[0])@T.T;dirn=p[-1]*[1,0,1];tr=np.linalg.norm(dirn);u=dirn/tr;sdist=G(np.maximum.accumulate((p@u)),2,mode='nearest');sdist-=sdist[0]
    X=np.zeros((n,16,3))
    for k in range(16):
        X[:,k]=BIND[0] if k==0 else X[:,PAR[k]]+(W[:,PAR[k]]@(BIND[k]-BIND[PAR[k]]))
    low=(X[:,:,1]-RAD).min(1);clr=np.clip((raw-fl-RAD+.075).min(1),0,None);hy=G(clr-low,1.5,mode='nearest');L=W.copy()
    for k in range(16):
        if PAR[k]>=0:L[:,k]=np.swapaxes(W[:,PAR[k]],-1,-2)@W[:,k]
    q=quat(L)
    for t in range(1,n):sg=np.sign((q[t]*q[t-1]).sum(-1));sg[sg==0]=1;q[t]*=sg[:,None]
    print('acro',s,f,'mirrored' if mirror else '','travel %.2f m in %.2f s, heading x %.2f z %.2f, highest %.2f'%(tr,n/60,u[0],u[2],hy.max()));return q,np.stack([0*hy,hy,sdist/2],-1),0,0 # halved to fit 16 bits
# name -> capture, contact frame, striking limb, frames before and after contact, mirrored
C=[('JAB','14_01',497,'LH',12,22),('CROSS','13_17',119,'RH',13,24),('HOOK','14_02',2232,'RH',15,26,True),('ROUND','135_07',58,'RF',19,32),('BUTTERFLY','88_06',37,'LF',24,30),('UPPER','13_17',659,'RH',26,30),('CRESCENT','90_07',349,'LF',30,34),('FLYSIDE','75_16',120,'RF',18,26),
('SIDE','135_11',303,'RF',19,30),('FRONT','135_04',187,'RF',19,28),('JAB2','143_23',114,'LH',12,18),('CROSS2','17_10',827,'RH',13,24),('OVERHAND','14_01',1425,'RH',18,24),
('SWING','124_07',508,'RH',30,34),('SWINGB','124_07',168,'RH',30,34,True),('HEAVE','17_10',1085,'RH',26,30),('HEAVEB','17_10',1085,'RH',26,30,True),('LUNGE','135_09',152,'RH',30,34),('SLASH','14_03',1788,'RH',18,26),('SLASHB','14_03',1788,'RH',18,26,True)]
D=[]
E=[('ROLL','127_23',45,22,46,0),('DASH','127_37',127,26,20,0),('BACKFLIP','88_01',35,19,22,1),('SIDEL','90_08',106,18,22,1),('SIDER','90_08',106,18,22,1,True),('AERIAL','88_07',28,14,22,0),('STOP','127_05',62,18,30,0)]
if __name__=='__main__':
    out=[clip(*c[1:6],mirror=len(c)>6) for c in C];out.append(loop('13_17',119,'RH',60,130));out.append(loop('13_17',119,'RH'));out+=[clip(*c[1:6],mirror=len(c)>6) for c in D]+[acro(*c[1:]) for c in E]
    with open(sys.argv[1],'wb') as f:
        f.write(struct.pack('<I',len(out)))
        for q,p,a,_ in out:f.write(struct.pack('<II',len(q),a));f.write(np.concatenate([np.round(np.clip(q,-1,1)*32767),np.zeros((len(q),0,4))],1).astype('<i2').tobytes());f.write((p*10000).round().astype('<i2').tobytes())
    print([(c[0],len(o[0])) for c,o in zip(C+[('GUARD',),('GUARD2',)]+D+E,out)]);print(open(sys.argv[1],'rb').seek(0,2),'bytes')
