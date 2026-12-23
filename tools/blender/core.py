# shared modelling helpers. Game space (x left, y up, z forward) -> Blender (x, -z, y)
import bpy,numpy as np,math
from mathutils import Vector
from skimage.measure import marching_cubes
V=lambda *a:np.array(a,float)
ln=lambda p:np.sqrt((p*p).sum(-1))
def smin(a,b,k):h=np.clip(.5+.5*(b-a)/k,0,1);return b+(a-b)*h-k*h*(1-h)
def smax(a,b,k):return -smin(-a,-b,k)
def ell(p,c,r):q=p-V(*c);r=V(*r);a=ln(q/r);b=ln(q/(r*r));return a*(a-1)/np.maximum(b,1e-6)
def cone(p,a,b,r1,r2):
    a=V(*a);b=V(*b);d=b-a;t=np.clip(((p-a)*d).sum(-1)/(d@d),0,1);return ln(p-a-t[...,None]*d)-(r1+(r2-r1)*t)
def rbox(p,c,h,r):q=np.abs(p-V(*c))-V(*h);return ln(np.maximum(q,0))+np.minimum(q.max(-1),0)-r
def ab(p):q=p.copy();q[...,0]=np.abs(q[...,0]);return q
def ss(a,b,x):t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
TH=math.radians(48);SHO=V(.232,1.51,0);AD=V(math.sin(TH),-math.cos(TH),0);UP=V(math.cos(TH),math.sin(TH),0)
B=lambda p:np.stack([p[...,0],-p[...,2],p[...,1]],-1)
def obj(name,v,f,mat,smooth=True):
    m=bpy.data.meshes.new(name);m.from_pydata(B(np.asarray(v,float)).tolist(),[],[list(map(int,q)) for q in f]);m.update();o=bpy.data.objects.new(name,m);bpy.context.scene.collection.objects.link(o)
    if mat:m.materials.append(mat)
    m.polygons.foreach_set('use_smooth',[smooth]*len(m.polygons));return o
def field(name,lo,hi,h,fn,mat,mirror=False):
    ax=[np.arange(a,b+h,h) for a,b in zip(lo,hi)];p=np.stack(np.meshgrid(*ax,indexing='ij'),-1);d=fn(p).astype(np.float32);v,f,_,_=marching_cubes(d,0);v=v*h+V(*lo)
    # settle vertices exactly on the surface, removes grid stepping
    for _ in range(2):
        e=1e-4;d=fn(v);g=np.stack([(fn(v+e*np.eye(3)[k])-d)/e for k in range(3)],-1);v=v-np.clip(d,-h,h)[:,None]*g/np.maximum((g*g).sum(-1),.2)[:,None]
    o=obj(name,v,f[:,::-1],mat)
    if mirror:o2=obj(name+'_R',v*V(-1,1,1),f,mat);return o,o2
    return o
def mod(o,t,**k):
    m=o.modifiers.new(t,t)
    for a,b in k.items():setattr(m,a,b)
    return m
def shell(name,fn,nu,nv,mat,th=.004,bev=.0015,sub=1,trim=None,tr=.0035,edges='uv',mirror=False,close=False):
    # fn(u,v)->point, u,v in 0..1. Plate with thickness, bevel and optional rolled edge
    u,v=np.meshgrid(np.linspace(0,1,nu),np.linspace(0,1,nv),indexing='ij');P=fn(u,v);out=[]
    f=[(i*nv+j,((i+1)%nu)*nv+j,((i+1)%nu)*nv+j+1,i*nv+j+1) for i in range(nu if close else nu-1) for j in range(nv-1)]
    for s in((1,-1) if mirror else(1,)):
        q=P.reshape(-1,3)*V(s,1,1);o=obj(name+('' if s>0 else '_R'),q,f if s>0 else [g[::-1] for g in f],mat);bpy.context.view_layer.update()
        mod(o,'SOLIDIFY',thickness=th,offset=0)
        if bev:mod(o,'BEVEL',width=bev,segments=2,limit_method='ANGLE',angle_limit=.9)
        if sub:mod(o,'SUBSURF',levels=sub,render_levels=sub)
        out.append(o)
        if trim:
            E=[]
            if 'a' in edges:E.append(P[:,0])
            if 'b' in edges:E.append(P[:,-1])
            if 'c' in edges:E.append(P[0])
            if 'd' in edges:E.append(P[-1])
            if 'o' in edges:E.append(np.concatenate([P[:,0],P[-1,1:],P[::-1,-1][1:],P[0,::-1][1:-1]]))
            for e in E:tube(name+'_trim',e*V(s,1,1),tr,trim,cyc=('o' in edges) or close)
    return out
def tube(name,pts,r,mat,cyc=False,flat=None):
    c=bpy.data.curves.new(name,'CURVE');c.dimensions='3D';s=c.splines.new('POLY');s.points.add(len(pts)-1);q=B(np.asarray(pts,float));rr=np.broadcast_to(r,(len(pts),))
    for i,p in enumerate(q):s.points[i].co=(*p,1);s.points[i].radius=rr[i]
    s.use_cyclic_u=cyc;s.use_smooth=True;c.bevel_depth=1;c.bevel_resolution=3;c.use_fill_caps=True;o=bpy.data.objects.new(name,c);c.materials.append(mat);bpy.context.scene.collection.objects.link(o);return o
# ---- materials ----
def mat(name,build):
    m=bpy.data.materials.new(name);m.use_nodes=True;nt=m.node_tree;b=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED');build(nt,b);return m
class N:
    def __init__(s,nt):s.nt=nt;s.co=nt.nodes.new('ShaderNodeTexCoord').outputs['Object']
    def n(s,t,**k):
        q=s.nt.nodes.new(t)
        for a,b in k.items():
            if a.startswith('i_'):q.inputs[a[2:].replace('_',' ')].default_value=b
            else:setattr(q,a,b)
        return q
    def l(s,a,b):s.nt.links.new(a,b)
    def noise(s,sc,det=6,ro=.6,vec=None):q=s.n('ShaderNodeTexNoise',i_Scale=sc,i_Detail=det,i_Roughness=ro);s.l(vec or s.co,q.inputs['Vector']);return q.outputs[0]
    def vor(s,sc,feat='DISTANCE_TO_EDGE'):q=s.n('ShaderNodeTexVoronoi',feature=feat,i_Scale=sc);w=s.n('ShaderNodeVectorMath',operation='ADD');s.l(s.co,w.inputs[0]);z=s.n('ShaderNodeVectorMath',operation='SCALE');z.inputs['Scale'].default_value=.02;t=s.n('ShaderNodeTexNoise',i_Scale=sc*.6);s.l(s.co,t.inputs['Vector']);s.l(t.outputs[1],z.inputs[0]);s.l(z.outputs[0],w.inputs[1]);s.l(w.outputs[0],q.inputs['Vector']);return q.outputs[0]
    def ramp(s,x,a,b,ca=(0,0,0,1),cb=(1,1,1,1)):q=s.n('ShaderNodeValToRGB');q.color_ramp.elements[0].position=a;q.color_ramp.elements[1].position=b;q.color_ramp.elements[0].color=ca;q.color_ramp.elements[1].color=cb;s.l(x,q.inputs[0]);return q.outputs[0]
    def mix(s,f,a,b,mode='MIX'):
        q=s.n('ShaderNodeMix',data_type='RGBA',blend_type=mode)
        for i,x in((0,f),(6,a),(7,b)):
            if hasattr(x,'links') or hasattr(x,'is_output'):s.l(x,q.inputs[i])
            else:q.inputs[i].default_value=x
        return q.outputs[2]
    def m(s,op,a,b=0.):
        q=s.n('ShaderNodeMath',operation=op)
        for i,x in((0,a),(1,b)):
            if hasattr(x,'is_output'):s.l(x,q.inputs[i])
            else:q.inputs[i].default_value=x
        return q.outputs[0]
    def edge(s,a,b):return s.ramp(s.n('ShaderNodeNewGeometry').outputs['Pointiness'],a,b)
    def bump(s,h,st,d,prev=None):
        q=s.n('ShaderNodeBump',i_Strength=st,i_Distance=d);s.l(h,q.inputs['Height'])
        if prev:s.l(prev,q.inputs['Normal'])
        return q.outputs[0]
def leather(c,worn,ro=.42,sc=1):
    def f(nt,b):
        n=N(nt);w=n.edge(.52,.60);w=n.m('MULTIPLY',w,n.ramp(n.noise(26),.35,.7));base=n.mix(n.ramp(n.noise(5),.3,.75),(*[x*.6 for x in c],1),(*[x*1.3 for x in c],1));n.l(n.mix(w,base,(*worn,1)),b.inputs['Base Color'])
        r=n.m('ADD',n.m('MULTIPLY',n.noise(18,8),.34),ro-.16);n.l(r,b.inputs['Roughness']);g=n.ramp(n.vor(340*sc),0,.18);cr=n.ramp(n.vor(105*sc),0,.05);h=n.bump(g,.22,.0006);h=n.bump(cr,.12,.0008,h);h=n.bump(n.noise(60,8),.25,.0012,h);n.l(h,b.inputs['Normal']);b.inputs['Specular IOR Level'].default_value=.5
    return mat('leather',f)
def metal(c,hi,ro=.34,rust=None):
    def f(nt,b):
        n=N(nt);w=n.m('MULTIPLY',n.edge(.51,.57),n.ramp(n.noise(40),.3,.6));base=n.mix(n.ramp(n.noise(9,9),.35,.7),(*[x*.55 for x in c],1),(*c,1))
        if rust:base=n.mix(n.m('MULTIPLY',n.ramp(n.noise(14,10,.7),.58,.72),.55),base,(*rust,1))
        n.l(n.mix(w,base,(*hi,1)),b.inputs['Base Color']);b.inputs['Metallic'].default_value=1;n.l(n.m('ADD',n.m('MULTIPLY',n.noise(30,10,.7),.42),ro-.18),b.inputs['Roughness']);h=n.bump(n.noise(24,3),.30,.0030);h=n.bump(n.noise(300,4),.12,.0004,h);n.l(h,b.inputs['Normal'])
    return mat('metal',f)
def bone():
    def f(nt,b):
        n=N(nt);cav=n.edge(.36,.50);st=n.ramp(n.noise(16,9,.65),.35,.72);c=n.mix(st,(.36,.29,.20,1),(.68,.62,.51,1));c=n.mix(cav,(.05,.035,.025,1),c);cr=n.ramp(n.vor(17),0,.012);m2=n.ramp(n.noise(7),.48,.56);k=n.m('MAXIMUM',cr,m2);c=n.mix(k,(.10,.07,.05,1),c);n.l(c,b.inputs['Base Color']);b.inputs['Roughness'].default_value=.46;b.inputs['Subsurface Weight'].default_value=.12;b.inputs['Subsurface Radius'].default_value=(.01,.006,.004);h=n.bump(k,.5,.0012);h=n.bump(n.noise(120,6),.12,.0008,h);n.l(h,b.inputs['Normal'])
    return mat('bone',f)
def cloth(c):
    def f(nt,b):n=N(nt);n.l(n.mix(n.noise(8),(*[x*.6 for x in c],1),(*[x*1.3 for x in c],1)),b.inputs['Base Color']);b.inputs['Roughness'].default_value=.85;n.l(n.bump(n.noise(500,3),.3,.0006),b.inputs['Normal'])
    return mat('cloth',f)
def glow(c,s):
    def f(nt,b):b.inputs['Base Color'].default_value=(*c,1);b.inputs['Emission Color'].default_value=(*c,1);b.inputs['Emission Strength'].default_value=s
    return mat('glow',f)
