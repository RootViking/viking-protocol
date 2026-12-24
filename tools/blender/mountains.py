# Mountain ring around the arenas. One panorama, three grey channels: key light, sky light, distance (255 = open sky). The game colours it per arena.
import bpy,numpy as np,math,sys
from scipy.ndimage import gaussian_filter as G,map_coordinates as mc
W=int(sys.argv[1]) if len(sys.argv)>1 else 1024;SP=int(sys.argv[2]) if len(sys.argv)>2 else 16
bpy.ops.wm.read_factory_settings(use_empty=True);rng=np.random.default_rng(7)
N=2048 if W>9000 else 1280;L=5200.;k=np.fft.fftfreq(N)*N;fx,fy=np.meshgrid(k,k);r=np.hypot(fx,fy)
def noise(b,s,o=9):
    a=np.where((r>=b)&(r<b*2**o),1/np.maximum(r,1)**s,0);n=np.fft.ifft2(np.fft.fft2(rng.standard_normal((N,N)))*a).real;return n/n.std()
def ridged(b,o=8):
    h=np.zeros((N,N));w=1.;amp=1.
    wx=noise(2,2.2)*N*.010;wy=noise(2,2.2)*N*.010;yy,xx=np.mgrid[0:N,0:N]
    for i in range(o):
        n=noise(b*2**i,2.4,2);n=mc(n,[(yy+wy)%N,(xx+wx)%N],order=1,mode='wrap');q=(1-np.abs(n)/1.6).clip(0)**2;h+=q*amp*w;w=np.clip(q*1.7,0,1);amp*=.49
    return h
h=ridged(4,8);h=(h-h.min())/np.ptp(h)
# erosion: gullies carved by moving water, then talus
H=h*1.;
for it in range(60):
    gy,gx=np.gradient(H);s=np.hypot(gx,gy);f=G(noise(24,1.1,4),1);H-=.00035*np.clip(s*N/14,0,2)*(1+.8*f)
    if it%6==5:H=H*.93+G(H,1.0,mode='wrap')*.07
y,x=np.mgrid[0:N,0:N];X=(x/N-.5)*L;Y=(y/N-.5)*L;R=np.hypot(X,Y);A=np.arctan2(Y,X)
ring=np.clip((R-480)/1100,0,1);ring=ring*ring*(3-2*ring);env=.55+.45*np.sin(A*3+1.1)*np.sin(A*2-.7)+.25*np.sin(A*5+2.)
Z=(np.clip(H,0,2)**1.12)*ring*(270+560*env)+ring*30-55
v=np.stack([X,Y,Z],-1).reshape(-1,3).astype(np.float32);i=np.arange(N*N).reshape(N,N);f=np.stack([i[:-1,:-1],i[:-1,1:],i[1:,1:],i[1:,:-1]],-1).reshape(-1,4)
me=bpy.data.meshes.new('m');me.vertices.add(len(v));me.vertices.foreach_set('co',v.ravel());me.loops.add(f.size);me.loops.foreach_set('vertex_index',f.ravel());me.polygons.add(len(f));me.polygons.foreach_set('loop_start',np.arange(0,f.size,4));me.polygons.foreach_set('use_smooth',np.ones(len(f),bool));me.update();o=bpy.data.objects.new('m',me);bpy.context.scene.collection.objects.link(o)
m=bpy.data.materials.new('r');m.use_nodes=True;t=m.node_tree;b=next(q for q in t.nodes if q.type=='BSDF_PRINCIPLED');new=t.nodes.new;ln=t.links.new
geo=new('ShaderNodeNewGeometry');sep=new('ShaderNodeSeparateXYZ');ln(geo.outputs['Normal'],sep.inputs[0]);pos=new('ShaderNodeSeparateXYZ');ln(geo.outputs['Position'],pos.inputs[0])
nz=new('ShaderNodeTexNoise');nz.inputs['Scale'].default_value=.024;nz.inputs['Detail'].default_value=9;nz.inputs['Roughness'].default_value=.66;ln(geo.outputs['Position'],nz.inputs['Vector'])
def ma(op,a,b_):
    q=new('ShaderNodeMath');q.operation=op
    for j,z in enumerate((a,b_)):
        if hasattr(z,'links'):ln(z,q.inputs[j])
        else:q.inputs[j].default_value=z
    return q.outputs[0]
sn=ma('ADD',ma('ADD',sep.outputs[2],ma('MULTIPLY',ma('SUBTRACT',nz.outputs[0],.5),.75)),ma('MULTIPLY',pos.outputs[2],.00030));rp=new('ShaderNodeValToRGB');rp.color_ramp.elements[0].position=.45;rp.color_ramp.elements[1].position=.67;rp.color_ramp.elements[0].color=(.085,.085,.085,1);rp.color_ramp.elements[1].color=(.80,.80,.80,1);ln(sn,rp.inputs[0]);ln(rp.outputs[0],b.inputs['Base Color']);b.inputs['Roughness'].default_value=1.
bp=new('ShaderNodeBump');bp.inputs['Strength'].default_value=.9;bp.inputs['Distance'].default_value=11;ln(nz.outputs[0],bp.inputs['Height']);ln(bp.outputs[0],b.inputs['Normal']);me.materials.append(m)
S=bpy.context.scene;S.render.engine='CYCLES';S.cycles.samples=SP;S.cycles.use_denoising=True;S.cycles.max_bounces=2;S.render.threads_mode='FIXED';S.render.threads=3
c=bpy.data.cameras.new('c');co=bpy.data.objects.new('c',c);S.collection.objects.link(co);S.camera=co;co.location=(0,0,8);co.rotation_euler=(math.pi/2,0,0);c.type='PANO';c.panorama_type='EQUIRECTANGULAR';c.latitude_min=math.radians(-4);c.latitude_max=math.radians(31);c.clip_end=9000
S.render.resolution_x=W;S.render.resolution_y=W*5//32;S.view_settings.view_transform='Standard';S.render.film_transparent=True;S.render.image_settings.file_format='PNG';S.render.image_settings.color_mode='RGBA';S.render.image_settings.color_depth='16'
w=bpy.data.worlds.new('w');S.world=w;w.use_nodes=True;bg=next(q for q in w.node_tree.nodes if q.type=='BACKGROUND')
# game light direction (.42,.8,.46) in x-left,y-up,z-forward, lowered so that the ridges are raked
su=bpy.data.lights.new('s','SUN');so=bpy.data.objects.new('s',su);S.collection.objects.link(so);from mathutils import Vector
so.rotation_euler=Vector((.42,-.46,.36)).to_track_quat('Z','Y').to_euler();su.angle=.02
def shot(n):S.render.filepath=n;bpy.ops.render.render(write_still=True)
import os;O=os.getcwd()
su.energy=3.2;bg.inputs[1].default_value=0;shot(O+'/key.png');su.energy=0;bg.inputs[0].default_value=(1,1,1,1);bg.inputs[1].default_value=1.;shot(O+'/amb.png')
# distance as an emission
em=new('ShaderNodeEmission');cd=new('ShaderNodeCameraData');ln(ma('MULTIPLY',cd.outputs['View Distance'],1/3600.),em.inputs[0]);ln(em.outputs[0],next(q for q in t.nodes if q.type=='OUTPUT_MATERIAL').inputs[0]);bg.inputs[1].default_value=0;S.cycles.samples=8;S.cycles.use_denoising=False;S.view_settings.view_transform='Raw';shot(O+'/dist.png')
