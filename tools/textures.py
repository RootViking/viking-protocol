# Generates the tileable material set. Each JPEG is grey: left half colour detail, right half height. Original work, no sources.
import numpy as np,os
from PIL import Image
from scipy.ndimage import gaussian_filter as G,map_coordinates as mc
from scipy.spatial import cKDTree
N=1024;rng=np.random.default_rng(11);O=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../web/tex/');os.makedirs(O,exist_ok=True);y,x=np.mgrid[0:N,0:N]/N
def fbm(b,o=7,s=.5,sx=1,sy=1):
    k=np.fft.fftfreq(N)*N;fx,fy=np.meshgrid(k*sx,k*sy);r=np.hypot(fx,fy);a=np.where((r>=b)&(r<b*2**o),1/np.maximum(r,1)**(1+s),0);n=np.fft.ifft2(np.fft.fft2(rng.standard_normal((N,N)))*a).real;return n/n.std()
nz=lambda a:(a-a.min())/np.ptp(a)
def warp(a,k,b=3):return mc(a,[(y*N+fbm(b,4)*k)%N,(x*N+fbm(b,4)*k)%N],order=1,mode='wrap')
def cells(n):
    p=rng.random((n,2));q=np.concatenate([p+[i,j] for i in(-1,0,1) for j in(-1,0,1)]);d,i=cKDTree(q).query(np.c_[y.ravel(),x.ravel()],k=2);return d[:,0].reshape(N,N),(d[:,1]-d[:,0]).reshape(N,N),(i[:,0]%n).reshape(N,N)
def save(n,c,h):Image.fromarray((np.clip(np.c_[c,h],0,1)*255).astype(np.uint8)).save(O+n+'.jpg',quality=80,optimize=True);print(n,os.path.getsize(O+n+'.jpg')//1024,'KB')
# hewn stone: broken facets, chisel strokes, pits and fine cracks
d,e,i=cells(150);t=rng.random((150,3))-.5;fac=t[i,0]*.6+((x*13)%1*0)+t[i,1]*d*9;fac=warp(G(fac,2.2,mode='wrap'),14)
ch=np.sin((x*46+y*15+fbm(3,4)*.55)*2*np.pi)*np.clip(fbm(4,3)*.6,0,1);pit=np.clip(fbm(60,3)-1.15,0,2);d2,e2,_=cells(16);crk=np.exp(-(warp(e2,26,5)/.0045)**2)*np.clip(fbm(3,3)*.9,0,1)
h=nz(fac)*.62+nz(fbm(4,7,.35))*.34+ch*.030-pit*.075-crk*.24;h=nz(h);c=.50+.13*(h-G(h,14,mode='wrap'))*4+.060*fbm(2,5)+.040*fbm(40,4)-pit*.10-crk*.24+.05*np.clip(fbm(9,5)-.7,0,2);save('stone',c,h)
# flagstone: foot-worn, smoother, with grit, scratches and stains
h=nz(fbm(3,7,.55))*.7;pit=np.clip(fbm(80,3)-1.25,0,2);d2,e2,_=cells(11);crk=np.exp(-(warp(e2,30,5)/.0035)**2)*np.clip(fbm(2,3)*.8+.1,0,1);sc=np.zeros((N,N))
for _ in range(260):
    a=rng.uniform(0,np.pi);L=rng.integers(20,160);p=rng.random(2)*N;k=np.arange(L);sc[((p[0]+np.sin(a)*k)%N).astype(int),((p[1]+np.cos(a)*k)%N).astype(int)]=rng.uniform(.4,1)
sc=G(sc,.8,mode='wrap')*2;h=nz(h-pit*.10-crk*.22-sc*.05+.03*fbm(50,3));c=.50+.075*fbm(2,6)+.045*fbm(50,3)-pit*.10-crk*.26+sc*.08-.13*np.clip(fbm(3,4)-.6,0,2);save('floor',c,h)
# oak planks: grain along x, knots, gaps, nails
P=5;pl=np.floor(y*P).astype(int)%P;off=rng.random(P)[pl];u=(x+off)%1;v=(y*P)%1;ring=np.zeros((N,N));kn=np.zeros((N,N))
for k in range(9):
    a,b=rng.random(2);dx=(x-a+.5)%1-.5;dy=(y-b+.5)%1-.5;r=np.hypot(dx*1.0,dy*2.6);kn+=np.exp(-(r/.016)**2);ring+=.5*np.exp(-(r/.055)**2)
gr=fbm(3,8,.25,1,.035);gr2=fbm(10,6,.1,1,.02);band=np.sin((v*7+fbm(2,4,.6,1,.12)*.75+ring*5+off*9)*2*np.pi);gap=np.exp(-(np.minimum(v,1-v)/.022)**2);nail=np.zeros((N,N))
for p in range(P):
    for s in(.04,.54):
        for w in(.25,.75):dx=(x-s+.5)%1-.5;dy=y-(p+w)/P;nail=np.maximum(nail,np.exp(-(np.hypot(dx,dy)/.0065)**4))
h=nz(.45+.10*band+.055*gr+.030*gr2-kn*.10+.05*(rng.random(P)[pl]))*1.;h=np.clip(h*(1-gap*.95),0,1)-nail*.10;c=.50+.10*band+.050*gr+.045*gr2-kn*.24-gap*.36+.11*(rng.random(P)[pl]-.5)-nail*.30-.08*np.clip(fbm(3,4)-.5,0,2);save('wood',c,h)
# beaten metal: hammer dents, scratches, corrosion
d,e,i=cells(420);dent=warp(G(d*d*420,1.5,mode='wrap'),5);sc=np.zeros((N,N))
for _ in range(700):
    a=rng.normal(.3,.5);L=rng.integers(15,220);p=rng.random(2)*N;k=np.arange(L);sc[((p[0]+np.sin(a)*k)%N).astype(int),((p[1]+np.cos(a)*k)%N).astype(int)]=rng.uniform(.3,1)
sc=G(sc,.7,mode='wrap')*2;rust=np.clip(fbm(4,7,.3)-.35,0,2);h=nz(nz(dent)*.55+.18*nz(fbm(5,6))-rust*.05*nz(fbm(60,3))-sc*.06);c=.52+.05*fbm(3,6)+sc*.16-rust*.17-.10*(nz(dent)-.5);save('metal',c,h)
