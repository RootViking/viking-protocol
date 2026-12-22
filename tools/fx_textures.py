# Paints the particle textures used by the Effekseer effects (original artwork, generated).
import numpy as np,os
from PIL import Image
from scipy.ndimage import gaussian_filter as G,map_coordinates
rng=np.random.default_rng(7);O=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../assets/fx/')
def grid(n):y,x=np.mgrid[0:n,0:n]/(n-1)*2-1;return x,y,np.hypot(x,y),np.arctan2(y,x)
def save(d,name,a,rgb=(1,1,1)):
    a=np.clip(a,0,1);im=np.zeros(a.shape+(4,));im[...,:3]=np.array(rgb);im[...,3]=a;im[...,:3]*=a[...,None];Image.fromarray((im*255).astype(np.uint8)).save(f'{O}{d}/Texture/{name}.png',optimize=True)
def noise(n,oct=5,s=.5):
    r=np.zeros((n,n))
    for o in range(oct):r+=G(rng.standard_normal((n,n)),n/2**(o+2.2),mode='wrap')*2**(-o*s)*n/2**(o+2.2)
    return (r-r.min())/np.ptp(r)
def edge(x,y):return np.clip((1-np.maximum(abs(x),abs(y)))*5,0,1)
n=128;x,y,r,a=grid(n);soft=np.clip(1-r,0,1)**2;hard=np.clip((1-r)*6,0,1)*.6+np.clip(1-r,0,1)**3
def bolt(w,h,wd,br=2):
    im=np.zeros((h,w))
    for b in range(br+1):
        p=w/2;t0=0 if b==0 else rng.integers(h//5,h//2);dr=0 if b==0 else rng.choice([-1,1])*w*.004
        for i in range(t0,h):p+=rng.normal(0,w*.016)+dr-(p-w/2)*.02*(b==0);q=np.arange(w);im[i]=np.maximum(im[i],np.exp(-((q-p)/(wd*(1 if b==0 else .5)))**2)*(1-(i-t0)/h if b else 1))
    return np.clip(im+G(im,wd*2.2)*1.2,0,1)
for d in 'ab':save(d,'Particle01',soft+np.exp(-(r/.12)**2)*.7)
save('c','Particle_Soft',soft);save('c','Particle_Hard',hard)
n=256;x,y,r,a=grid(n);N=noise(n);ra=np.array([rng.random() for _ in range(64)]);sp=np.interp((a+np.pi)/(2*np.pi)*63,np.arange(64),ra)
burst=np.clip(1-r/(.35+.65*sp),0,1)**1.4+np.exp(-(r/.16)**2);save('a','burst02_red',burst*edge(x,y),(1,.55,.25));save('c','Burst_1',burst*edge(x,y));save('c','Burst_2',np.clip(1-r/(.3+.6*np.roll(sp,40)),0,1)**1.2*(.5+.8*N)*edge(x,y))
save('a','clockHand',np.exp(-(x/(.05*(1-abs(y))+.004))**2)*np.clip(1-abs(y),0,1));save('a','actionlines',np.clip(np.interp((a+np.pi)/(2*np.pi)*255,np.arange(256),rng.random(256)**3)*np.clip((r-.25)*2,0,1)*np.clip((1-r)*3,0,1)*1.6,0,1))
save('a','LaserMain02',np.exp(-(y/.22)**2)*(.75+.35*N));save('a','Thunder01',bolt(256,256,3));save('c','Thunder_Bold',bolt(256,256,7));save('c','Thunder_Thin',bolt(256,256,2.4,3))
ring=lambda c,w:np.exp(-((r-c)/w)**2);save('b','AuroraRing',ring(.72,.13)*(.4+.9*N)*edge(x,y));save('b','Shock_wave_ring004',ring(.84,.045)+ring(.76,.13)*.4);save('c','Shockwave',(ring(.85,.05)+ring(.70,.16)*.35)*(.7+.5*N))
smoke=np.clip((noise(n)*1.5-.42),0,1)*np.clip((1-r)*2.0,0,1)**1.2;save('c','Smoke',smoke);save('b','Fog001',smoke*.8);save('b','Photon',np.clip(np.exp(-(x*y/.004)**2*8)*np.clip(1-r,0,1)**2+np.exp(-(r/.12)**2),0,1))
f=noise(n);yy=(y+1)/2;fire=np.clip(1.5*(f-.32)-abs(x)*.8+(yy-.45)*1.2,0,1)*np.clip((1-r)*3,0,1);save('c','Fire',fire,(1,.8,.5));save('c','Glass',np.clip(1-abs(x*1.7+y*.4)-abs(y*.9),0,1)**.5);save('c','ExperimentalBlur',np.clip(1-r,0,1)**1.3*(.6+.6*noise(n)));save('c','Wind',np.clip(map_coordinates(N,[(r*n/2)%n,((a/(2*np.pi)*3)%1)*n],order=1,mode='wrap')*1.7-.7,0,1)*np.clip((1-r)*3,0,1)*np.clip(r*2,0,1))
