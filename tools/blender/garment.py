# cloth, straps and draping shared by the character builds
import bpy,bmesh,math,time,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.ndimage import gaussian_filter1d as gf
from core import *
def sim(o,frames,mass,bend,shrink,self_=True,q=6):
    c=o.modifiers.new('cloth','CLOTH');s=c.settings;s.quality=q;s.mass=mass;s.tension_stiffness=s.compression_stiffness=40;s.shear_stiffness=18;s.bending_stiffness=bend;s.vertex_group_mass='pin';s.pin_stiffness=4;s.shrink_min=s.shrink_max=shrink;s.air_damping=2;s.tension_damping=s.compression_damping=12
    c.collision_settings.collision_quality=3;c.collision_settings.distance_min=.004;c.collision_settings.use_self_collision=self_;c.collision_settings.self_distance_min=.003;c.point_cache.frame_end=frames;sc=bpy.context.scene
    for f in range(1,frames+1):sc.frame_set(f)
    dg=bpy.context.evaluated_depsgraph_get();me=bpy.data.meshes.new_from_object(o.evaluated_get(dg));o.modifiers.clear();old=o.data;o.data=me;bpy.data.meshes.remove(old);sc.frame_set(1)
def collider(o,out=.004,fr=14):o.hide_render=True;mod(o,'COLLISION');o.collision.thickness_outer=out;o.collision.cloth_friction=fr
def smooth_near(o,w_fn,n=7):
    me=o.data;co=np.array([v.co[:] for v in me.vertices]);ed=np.array([e.vertices[:] for e in me.edges]);g=np.stack([co[:,0],co[:,2],-co[:,1]],-1);wt=w_fn(g)[:,None]
    for _ in range(n):
        a=np.zeros_like(co);k=np.zeros(len(co));np.add.at(a,ed[:,0],co[ed[:,1]]);np.add.at(a,ed[:,1],co[ed[:,0]]);np.add.at(k,ed.ravel(),1);co=co+(a/np.maximum(k,1)[:,None]-co)*wt*.6
    me.vertices.foreach_set('co',co.ravel());me.update()
def cut(o,fn):
    b=bmesh.new();b.from_mesh(o.data);k=[]
    for f in b.faces:
        c=f.calc_center_median();n=f.normal
        if fn(V(c.x,c.z,-c.y),V(n.x,n.z,-n.y)):k.append(f)
    bmesh.ops.delete(b,geom=k,context='FACES');b.to_mesh(o.data);b.free();o.data.update()
def pin(o,fn):
    g=o.vertex_groups.new(name='pin');co=np.array([v.co[:] for v in o.data.vertices]);p=np.stack([co[:,0],co[:,2],-co[:,1]],-1)
    for i,w in enumerate(fn(p)):g.add([i],float(w),'REPLACE')
def dressform(rx0,rz0,rx1,rz1,y0,y1,zoff=0,lobes=.012,seed=.6):
    fa=np.linspace(0,2*math.pi,49)[:-1];fv=np.linspace(0,1,24);A,T=np.meshgrid(fa,fv,indexing='ij');lob=.8*lobes*np.sin(A*7+seed)*T+lobes*np.sin(A*3)*T
    p=np.stack([np.sin(A)*(rx0+(rx1-rx0)*T+lob),y0+(y1-y0)*T,np.cos(A)*(rz0+(rz1-rz0)*T+lob)+zoff*T],-1);o=obj('form',p.reshape(-1,3),[(i*24+j,i*24+j+1,((i+1)%48)*24+j+1,((i+1)%48)*24+j) for i in range(48) for j in range(23)],None)
    q=bmesh.new();q.from_mesh(o.data);bmesh.ops.recalc_face_normals(q,faces=q.faces)
    if sum(f.normal.dot(f.calc_center_median()*Vector((1,1,0))) for f in q.faces)<0:bmesh.ops.reverse_faces(q,faces=q.faces)
    q.to_mesh(o.data);q.free();collider(o,.006,18);return o
def bvh(*os):
    vs=[];fs=[]
    for o in os:k=len(vs);vs+=[v.co.copy() for v in o.data.vertices];fs+=[[i+k for i in p.vertices] for p in o.data.polygons]
    return BVHTree.FromPolygons(vs,fs)
class Drape:
    def __init__(s,smooth,real=None,xmax=.25,slack=.02):s.a=smooth;s.b=real;s.x=xmax;s.k=slack
    def hit(s,ang,y,extra=0,c=(0,0)):
        d=V(math.sin(ang),0,math.cos(ang));o=V(c[0],y,c[1])+d*.6;p=s.a.ray_cast(Vector(B(o)),Vector(B(-d)))[0];r=.14 if p is None else ln(V(p.x,p.z,-p.y)-V(c[0],y,c[1]))
        if s.b:
            h=s.b.ray_cast(Vector(B(o)),Vector(B(-d)))[0]
            if h is not None and abs(h.x)<s.x:r=max(r,min(ln(V(h.x,h.z,-h.y)-V(c[0],y,c[1])),r+s.k))
        return V(c[0],y,c[1])+d*(r+extra)
    def strap(s,name,path,w,m,th=.004,n=90,trim=None,close=False,ex=.004,tr=.0026):
        path=np.array(path,float);k=np.linspace(0,1,len(path));t=np.linspace(0,1,n);A=np.interp(t,k,path[:,0]);Y=np.interp(t,k,path[:,1])
        if not close:A=gf(A,3,mode='nearest');Y=gf(Y,3,mode='nearest')
        C=np.array([s.hit(a,y,ex) for a,y in zip(A,Y)]);C=gf(C,2.2,axis=0,mode='wrap' if close else 'nearest');tg=np.gradient(C,axis=0);tg/=ln(tg)[:,None];out=C*V(1,0,1);out/=ln(out)[:,None];sd=np.cross(tg,out);sd/=ln(sd)[:,None];P=np.stack([C+sd*x*w/2 for x in np.linspace(-1,1,5)],1)
        shell(name,lambda u,v:P,n,5,m,th,.0012,1,trim,tr,'ab',close=close);return C,sd,out
def knot(c,r,mi,mb,name='knot'):
    a=np.linspace(0,2*math.pi,49)[:-1];R=lambda q:np.stack([c[0]+np.sin(a)*q,c[1]+np.cos(a)*q,c[2]+0*a],-1);tube(name+'_ring',R(r),r*.14,mi,True);tube(name+'_ring2',R(r*.8),r*.052,mb,True);k=np.linspace(0,2*math.pi,121)[:-1];e=r*.245
    tube(name,np.stack([c[0]+e*(np.sin(k)+2*np.sin(2*k)),c[1]+e*(np.cos(k)-2*np.cos(2*k)),c[2]+.002-.3*e*np.sin(3*k)],-1),r*.093,mb,True);shell(name+'_plate',lambda u,v:np.stack([c[0]+np.sin(u*2*math.pi)*r*.93*v,c[1]+np.cos(u*2*math.pi)*r*.93*v,c[2]-r*.14+.002*(1-v)],-1),40,5,mi,.004,0,1,close=True)
def ringpts(c,ax,up,r,n=40):a=np.linspace(0,2*math.pi,n+1)[:-1];return c+np.cos(a)[:,None]*up*r+np.sin(a)[:,None]*np.cross(ax,up)*r
def push_out(o,sdf,gap,n=3,soft=2):
    me=o.data;co=np.array([v.co[:] for v in me.vertices]);ed=np.array([e.vertices[:] for e in me.edges]);p=np.stack([co[:,0],co[:,2],-co[:,1]],-1)
    for _ in range(n):
        d=sdf(p);e=1e-3;g=np.stack([(sdf(p+e*np.eye(3)[k])-d)/e for k in range(3)],-1);g/=np.maximum(ln(g),1e-6)[:,None];mv=np.maximum(gap-d,0)
        for _ in range(soft):a=np.zeros(len(p));k=np.zeros(len(p));np.add.at(a,ed[:,0],mv[ed[:,1]]);np.add.at(a,ed[:,1],mv[ed[:,0]]);np.add.at(k,ed.ravel(),1);mv=np.maximum(mv,.6*a/np.maximum(k,1))
        p=p+g*mv[:,None]
    me.vertices.foreach_set('co',B(p).ravel());me.update()
