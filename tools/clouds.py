# Tileable cloud sheet seen from below: r = thickness, g = moonlight that gets through towards the viewer
import numpy as np;from PIL import Image;from scipy.ndimage import map_coordinates as mc,gaussian_filter as G
N=1024;rng=np.random.default_rng(21);k=np.fft.fftfreq(N)*N;fx,fy=np.meshgrid(k,k)
def noise(b,s,sx=1,sy=1):
    r=np.hypot(fx*sx,fy*sy);a=np.where(r>=b,1/np.maximum(r,1)**s*np.exp(-(r/300)**2),0);n=np.fft.ifft2(np.fft.fft2(rng.standard_normal((N,N)))*a).real;return n/n.std()
y,x=np.mgrid[0:N,0:N]
def warp(a,amt,b=3):w1=noise(b,2.4);w2=noise(b,2.4);return mc(a,[(y+w1*amt)%N,(x+w2*amt)%N],order=1,mode='wrap')
base=warp(noise(2,1.75,1,.55),26);bil=0
for b,w in((5,.55),(11,.33),(23,.2),(47,.11)):bil=bil+w*(1-2*np.abs(noise(b,2.2)))
d=base*.75+warp(bil,14,5)*.62+.34;th=np.clip(d,0,None);th=1-np.exp(-th*1.35)
# march towards the light through the sheet
L=np.zeros((N,N));dx,dy=.67,.74
for i in range(1,26):s=(i**1.25)*1.35;L+=np.roll(np.roll(th,int(-dy*s),0),int(-dx*s),1)*.115
self_=th*1.7;tr=np.exp(-L*1.15)*.75+np.exp(-L*.28)*.25;pw=1-np.exp(-self_*2.2);lit=tr*(.30+.70*pw)*np.exp(-self_*.55)*2.1
g=G(d,2.2,mode='wrap');gr=np.roll(np.roll(g,4,0),4,1)-np.roll(np.roll(g,-4,0),-4,1);lit=lit*np.clip(.78+gr*1.5,.25,1.5)
im=np.stack([th,np.clip(lit,0,1),0*th],-1);Image.fromarray((np.clip(im,0,1)*255).astype(np.uint8)).save('cloud.png')
print(np.percentile(th,[5,50,95]),np.percentile(lit,[5,50,95,99]))
c=np.array([.55,.75,1.05])*(lit*th)[...,None]+np.array([.02,.035,.06])*(1-th*.4)[...,None];Image.fromarray((np.clip(c*1.2,0,1)**(1/2.2)*255).astype(np.uint8)).save('cv.png')
