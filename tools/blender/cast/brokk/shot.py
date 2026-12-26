import sys,math,bpy,time;from mathutils import Vector
import addon_utils
a=sys.argv[1:];bpy.ops.wm.open_mainfile(filepath=__import__('os').environ.get('WHO','warden')+'.blend');addon_utils.enable('cycles',default_set=True);s=bpy.context.scene
name,yaw,ty,dist,lens,w,h,sp=a[0],*map(float,a[1:8]);s.render.engine='CYCLES';s.cycles.samples=int(sp);s.cycles.max_bounces=5
try:s.cycles.use_denoising=True
except Exception as e:print(e)
s.render.resolution_x=int(w);s.render.resolution_y=int(h);s.render.threads_mode='FIXED';s.render.threads=2;s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast';s.view_settings.exposure=.75
W=bpy.data.worlds.new('w');s.world=W;W.use_nodes=True;W.node_tree.nodes['Background'].inputs[0].default_value=(.012,.015,.020,1)
# stance: lower the raised arms about the shoulders, like the game does
import numpy as np,sys
sys.path.insert(0,'.');import bodies
WHO=__import__('os').environ.get('WHO','warden')
dg=bpy.context.evaluated_depsgraph_get();TH=math.radians(48);K=TH*.72
PV=(0.,.905)
SX,SY=(.200,1.494) if __import__('os').environ.get('WHO')=='hero' else (.232,1.51)
def ssn(a,b,x):q=np.clip((x-a)/(b-a),0,1);return q*q*(3-2*q)
for o in list(s.objects):
    if o.type not in('MESH','CURVE') or o.hide_render:continue
    me=bpy.data.meshes.new_from_object(o.evaluated_get(dg));n=len(me.vertices);c=np.empty(n*3);me.vertices.foreach_get('co',c);c=c.reshape(-1,3)@np.array(o.matrix_world.to_3x3()).T+np.array(o.matrix_world.translation)
    sg=np.sign(c[:,0]);x=np.abs(c[:,0]);X=x-SX;Z=c[:,2]-SY;t=X*math.sin(TH)-Z*math.cos(TH);al=np.hypot(X*math.cos(TH)+Z*math.sin(TH),c[:,1]);w=np.maximum(ssn(-.03,.085,t)*ssn(.17,.115,al)*(t>-.03),ssn(.10,.16,t)*(al<.16))*(x>.05)
    if o.name.startswith(('coat_upper','armskin','armhole')):
        ed=np.empty(len(me.edges)*2,np.int32);me.edges.foreach_get('vertices',ed);w=bodies.armw(WHO,np.stack([c[:,0],c[:,2],-c[:,1]],-1),ed.reshape(-1,2),24)[0]
    if o.name.startswith(('blade','grip','guard','pommel','glove','hand','stud','cuff','bracer','bstrap','armring','knuckle','riv_brac')):w=np.ones(n)
    if o.name.startswith(('pauldron','paul','riv_paul','slim','yoke')):w=np.full(n,.55)
    if o.name.startswith(('coat_skirt','trousers','boot','greave','knee','gorget','collar','belt','headkeep','shirt','harness','buckle','clasp','pin','lapel','turncollar','halfbelt','button','apron','bib','piping','beard','mask','neck','hstrap','hring','collar','d2_stitch_collar','eye','void','riv_belt','riv_head','riv_chest','riv_foot','pouch','tong','toecap','d1_','d2_stitch_bib','d2_stitch_apron','d4_stitch_sstrap','d5_stitch_sash','d3_stitch_belt')):w=np.zeros(n)
    if o.name.startswith('d3_stitch_bracer'):w=np.ones(n)
    a=K*w;co,si=np.cos(a),np.sin(a);nx=X*co+Z*si;nz=-X*si+Z*co;nx=nx+0;c[:,0]=np.where(w>0,sg*(SX+nx),c[:,0]);c[:,2]=np.where(w>0,SY+nz,c[:,2]);
    if __import__('os').environ.get('WHO')!='hero' and (o.name.startswith(('blade','grip','guard','pommel')) or o.name=='glove_R'):
        b=math.radians(38 if o.name!='glove_R' else 24);y0,z0=PV;cy=c[:,1]-y0;cz=c[:,2]-z0;c[:,1]=y0+cy*math.cos(b)-cz*math.sin(b);c[:,2]=z0+cz*math.cos(b)+cy*math.sin(b)
    me.vertices.foreach_set('co',c.ravel());me.update()
    q=bpy.data.objects.new(o.name+'_p',me);s.collection.objects.link(q);o.hide_render=True
def area(p,t,e,c,z):
    l=bpy.data.lights.new('a','AREA');l.energy=e;l.color=c;l.size=z;o=bpy.data.objects.new('a',l);o.location=p;o.rotation_euler=(Vector(t)-Vector(p)).to_track_quat('-Z','Y').to_euler();s.collection.objects.link(o)
area((-2.2,-2.6,3.0),(0,0,1.2),150,(1,.93,.84),1.4);area((2.4,1.8,2.6),(0,0,1.2),260,(.62,.78,1),1.0);area((-2.3,1.9,1.9),(0,0,1.2),150,(1,.62,.36),.8);area((2.6,-2.2,1.0),(0,0,1.0),36,(.75,.85,1),2.2)
m=bpy.data.materials.new('fl');m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=(.022,.023,.026,1);b.inputs['Roughness'].default_value=.45
import bmesh
me=bpy.data.meshes.new('g');q=60;me.from_pydata([(-q,-q,-.002),(q,-q,-.002),(q,q,-.002),(-q,q,-.002)],[],[(0,1,2,3)]);me.materials.append(m);s.collection.objects.link(bpy.data.objects.new('g',me))
c=bpy.data.cameras.new('c');c.lens=lens;o=bpy.data.objects.new('c',c);y=math.radians(yaw);o.location=(math.sin(y)*dist,-math.cos(y)*dist,ty+.10*dist*.5);o.rotation_euler=(Vector((0,0,ty))-o.location).to_track_quat('-Z','Y').to_euler();s.collection.objects.link(o);s.camera=o
s.render.filepath=__import__('os').path.abspath(name+'.png');t=time.time();bpy.ops.render.render(write_still=True);print(name,'%.0fs'%(time.time()-t))
