import bpy,numpy as np,sys;from PIL import Image
D=sys.argv[1]
def rd(n,raw):
    i=bpy.data.images.load(D+'/'+n);i.colorspace_settings.name='Non-Color';w,h=i.size;a=np.empty(w*h*4,np.float32);i.pixels.foreach_get(a);a=a.reshape(h,w,4)[::-1]
    c=a[...,0];return (c if raw else np.where(c<.04045,c/12.92,((np.maximum(c,0)+.055)/1.055)**2.4)),a[...,3]
k,m=rd('key.png',0);a,_=rd('amb.png',0);d,_=rd('dist.png',1)
print(k[m>.9].max(),np.percentile(d[m>.9],[1,50,99]))
b=np.where(m>.5,np.sqrt(np.clip(d,0,1))*.88,1.);im=np.stack([np.clip(k,0,1),np.clip(a,0,1),b],-1)
Image.fromarray((im*255+.5).astype(np.uint8)).save(sys.argv[2],quality=88,subsampling=0,optimize=True)
