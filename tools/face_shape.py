# Builds a head from the measured portrait: geometry in metres, facing +Z, plus projection data for the painted skin.
import numpy as np,json
from scipy.interpolate import RBFInterpolator,CubicSpline
from scipy.ndimage import zoom,gaussian_filter
from skimage.measure import marching_cubes
from PIL import Image
L=np.load('lm_1.npy');P=np.c_[L[:,0],-L[:,1],-L[:,2]]
S=.150/np.linalg.norm(P[234]-P[454]);C=P[[234,454]].mean(0);P=(P-C)*S
# undo the raised chin and any tilt
r=(P[454]-P[234]);r/=np.linalg.norm(r);u=P[10]-P[152];u-=r*(u@r);u/=np.linalg.norm(u);f=np.cross(r,u);R=np.array([r,u,f]);Q=P@R.T
print('pitch deg',np.degrees(np.arcsin(f[1])),'width',np.ptp(Q[:,0]),'height',Q[10,1]-Q[152,1])
Q=(Q+Q[[0]]*0);np.save('q.npy',Q)
def proj(p):q=(p@R)/S+C;return np.c_[q[:,0],-q[:,1]] # model point -> portrait pixel
def unproj(px,z):  # portrait pixel -> model point on the plane Z=z
    a=(np.array([px[0],-px[1],0.])-C)*S;d=np.array([0,0,1.]);a=R@a;d=R@d;return a+d*((z-a[2])/d[2])
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
face=[i for i in range(468)];eye=set(range(0))
import mediapipe as mp
fm=mp.solutions.face_mesh;lips=set(sum([list(e) for e in fm.FACEMESH_LIPS],[]));eyes=set(sum([list(e) for e in fm.FACEMESH_LEFT_EYE|fm.FACEMESH_RIGHT_EYE],[]));oval=set(sum([list(e) for e in fm.FACEMESH_FACE_OVAL],[]))
# normals from the tessellation
E=list(fm.FACEMESH_TESSELATION);nb={i:set() for i in range(468)}
for a,b in E:nb[a].add(b);nb[b].add(a)
T=set()
for a in nb:
    for b in nb[a]:
        for c in nb[a]&nb[b]:T.add(tuple(sorted((a,b,c))))
T=np.array(list(T));n=np.zeros((468,3));fn=np.cross(Q[T[:,1]]-Q[T[:,0]],Q[T[:,2]]-Q[T[:,0]]);out=Q[T].mean(1)-np.array([0,0,-.06]);fn*=np.sign((fn*out).sum(1))[:,None]
for k in range(3):np.add.at(n,T[:,k],fn)
n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-9
use=[i for i in range(468) if i not in eyes];fp,fnn=Q[use],n[use]
ytop=Q[10,1];chin=Q[152,1];H=ytop-chin;zf=Q[10,2];W=.0790
cc=np.array([0,ytop-.004,zf-.0935]);ra=np.array([W,.0740,.0920]);print('ytop',ytop,'chin',chin,'zf',zf,'cranium top',cc[1]+ra[1])
g=(np.arange(420)+.5)/420;th=np.arccos(1-2*g);ph=np.pi*(1+5**.5)*np.arange(420);d=np.c_[np.sin(th)*np.cos(ph),np.cos(th),np.sin(th)*np.sin(ph)]
cp=cc+d*ra;cn=d/ra;cn/=np.linalg.norm(cn,axis=1,keepdims=True)
k=((cp[:,1]>ytop+.014)|(cp[:,2]<zf-.075))&((cp[:,1]>ytop-.040)|((cp[:,2]<zf-.150)&(cp[:,1]>ytop-.046)));cp,cn=cp[k],cn[k]
np_,nn_=[],[]
for y in np.linspace(chin-.075,chin+.075,12):
    for a in np.arange(26)*2*np.pi/26:
        v=np.array([np.sin(a),0,np.cos(a)]);c=np.array([0,y,zf-.112+.03*np.clip(y-chin,0,1)]);p=c+v*np.array([.0630,0,.0610])
        if y>chin-.020 and v[2]>(-.15 if y<chin+.02 else -.62):continue
        np_.append(p);nn_.append(v)
X=np.r_[fp,cp,np.array(np_)];Nn=np.r_[fnn,cn,np.array(nn_)];h=.006
Y=np.r_[np.zeros(len(X)),np.full(len(X),-h),np.full(len(X),h)];XX=np.r_[X,X-Nn*h,X+Nn*h];XX,ix=np.unique(XX.round(6),axis=0,return_index=True)
rb=RBFInterpolator(XX,Y[ix],kernel='linear',smoothing=6e-5,neighbors=60)
lo=np.array([-.125,chin-.085,zf-.225]);hi=np.array([.125,ytop+.10,zf+.065]);gs=.0042;ax=[np.arange(a,b,gs) for a,b in zip(lo,hi)];G=np.stack(np.meshgrid(*ax,indexing='ij'),-1).reshape(-1,3)
D=rb(G).reshape([len(a) for a in ax]);D=gaussian_filter(D,.75);z=3;D=zoom(D,z,order=3);sp=[(len(a)-1)*gs/(m-1) for a,m in zip(ax,D.shape)]
gx=[lo[i]+np.arange(D.shape[i])*sp[i] for i in range(3)];GX,GY,GZ=np.meshgrid(*gx,indexing='ij')
def ell(c,r,M=None):
    p=np.stack([np.abs(GX)-c[0],GY-c[1],GZ-c[2]],-1);p=p if M is None else p@np.array(M).T;q=p/np.array(r);a=np.linalg.norm(q,axis=-1);return a*(a-1)/(np.linalg.norm(q/np.array(r),axis=-1)+1e-9)
def smin(a,b,k):h=np.maximum(k-abs(a-b),0)/k;return np.minimum(a,b)-h*h*k*.25
smax=lambda a,b,k:-smin(-a,-b,k)
# ears, placed from the portrait
et,eb=unproj((1062,628),zf-.085),unproj((1060,806),zf-.085);ey=(et[1]+eb[1])/2;eh=(et[1]-eb[1])/2;ex=(abs(unproj((1068,700),zf-.085)[0])+abs(unproj((522,700),zf-.085)[0]))/2;print('ear',ex,ey,eh)
a=.42;M=[[np.cos(a),0,np.sin(a)],[0,1,0],[-np.sin(a),0,np.cos(a)]];e0=np.array([ex-.004,ey,zf-.088])
ear=ell(e0,[.0088,eh,.0215],M);ear=smin(ear,ell(e0+[-.002,-eh*.78,.006],[.0070,.0110,.0105],M),.008);ear=smax(ear,-ell(e0+[.0095,.004,.0005],[.0105,eh*.70,.0142],M),.003);ear=smin(ear,ell(e0+[.0028,-.002,.0130],[.0050,.0085,.0050],M),.004);ear=smin(ear,ell(e0+[.0015,.006,-.0030],[.0026,eh*.50,.0040],M),.004)
def cone(a,b,ra,rb):
    p=np.stack([np.abs(GX),GY,GZ],-1);a=np.array(a);b=np.array(b);d=b-a;t=np.clip(((p-a)@d)/(d@d),0,1);return np.linalg.norm(p-a-t[...,None]*d,axis=-1)-(ra+(rb-ra)*t)
gl,gr=unproj((583,862),zf-.082),unproj((1020,858),zf-.082);gw=(abs(gl[0])+abs(gr[0]))/2;gy=(gl[1]+gr[1])/2;print('jaw corner half width',gw,'y',gy)
gw=.0655;gy=chin+.040;jaw=cone([gw-.0085,gy,zf-.078],[.0230,chin+.0110,zf-.016],.0085,.0105);jaw=smin(jaw,cone([gw-.0085,gy,zf-.078],[.0615,ey-.006,zf-.080],.0085,.0100),.008);D=smin(D,jaw,.013)
D=smin(D,ear,.010)
v,f,_,_=marching_cubes(D,0,spacing=sp);v+=lo;f=f[:,::-1]
fnv=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]);N=np.zeros_like(v)
for k in range(3):np.add.at(N,f[:,k],fnv)
N/=np.linalg.norm(N,axis=1,keepdims=True)+1e-12
if (N*(v-v.mean(0))).sum(1).mean()<0:N=-N;f=f[:,::-1]
view=R@np.array([0,0,1.]);print('verts',len(v))
np.savez('head.npz',v=v,f=f,N=N,uv=proj(v),face=(N@view),R=R,S=S,C=C,zf=zf,ytop=ytop,chin=chin,ear=e0)
