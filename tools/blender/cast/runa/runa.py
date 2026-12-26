# RUNA, THE SEER. Carved pale mask, tight cowl, antler crown, long layered robe. Same skeleton as the Warden.
import sys,time,os;sys.path.insert(0,'.')
import bpy
bpy.ops.wm.read_factory_settings(use_empty=True)
import addon_utils;addon_utils.enable('cycles',default_set=True)
from core import *
import garment as GA
from garment import sim,collider,smooth_near,cut,pin,dressform,bvh,Drape
from scipy.ndimage import gaussian_filter1d as gf,gaussian_filter,maximum_filter1d
from mathutils.bvhtree import BVHTree
S_=bpy.context.scene;S_.render.threads_mode='FIXED';S_.render.threads=2
_f=field
def field(*k,**q):  # marching cubes comes out inside-out here; turn it so shells and cuts know what is outside
    o=_f(*k,**q)
    for x in(o if isinstance(o,tuple) else (o,)):x.data.flip_normals()
    return o
T0=time.time();log=lambda *a:print('%5.1f'%(time.time()-T0),*a,flush=True);pi=math.pi;rng=np.random.default_rng(11)
# ---------------- woven patterns, painted once and laid along the bands ----------------
def plait(X,Y,A=1.,w=.215):  # two crossing families of threads that turn at the borders, over and under by turns
    p=X+Y;q=X-Y;m=np.round(p);n=np.round(q);dp=np.abs(p-m)/math.sqrt(2);dq=np.abs(q-n)/math.sqrt(2);top=((m+n)%2)==0;hp=np.clip(1-dp/w,0,1)**.5;hq=np.clip(1-dq/w,0,1)**.5
    edge=np.abs(Y)>A-.13;gap=1.55;a=np.where(top&~edge,hp,np.where((dq<w*gap)&~edge,0,hp));b=np.where(~top&~edge,hq,np.where((dp<w*gap)&~edge,0,hq));return np.maximum(a,b)*(np.abs(Y)<A+.10)
def weave(i,j,s=4):return .5+.5*np.sin(i*pi/s*1.0)*np.sin(j*pi/s)
def image(name,rgb,data=False):
    h,w,_=rgb.shape;im=bpy.data.images.new(name,w,h,float_buffer=False,is_data=data);im.colorspace_settings.name='Non-Color';a=np.ones((h,w,4),np.float32);a[...,:3]=np.clip(rgb,0,1);im.pixels.foreach_set(a.ravel());im.update();im.pack();return im
BONEC=V(.50,.42,.29);GROUND=V(.020,.018,.040);H_,W_=432,320
yy,xx=np.meshgrid((np.arange(H_)+.5)/H_*2.7-1.35,(np.arange(W_)+.5)/W_*2,indexing='ij');k=plait(xx,yy);bd=np.clip(1-np.abs(np.abs(yy)-1.235)/.075,0,1)**.5;hh=np.maximum(k,bd)
ii,jj=np.meshgrid(np.arange(H_),np.arange(W_),indexing='ij');wv=weave(ii,jj,5);c_=np.where(hh[...,None]>.05,BONEC*(.45+.55*hh[...,None])*(.80+.35*wv[...,None]),GROUND*(.7+.6*wv[...,None]))
IMC=image('plait_c',c_);IMH=image('plait_h',np.repeat((hh*.8+.2*wv)[...,None],3,-1),True)
def painted(imc,imh,ro=.78,bd=.0016,dirt=.45):
    def f(nt,b):
        n=N(nt);uv=nt.nodes.new('ShaderNodeTexCoord').outputs['UV'];a=n.n('ShaderNodeTexImage');a.image=imc;h=n.n('ShaderNodeTexImage');h.image=imh;n.l(uv,a.inputs[0]);n.l(uv,h.inputs[0]);d=n.ramp(n.noise(22,8,.65),.36,.70);c=n.mix(n.m('MULTIPLY',d,dirt),a.outputs[0],(.055,.040,.030,1));n.l(c,b.inputs['Base Color']);b.inputs['Roughness'].default_value=ro;n.l(n.bump(h.outputs[0],.8,bd),b.inputs['Normal'])
    return mat('bone',f)
BAND=painted(IMC,IMH)
def robe(c,worn,dust=(.075,.062,.050)):
    def f(nt,b):
        n=N(nt);z=n.n('ShaderNodeSeparateXYZ');n.l(n.co,z.inputs[0]);base=n.mix(n.ramp(n.noise(6,9,.7),.25,.78),(*[x*.62 for x in c],1),(*[x*1.32 for x in c],1));w=n.m('MULTIPLY',n.edge(.505,.57),n.ramp(n.noise(34,8),.30,.62));base=n.mix(n.m('MULTIPLY',w,.75),base,(*worn,1))
        lo=n.m('MULTIPLY',n.ramp(z.outputs[2],.06,.50,(1,1,1,1),(0,0,0,1)),n.ramp(n.noise(11,9,.7),.34,.66));lo=n.m('MULTIPLY',lo,.50);n.l(n.mix(lo,base,(*dust,1)),b.inputs['Base Color'])
        n.l(n.m('ADD',n.m('MULTIPLY',n.noise(20,8),.26),.58),b.inputs['Roughness']);b.inputs['Specular IOR Level'].default_value=.35;
        wa=[];
        for ax in('X','Z'):q=n.n('ShaderNodeTexWave',i_Scale=210,i_Distortion=1.2);q.bands_direction=ax;n.l(n.co,q.inputs[0]);wa.append(q.outputs[1])
        h=n.bump(n.m('MULTIPLY',wa[0],wa[1]),.16,.0006);h=n.bump(n.noise(46,8,.6),.32,.0016,h);n.l(h,b.inputs['Normal'])
    return mat('cloth',f)
ROBE=robe((.0125,.0115,.030),(.075,.070,.12));OVER=robe((.0185,.0155,.043),(.10,.09,.15));COWL=robe((.0105,.0098,.022),(.065,.062,.095));DARK=cloth((.012,.011,.018));SASH=robe((.105,.062,.036),(.27,.19,.12));LINEN=robe((.155,.118,.074),(.44,.36,.25),(.05,.035,.025))
LEA=leather((.030,.019,.013),(.17,.11,.07),.46,1.4);BOOT=leather((.034,.024,.018),(.16,.12,.085),.50,1.2);BRONZE=metal((.33,.185,.070),(.92,.66,.33),.33,(.035,.075,.055));DBRONZE=metal((.15,.085,.040),(.70,.46,.22),.38,(.03,.07,.05));GLOW=glow((.10,.62,1.),2.6)
def carved(pale,mid,dark,ro=.42,crack=True):  # pale worked bone; attribute 'cav' carries the pigment rubbed into the cuts
    def f(nt,b):
        n=N(nt);at=n.n('ShaderNodeAttribute');at.attribute_name='cav';st=n.ramp(n.noise(13,9,.62),.34,.72);c=n.mix(st,(*mid,1),(*pale,1));c=n.mix(n.m('MULTIPLY',n.ramp(n.noise(60,6,.7),.52,.70),.28),c,(*[x*.55 for x in mid],1));k=at.outputs[2]
        if crack:cr=n.m('MULTIPLY',n.ramp(n.vor(11),.010,0),n.ramp(n.noise(6),.52,.60));k=n.m('MAXIMUM',k,cr)
        n.l(n.mix(k,c,(*dark,1)),b.inputs['Base Color']);n.l(n.m('ADD',n.m('MULTIPLY',n.noise(26,8),.24),ro-.12),b.inputs['Roughness']);b.inputs['Subsurface Weight'].default_value=.10;b.inputs['Subsurface Radius'].default_value=(.01,.006,.004);h=n.bump(n.noise(130,6),.14,.0007);n.l(h,b.inputs['Normal'])
    return mat('bone',f)
MASK=carved((.74,.69,.59),(.55,.48,.37),(.030,.020,.016),.38);ANT=carved((.50,.385,.245),(.235,.150,.082),(.060,.036,.022),.52,False);PLAQ=carved((.62,.54,.41),(.40,.32,.215),(.05,.034,.024),.46)
def cav(o,w):o.data.attributes.new('cav','FLOAT','POINT').data.foreach_set('value',np.asarray(w,np.float32))
def verts(o):co=np.empty(len(o.data.vertices)*3);o.data.vertices.foreach_get('co',co);co=co.reshape(-1,3);return np.stack([co[:,0],co[:,2],-co[:,1]],-1)
# ---------------- body, slighter than the Warden on the same joints ----------------
def torso(q):
    d=ell(q,(0,1.37,-.008),(.146,.20,.104));d=smin(d,ell(q,(.066,1.385,.056),(.066,.062,.058)),.030);d=smin(d,ell(q,(.095,1.42,-.045),(.080,.125,.055)),.05);d=smin(d,cone(q,(.05,1.525,-.012),(.212,1.504,-.004),.046,.045),.05);d=smin(d,cone(q,(.035,1.600,-.022),(.150,1.545,-.018),.030,.034),.04);d=smin(d,ell(q,(0,1.15,-.002),(.108,.15,.080)),.06);return smin(d,ell(q,(0,1.0,-.008),(.146,.115,.108)),.07)
def arm(q):
    d=cone(q,SHO,SHO+AD*.29,.051,.042);d=smin(d,cone(q,SHO+AD*.29,SHO+AD*.37,.042,.044),.03);d=smin(d,cone(q,SHO+AD*.37,SHO+AD*.57,.044,.033),.03);return d
def leg(q):
    d=cone(q,(.093,.98,-.004),(.10,.56,.004),.092,.054);d=smin(d,cone(q,(.10,.56,.004),(.10,.10,-.008),.050,.038),.04);return smin(d,ell(q,(.10,.38,-.026),(.047,.11,.046)),.04)
body=lambda p:smin(smin(torso(ab(p)),arm(ab(p)),.045),leg(ab(p)),.03)
field('trousers',(-.25,.05,-.2),(.25,1.06,.2),.008,lambda p:smax(leg(ab(p))-.006-.0035*np.sin(p[...,1]*70+4*np.sin(p[...,0]*30))*ss(.75,.5,p[...,1]),p[...,1]-1.03,.02),DARK)
# ---------------- robe, upper: settled cloth, with a wide sculpted sleeve ----------------
off=.019;TE=.452
def bell(ph,t):  # sleeve radius about the arm; ph 0 is the outer side
    f=ss(.12,.47,t)**1.25;return .060+.050*f*(1-.30*np.cos(ph))+f*(.0190*(.5-np.abs(np.sin(3*ph+.4+2*t)))+.0060*np.sin(11*ph+2.+9*t))+ss(.05,.2,t)*(1-f)*.0035*np.sin(5*ph+14*t)+.0025*np.sin(t*62+2*ph)*ss(.45,.30,t)*ss(.02,.14,t)
def tend(ph):return TE-.012*np.cos(ph)
def armco(q):r=q-SHO;t=r@AD;a=r@UP;return t,np.arctan2(q[...,2],a),np.hypot(a,q[...,2])
def upper(p):
    q=ab(p);t,ph,r=armco(q);sl=(r-bell(ph,t))*.88;sl=smax(sl,-t-.02,.03);sl=smin(sl,arm(q)-off,.02);d=smin(torso(q)-off,sl,.05);d=smax(d,1.0-p[...,1],.004);d=smax(d,-cone(p,(0,1.622,-.02),(0,1.8,-.02),.100,.106),.006);return smax(d,t-tend(ph),.003)
up=field('coat_upper',(-.72,.98,-.24),(.72,1.66,.24),.0125,upper,ROBE)
def capf(c,n):
    g=V(abs(c[0]),c[1],c[2]);n=V(math.copysign(1,c[0])*n[0],n[1],n[2]);t,ph,r=armco(g[None])
    return (g[1]<1.004 and n[1]<-.8) or (t[0]>tend(ph)[0]-.006 and n@AD>.75) or abs(math.hypot(g[0],min(0,g[1]-1.622),g[2]+.02)-.101)<.0072
cut(up,capf)
col=field('collide',(-.72,.05,-.25),(.72,1.66,.25),.022,lambda p:body(p)-.005,None);collider(col,.004,12)
def pinw(g):
    q=ab(g);t=(q-SHO)@AD;w=np.maximum.reduce([ss(1.05,1.02,g[:,1]),ss(.13,.21,t),ss(.130,.110,np.hypot(g[:,0],g[:,2]+.02))*(g[:,1]>1.5),.80*ss(.13,.04,t)*ss(1.40,1.46,g[:,1])+.30*ss(.13,.04,t)]);return w
pin(up,pinw);sim(up,18,.25,1.0,-.050,self_=False,q=5)
smooth_near(up,lambda g:ss(.15,.07,np.hypot(np.abs(g[:,0])-.200,g[:,1]-1.385))*.85+.14,7);log('upper',len(up.data.vertices))
# ---------------- robe, skirt: same grid as the Warden's coat, near the ankles, parted front and back ----------------
nu,nv=124,56;u,v=np.meshgrid(np.linspace(0,1,nu),np.linspace(0,1,nv),indexing='ij');A0=np.radians(-14+u*372);op=ss(.16,1.,v)
a=A0+np.radians(27)*op*(1-ss(0,.16,u))-np.radians(11)*op*(1-ss(0,.16,1-u));bk=u-.5+.5/(nu-1);a=a+np.radians(6)*op*np.sign(bk)*np.exp(-(bk/.05)**2)
lap=.008*(u-.5)*(1-op);pl=((1-2*np.abs(np.sin(A0*5.5+.5+.6*np.sin(A0*2))))*.026+np.sin(A0*17+.4)*.005)*v**.45+np.sin(A0*3+.5)*.012*v
rx=.166+lap+.150*v**.95+pl;rz=.138+lap+.170*v**.95+pl;y=1.058-.955*v;P=np.stack([np.sin(a)*rx,y,np.cos(a)*rz-.006-.012*v],-1)
f=[(i*nv+j,(i+1)*nv+j,(i+1)*nv+j+1,i*nv+j+1) for i in range(nu-1) for j in range(nv-1)];CUT=nu//2;f=[g for g in f if not(g[0]//nv==CUT and g[0]%nv>18)]
sk=obj('coat_skirt',P.reshape(-1,3),[g[::-1] for g in f],ROBE);form=dressform(.152,.126,.222,.230,1.045,.10,-.016,.010)
g_=sk.vertex_groups.new(name='pin')
for i in range(nu):
    for j in range(nv):g_.add([i*nv+j],1. if j<3 else .012 if (i<3 or i>nu-4) else 0.,'REPLACE')
bpy.ops.object.effector_add(type='WIND',location=(.3,-3,.6),rotation=(math.radians(-82),0,math.radians(8)));w=bpy.context.object;w.field.strength=1.2;w.field.noise=1.5;w.field.flow=.4
sim(sk,30,.35,1.4,-.008,q=6);bpy.data.objects.remove(w)
smooth_near(sk,lambda g:ss(.66,.84,g[:,1])*ss(1.05,1.02,g[:,1])*.6+.05,9);log('skirt')
def normals(G):n=np.cross(np.gradient(G,axis=0),np.gradient(G,axis=1));n/=np.maximum(ln(n),1e-9)[...,None];return n
def sheet(name,G,m,ref,uv=None,th=.0032,asp=1.,sub=1):
    # one-sided cloth or ribbon from a grid of points; u runs along axis 0. ref: outward direction at each point
    a_,b_=G.shape[:2];n=normals(G);fl=(n*ref).sum(-1).mean()<0;f=[(i*b_+j,(i+1)*b_+j,(i+1)*b_+j+1,i*b_+j+1) for i in range(a_-1) for j in range(b_-1)]
    if fl:f=[q[::-1] for q in f]
    o=obj(name,G.reshape(-1,3),f,m)
    # obj mirrors one axis; make sure the face normals really look outwards
    me=o.data;me.update();r=B(ref.reshape(-1,3));s=sum(p.normal.dot(Vector(r[p.vertices[0]])) for p in me.polygons)
    if s<0:me.flip_normals()
    if uv is None:
        L=np.concatenate([[0],np.cumsum(ln(np.diff(G[:,b_//2],axis=0)))]);W=ln(np.diff(G,axis=1)).sum(1).mean();U=np.repeat((L/(W*2/2.7))[:,None],b_,1);Vv=np.repeat(np.linspace(0,1,b_)[None],a_,0);uv=np.stack([U,Vv],-1)
    uv=uv.reshape(-1,2);l=me.uv_layers.new(name='pat');lv=np.empty(len(me.loops),int);me.loops.foreach_get('vertex_index',lv);l.data.foreach_set('uv',uv[lv].ravel().astype(np.float32))
    mod(o,'SOLIDIFY',thickness=th,offset=1);mod(o,'SUBSURF',levels=sub,render_levels=sub,uv_smooth='NONE');return o
g=verts(sk).reshape(nu,nv,3);np.save('skirt_grid.npy',g);RAD=lambda G,c=(0,0):(lambda d:d/ln(d)[...,None])((G-V(c[0],0,c[1]))*V(1,0,1))
# the ornamented hem and front edges are their own ribbons: the cloth beneath them is removed so nothing fights
JH=51;IE=3;nr=normals(g);nr*=np.sign((nr*RAD(g)).sum(-1))[...,None]
def grid_faces(keep):
    b=bmesh.new();b.from_mesh(sk.data);b.verts.ensure_lookup_table();k=[]
    for q in b.faces:
        i=min(v.index//nv for v in q.verts);j=min(v.index%nv for v in q.verts)
        if not keep(i,j):k.append(q)
    bmesh.ops.delete(b,geom=k,context='FACES_ONLY');b.to_mesh(sk.data);b.free();sk.data.update()
import bmesh
grid_faces(lambda i,j:j<JH and not((i<IE or i>=nu-1-IE) and j>5))
def fine(G,k):  # refine across the ribbon
    x=np.linspace(0,G.shape[1]-1,k);i=np.clip(x.astype(int),0,G.shape[1]-2);t=(x-i)[None,:,None];return G[:,i]*(1-t)+G[:,i+1]*t
def fine0(G,k):return fine(G.transpose(1,0,2),k).transpose(1,0,2)
E_=g+nr*.0012
for n_,s in(('a',slice(0,CUT+1)),('b',slice(CUT+1,nu))):G=fine(E_[s,JH-1:],6);sheet('band_hem_'+n_,G,BAND,RAD(G))
for n_,s in(('a',slice(0,IE+2)),('b',slice(nu-2-IE,nu))):G=fine(E_[s,5:JH].transpose(1,0,2),5);sheet('band_edge_'+n_,G,BAND,RAD(G))
for n_,e in(('a',g[0]),('b',g[-1]),('c',g[:CUT+1,-1]),('d',g[CUT+1:,-1]),('e',g[CUT,19:]),('f',g[CUT+1,19:])):tube('piping_'+n_,e+V(0,0,0),.0030,DBRONZE if 0 else LEA)

# second layer: a shorter over-robe, open at the front, dipping to a point behind
SK=bvh(sk)
def outer(tree,ang,y,df=.17,c=(0,-.008),far=.8):
    d=V(math.sin(ang),0,math.cos(ang));o=V(c[0],y,c[1])+d*far;h=tree.ray_cast(Vector(B(o)),Vector(B(-d)))[0];return df if h is None else ln(V(h.x,h.z,-h.y)-V(c[0],y,c[1]))
nu2,nv2=110,30;ua=np.linspace(0,1,nu2);va=np.linspace(0,1,nv2);aa=np.radians(40+280*ua);dip=.36+.16*np.exp(-((aa-pi)/.75)**2)-.05*np.cos(4*(aa-pi));yy2=1.056-dip[:,None]*va[None]
R2=np.array([[outer(SK,aa[i],yy2[i,j],.17) for j in range(nv2)] for i in range(nu2)]);R2=maximum_filter1d(R2,7,axis=0);R2=gf(R2,1.6,axis=0);R2=np.maximum.accumulate(R2,axis=1);R2=gf(R2,1.2,axis=1)+.007+.010*va[None]
R2=R2+(.009*np.abs(np.sin(aa*8.5+.7*np.sin(aa*3)))[:,None]+.005*np.sin(aa*21)[:,None])*va[None]**.6;sway=np.radians(9)*(va[None]**1.2)*(ss(.10,0,ua)-ss(.90,1,ua))[:,None];R2=R2+(.5+.5*np.sin(aa*13+.5))[:,None]*.012*va[None]**.7+(.5+.5*np.sin(aa*7+2))[:,None]*.006*va[None]
G2=np.stack([np.sin(aa[:,None]+sway)*R2,yy2,np.cos(aa[:,None]+sway)*R2-.008],-1);J2=26;sheet('coat_skirt_over',G2[:,:J2+1],OVER,RAD(G2[:,:J2+1]),th=.004);n2=normals(G2);n2*=np.sign((n2*RAD(G2)).sum(-1))[...,None]
G=fine((G2+n2*.0014)[:,J2:],6);sheet('band_over',G,BAND,RAD(G));tube('piping_o',G2[:,-1],.0030,LEA);tube('piping_o',G2[0],.0032,LEA);tube('piping_o',G2[-1],.0032,LEA);log('layers')
# ---------------- front panel with the runes ----------------
FR=bvh(sk,*[bpy.data.objects[n] for n in('band_edge_a','band_edge_b')])
def zhit(tree,x,y,df=None):h=tree.ray_cast(Vector((x,-1.,y)),Vector((0,1,0)))[0];return df if h is None or -h.y<0 else -h.y
npx,npy=15,70;py=np.linspace(1.050,.20,npy);px=np.linspace(-1,1,npx);wd=.058+.022*ss(1.05,.3,py);Z=np.array([[zhit(FR,x*w_*1.15,yv,0) for x in px] for yv,w_ in zip(py,wd)]);z0=Z.max(1);z0=np.maximum.accumulate(z0);z0=maximum_filter1d(z0,5);z0=gf(z0,4)+.013
drop=.045*(1-np.abs(px));yp=py[:,None]-drop[None]*ss(1.0,.25,py)[:,None];ZP=z0[:,None]-.020*px[None]**2-.004*np.cos(px*pi*1.5)[None]*ss(.9,.4,py)[:,None]+.004*np.sin(py*17)[:,None]*px[None];GP=np.stack([px[None]*wd[:,None]+.006*np.sin(py*6)[:,None]*ss(1,.4,py)[:,None],yp,ZP],-1)
H3,W3=2880,512;Y3,X3=np.meshgrid((np.arange(H3)+.5)/H3*.86/.15*1.0,(np.arange(W3)+.5)/W3-.5,indexing='ij')  # width is one unit
bw=.155;un=2.7/bw;h3=np.zeros((H3,W3))
for s in(1,-1):YB=(X3*s-(.5-bw/2-.012))*un;h3=np.maximum(h3,plait(Y3*un,YB)*(np.abs(YB)<1.2));h3=np.maximum(h3,np.clip(1-np.abs(np.abs(YB)-1.235)/.085,0,1)**.5)
fl=Y3.max()-Y3;ch=np.zeros_like(h3);ins=np.abs(X3)<.5-bw-.03
for k in range(4):ch=np.maximum(ch,np.clip(1-np.abs(fl-.10-.085*k-(.0+.55*np.abs(X3)))/.016,0,1)**.5)
h3=np.maximum(h3,ch*ins);h3=np.maximum(h3,(np.clip(1-np.abs(fl-.035)/.018,0,1)**.5));I3,J3=np.meshgrid(np.arange(H3),np.arange(W3),indexing='ij');w3=weave(I3,J3,4);c3=np.where(h3[...,None]>.05,BONEC*(.45+.55*h3[...,None])*(.8+.35*w3[...,None]),V(.024,.019,.052)*(.65+.7*w3[...,None]))
PAN=painted(image('panel_c',c3[::1]),image('panel_h',np.repeat((h3*.8+.2*w3)[...,None],3,-1),True),.80,.0014,.38)
uvp=np.stack(np.meshgrid(np.linspace(0,1,npy),np.linspace(0,1,npx),indexing='ij')[::-1],-1);pan=sheet('band_panel',GP,PAN,np.broadcast_to(V(0,0,1),GP.shape),uv=uvp,th=.004);tube('piping_p',np.concatenate([GP[:,0],GP[-1,1:],GP[::-1,-1][1:]]),.0026,BRONZE);PT=bvh(pan)
RUNES={'R':[(-.3,0,-.3,1),(-.3,1,.3,.78),(.3,.78,-.3,.5),(-.3,.5,.32,0)],'K':[(.25,1,-.25,.5),(-.25,.5,.25,0)],'A':[(-.2,0,-.2,1),(-.2,1,.3,.72),(-.2,.68,.3,.40)],'L':[(-.15,0,-.15,1),(-.15,1,.3,.66)],'B':[(-.25,0,-.25,1),(-.25,1,.28,.76),(.28,.76,-.25,.5),(-.25,.5,.28,.25),(.28,.25,-.25,0)],'M':[(-.35,0,-.35,1),(.35,0,.35,1),(-.35,1,.35,.55),(.35,1,-.35,.55)],'P':[(-.3,0,-.3,1),(-.3,1,0,.76),(0,.76,.3,1),(-.3,0,0,.24),(0,.24,.3,0)],'G':[(-.35,0,.35,1),(-.35,1,.35,0)],'N':[(0,0,0,1),(-.28,.66,.28,.40)],'D':[(-.35,0,-.35,1),(.35,0,.35,1),(-.35,1,.35,0),(-.35,0,.35,1)]}
def glyph(name,ch,fn,r=.0018,k=4):
    for x0,y0,x1,y1 in RUNES[ch]:t=np.linspace(0,1,k);tube(name,np.array([fn(x0+(x1-x0)*q,y0+(y1-y0)*q) for q in t]),r,GLOW)
for k,ch in enumerate('PALMRBK'):
    yb=.850-.088*k
    def fn(x,yv,yb=yb):X=x*.056;Yv=yb+yv*.054;return V(X,Yv,zhit(PT,X,Yv,.3)+.0044)
    glyph('band_rune',ch,fn)
log('panel')
# ---------------- cowl: tight hood, folded neck, and a short mantle over the shoulders ----------------
def proj(p,sdf,gap,n=8):
    p=np.array(p,float)
    for _ in range(n):d=sdf(p)-gap;e=5e-4;g=np.stack([(sdf(p+e*np.eye(3)[k])-d-gap)/e for k in range(3)],-1);p=p-d[...,None]*g/np.maximum((g*g).sum(-1),.3)[...,None]
    return p
def grad(p,sdf):e=1e-3;d=sdf(p);g=np.stack([(sdf(p+e*np.eye(3)[k])-d)/e for k in range(3)],-1);return g/np.maximum(ln(g),1e-6)[...,None]
LIM=.186;lim=lambda p:.31*np.sqrt(p[...,0]**2+.0009)+(1.565-p[...,1])-.016*np.exp(-(p[...,0]/.07)**2)*(p[...,2]<0)-.022*np.exp(-(p[...,0]/.10)**2)*(p[...,2]>0)
sab=lambda x:np.sqrt(np.sin(x)**2+.015)
def cowl(p,solid=False):
    q=ab(p);x,y,z=p[...,0],p[...,1],p[...,2];ph=np.arctan2(x,z+.015)
    h=smin(ell(p,(0,1.840,-.014),(.104,.121,.122)),ell(p,(0,1.872,-.078),(.064,.064,.070)),.05);h=smin(h,ell(p,(0,1.772,.002),(.0935,.088,.088)),.03);h=h-.0085*(sab(((y+z*1.0)*40+1.0*np.sin(x*16+1)))-.5)*ss(.035,-.04,z)*ss(1.90,1.80,y)-.0035*np.exp(-(x/.006)**2)*ss(.02,-.02,z)
    n=cone(p,(0,1.77,-.022),(0,1.585,-.012),.078,.112)-(.0175*(sab((47*(y+.036*np.cos(ph))+.9*np.sin(ph+1)+.45*np.sin(2*ph+.6)))-.5)+.005*(sab((80*(y+.055*np.cos(ph+.7))+.5))-.5))*ss(1.55,1.60,y)*ss(1.77,1.71,y)
    t,pa,_=armco(q);m=smin(torso(q)-.030,arm(q)-.0225,.035);m=smin(m,cone(q,(.02,1.592,-.015),(.222,1.494,-.004),.084,.058),.035);L_=lim(p)
    pw=np.arctan2(x*.40,z+.004);k1=sab((pw*10+1.1*np.sin(pw*2+.5)+.8*np.sin(pw*3)+5*L_));k2_=sab((pw*13+2+1.5*np.sin(pw*3)))
    m=m-(.0215*(k1-.42)+.0060*(k2_-.5)*ss(.09,.17,L_))*ss(-.03,.09,L_)*(1-.93*np.exp(-((x/.175)**4+((y-1.50)/.105)**4))*ss(-.02,.04,z));m=smax(m,L_-LIM-.007*np.sin(pw*14+1),.008)
    d=smin(smin(h,n,.025),m,.038)
    if solid:return d
    e2=(np.sqrt((x/.0785)**2+((y-1.814)/.1215)**2)-1)*.085;rim=np.hypot((e2-.007)*.9,z-.058+.10*(y-1.81)**2*4)-.0085;d=smin(d,rim,.010);return smax(d,-np.maximum(e2,-z),.004)
cw=field('cowl',(-.36,1.32,-.22),(.36,2.02,.20),.0052,cowl,COWL)
def inner(c,n):
    q=ab(c[None]);b=smin(torso(q),arm(q),.035)[0];e=math.sqrt((c[0]/.0785)**2+((c[1]-1.814)/.1215)**2)
    return (b<-.010 and c[1]<1.60) or (e<.93 and abs(c[2])<.004 and n[2]>.7)
cut(cw,inner);
UPV=verts(up);k_=np.where(lim(UPV)<LIM+.004)[0];q_=UPV[k_];d_=cowl(q_);m_=d_>-.0085;q_[m_]=proj(q_[m_],cowl,-.0088,5) if m_.any() else q_[m_];UPV[k_]=q_;up.data.vertices.foreach_set('co',B(UPV).ravel());up.data.update()
cut(up,lambda c,n:lim(c[None])[0]<LIM-.055)
for o in(up,sk):mod(o,'SOLIDIFY',thickness=.0042,offset=-1);mod(o,'SUBSURF',levels=1,render_levels=2)
log('cowl',len(cw.data.polygons))
# embroidered border of the mantle
def contour(o,fn,L):  # where fn crosses L on a mesh, as one ordered loop about the neck
    p=verts(o);w=fn(p)-L;ed=np.empty(len(o.data.edges)*2,int);o.data.edges.foreach_get('vertices',ed);ed=ed.reshape(-1,2);k=w[ed[:,0]]*w[ed[:,1]]<0;a_,b_=ed[k].T;t=(w[a_]/(w[a_]-w[b_]))[:,None];return p[a_]*(1-t)+p[b_]*t
CP_=contour(cw,lim,LIM-.021);th_=np.arctan2(CP_[:,0]*.55,CP_[:,2]+.005);CP_=CP_[np.argsort(th_)];C=np.stack([gf(CP_[:,k],9,mode='wrap') for k in range(3)],-1);C=np.concatenate([C,C[:1]]);l_=np.concatenate([[0],np.cumsum(ln(np.diff(C,axis=0)))]);l_u=np.linspace(0,l_[-1],241);C=np.stack([np.interp(l_u,l_,C[:,k]) for k in range(3)],-1)
C=np.stack([gf(C[:-1,k],1.5,mode='wrap') for k in range(3)],-1);C=np.concatenate([C,C[:1]]);C=proj(C,cowl,.0028,4);tg=np.roll(C[:-1],-1,0)-np.roll(C[:-1],1,0);tg=np.concatenate([tg,tg[:1]]);nn=grad(C,cowl);sd=np.cross(tg,nn);sd/=ln(sd)[:,None];sd=np.stack([gf(sd[:-1,k],3,mode='wrap') for k in range(3)],-1);sd=np.concatenate([sd,sd[:1]])
GR=np.stack([C+sd*x for x in np.linspace(-.0145,.0145,5)],1);GR=proj(GR,cowl,.0030,3);sheet('cowl_band',GR,BAND,grad(GR,cowl),th=.003);log('mantle band',ln(np.diff(C,axis=0)).sum())
# ---------------- breast collar: rows of bronze and bone ----------------
def lay(r,a,gap):  # a circle as seen from the front, laid on the mantle: hangs as a bib
    r=np.asarray(r,float);a=np.asarray(a,float);x=np.sin(a)*r;y=1.622-np.cos(a)*r;p=np.stack([x,y,.20-.5*np.abs(x)],-1)
    for _ in range(26):p[...,2]-=np.clip(cowl(p)-gap,-.03,.03)*.8
    return p
def tiles(name,items,m,th,bev=.0012,sub=1,c=None):
    vs=[];fs=[];cv=[]
    for G,cw_ in items:
        a_,b_=G.shape[:2];k=sum(map(len,vs));n=normals(G);out=grad(G,cowl);fc=[(i*b_+j,(i+1)*b_+j,(i+1)*b_+j+1,i*b_+j+1) for i in range(a_-1) for j in range(b_-1)]
        if (n*out).sum()<0:fc=[q[::-1] for q in fc]
        vs.append(G.reshape(-1,3));fs+=[[k+x for x in q] for q in fc];cv.append(cw_.ravel())
    o=obj(name,np.concatenate(vs),fs,m);cav(o,np.concatenate(cv));mod(o,'SOLIDIFY',thickness=th,offset=1);mod(o,'BEVEL',width=bev,segments=2,limit_method='ANGLE',angle_limit=.9);sub and mod(o,'SUBSURF',levels=sub,render_levels=sub);return o
def plate(a0,r0,r1,w0,w1,tip=0,gap=.004,na=7,nr_=9,bulge=.0025,cavf=None):
    U,Vv=np.meshgrid(np.linspace(-1,1,na),np.linspace(0,1,nr_),indexing='ij');rr=r0+(r1-r0)*Vv+tip*Vv*(1-U*U);w=w0+(w1-w0)*Vv;aa_=a0+U*w/rr;G=lay(rr,aa_,gap);G=G+grad(G,cowl)*(bulge*(1-U*U)*np.sin(np.clip(Vv,.05,.95)*pi))[...,None];return G,(cavf(U,Vv) if cavf else 0*U)
def ribbon(name,r0,r1,a1,m,gap,th,n=90):
    A_,R_=np.meshgrid(np.linspace(-a1,a1,n),np.linspace(r0,r1,5),indexing='ij');G=lay(R_,A_,gap);tiles(name,[(G,0*A_)],m,th)
    for q in(G[:,0],G[:,-1]):tube(name+'_edge',q+grad(q,cowl)*th*.6,.0024,BRONZE)
    return G
D=np.radians
ribbon('neck_lea',.128,.200,D(60),LEA,.0015,.003)
ribbon('neck_bra',.124,.137,D(66),DBRONZE,.004,.004)
kk=np.linspace(-1,1,15)*D(60);line=lambda U,Vv:np.maximum(np.exp(-(U/.13)**2)*(np.abs(Vv-.5)<.32),np.exp(-((np.abs(U)-.98)/.10)**2))
tiles('neck_bone',[plate(x,.1415,.168,.0072,.0088,.002,.0050,7,9,.0030,line) for x in kk],PLAQ,.0038)
ribbon('neck_brb',.1705,.1795,D(61),DBRONZE,.0045,.004)
for x in np.linspace(-1,1,13)*D(57):
    c=lay(np.array([.175]),np.array([x]),.0100)[0];bpy.ops.mesh.primitive_uv_sphere_add(radius=.0047,location=B(c),segments=10,ring_count=8);o=bpy.context.object;o.name='neck_stud';o.data.materials.append(BRONZE);bpy.ops.object.shade_smooth()
k2=np.linspace(-1,1,13)*D(54);tiles('neck_fang',[plate(x,.183,.183+.030+.022*math.cos(x)**2*(1 if i%2 else .62),.0072,.0016,.004,.0050,7,11,.0042,lambda U,Vv:np.exp(-((Vv-.12)/.06)**2)*.9) for i,x in enumerate(k2)],PLAQ,.0046)
c=lay(np.array([.206]),np.array([0.]),.014)[0];log('collar')
# ---------------- sash, bronze disc and charm cords ----------------
TS=field('tc',(-.32,.98,-.24),(.32,1.66,.24),.012,lambda p:torso(ab(p))-off-.002,None);TS.hide_render=True;DR=Drape(bvh(TS),bvh(up,sk),.24,.022)
ns=120;as_=np.linspace(0,2*pi,ns+1)[:-1];ys=np.linspace(1.150,1.034,22);ST=bvh(up,sk,pan,bpy.data.objects['coat_skirt_over'],*[bpy.data.objects[n] for n in('band_edge_a','band_edge_b')]);RS=np.array([[outer(ST,a_,yv,.14,(0,0),.27) for yv in ys] for a_ in as_]);RS=maximum_filter1d(RS,7,axis=0,mode='wrap');RS=gf(RS,2.5,axis=0,mode='wrap');RS=maximum_filter1d(RS,3,axis=1);RS=gf(RS,1.3,axis=1,mode='nearest');RS[:,:4]-=.004*np.linspace(1,0,4)[None];vv_=np.linspace(0,1,22)
fold=.0085*np.abs(np.sin(vv_[None]*pi*3.6+.8*np.sin(as_*2+.4)[:,None]))+.0014*np.sin(as_*5)[:,None]
def sashf(U,Vv):
    R_=RS+.0080+fold;yv=ys[None]+.010*np.cos(as_)[:,None]*0-.008*np.sin(as_-.3)[:,None];return np.stack([np.sin(as_)[:,None]*R_,yv,np.cos(as_)[:,None]*R_],-1)
shell('sash_wrap',sashf,ns,22,SASH,.005,.001,1,close=True);SB=bvh(bpy.data.objects['sash_wrap'],sk,bpy.data.objects['coat_skirt_over'])
def band_at(name,yf,w,m,ex,edge=None):
    C=np.array([(lambda a_,yv:V(math.sin(a_),0,math.cos(a_))*(outer(SB,a_,yv,.16,(0,0))+ex)+V(0,yv,0))(a_,yf(a_)) for a_ in as_]);q_=maximum_filter1d(np.hypot(C[:,0],C[:,2]),7,mode='wrap');q_=gf(q_,2.5,mode='wrap');C=np.stack([np.sin(as_)*q_,gf(C[:,1],2,mode='wrap'),np.cos(as_)*q_],-1);o=RAD(C)
    P_=np.stack([C+V(0,1,0)*x*w/2 for x in np.linspace(-1,1,4)],1);shell(name,lambda U,Vv:P_,ns,4,m,.0045,.0012,1,edge,.0020,'ab',close=True);return C
band_at('belt_a',lambda a_:1.112-.008*math.sin(a_-.3),.018,LEA,.004);band_at('belt_b',lambda a_:1.060-.010*math.cos(a_-.5),.016,LEA,.005)
c=V(0,1.088,max(outer(SB,x,yv,.16,(0,0)) for x in(-.2,0,.2) for yv in np.linspace(1.045,1.13,12))+.006)
def disc(p):
    x,yv,z=p[...,0]-c[0],p[...,1]-c[1],p[...,2]-c[2];r=np.hypot(x,yv);t=np.arctan2(x,yv);d=smax(r-.047,np.abs(z)-.0042-.004*np.cos(np.clip(r/.047,0,1)*1.4),.002);tr=np.hypot(r-.0445,z-.004)-.0032;d=smin(d,tr,.002);d=smin(d,np.hypot(r-.0165,z-.0075)-.0024,.0015);d=smin(d,ln(np.stack([x,yv,(z-.006)*1.1],-1))-.0095,.002)
    sp=np.abs(((t/(2*pi)*8+r*22)%1)-.5)*2*pi*r/8;d=smin(d,smax(np.hypot(sp-.0,z-.0066)-.0019,np.abs(r-.030)-.0125,.001),.0015);return d
field('buckle_disc',c-V(.055,.055,.016),c+V(.055,.055,.022),.0016,disc,BRONZE)
def joined(name,parts,m):
    vs=[];fs=[];k=0
    for vv__,ff in parts:vs.append(vv__);fs+=[[k+x for x in q] for q in ff];k+=len(vv__)
    return obj(name,np.concatenate(vs),fs,m)
def lathe(p0,p1,prof,n=8):  # solid of revolution from p0 to p1; prof [(t,r)]
    p0=np.array(p0,float);p1=np.array(p1,float);ax=p1-p0;L=ln(ax);ax/=L;s=np.cross(ax,V(.3,.2,1));s/=ln(s);q=np.cross(ax,s);a_=np.linspace(0,2*pi,n+1)[:-1];R_=np.cos(a_)[:,None]*s+np.sin(a_)[:,None]*q;v_=np.concatenate([p0+ax*L*t+R_*r for t,r in prof]);m_=len(prof);f_=[(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j) for i in range(m_-1) for j in range(n)];f_+=[tuple(range(n))[::-1],tuple((m_-1)*n+j for j in range(n))];return v_,f_
bead=lambda c_,r,h=None,n=8:lathe(c_+V(0,h or r,0),c_-V(0,h or r,0),[(0,r*.35),(.14,r*.75),(.5,r),(.86,r*.75),(1,r*.35)],n)
bonep=lambda c_,L,r:lathe(c_,c_-V(0,L,0),[(0,r*.7),(.05,r*1.25),(.12,r*1.2),(.22,r*.7),(.5,r*.55),(.78,r*.7),(.88,r*1.35),(.95,r*1.3),(1,r*.6)],8)
def ring(c_,r,th,ax,m,name):ax=np.array(ax,float);ax/=ln(ax);s=np.cross(ax,V(.1,1,.2));s/=ln(s);q=np.cross(ax,s);a_=np.linspace(0,2*pi,25)[:-1];return tube(name,c_+np.cos(a_)[:,None]*s*r+np.sin(a_)[:,None]*q*r,th,m,True)
SB2=bvh(*[bpy.data.objects[n] for n in('sash_wrap','coat_skirt_over','band_over','belt_a','belt_b')],sk);bn=[];bz=[];wd_=[]
for deg,L,kind in((-52,.30,0),(-45,.22,1),(-38,.34,2),(41,.24,1),(48,.36,0),(55,.20,2)):
    a_=D(deg);ysq=np.linspace(1.040,1.020-L,26);R_=np.array([outer(SB2,a_,q,.17,(0,0)) for q in ysq]);R_=np.maximum.accumulate(R_);R_=gf(maximum_filter1d(R_,5),2)+.008;pth=np.stack([np.sin(a_)*R_,ysq,np.cos(a_)*R_],-1);tube('charm_cord',pth,.0019,LEA);e=pth[-1]
    at=lambda yv:V(*[np.interp(-yv,-pth[:,1],pth[:,k]) for k in range(3)])
    if kind==0:bn.append(bonep(e+V(0,.006,0),.062,.0058));bz.append(bead(e+V(0,.012,0),.0062));wd_.append(bead(at(1.02-L*.5),.0056));bz.append(bead(at(1.02-L*.5-.011),.0046,.003))
    elif kind==1:ring(e-V(0,.013,0),.0135,.0023,(math.sin(a_),0,math.cos(a_)),BRONZE,'charm_ring');bn.append(bead(e+V(0,.006,0),.0064));bn.append(bonep(at(1.02-L*.45),.040,.0042))
    else:bn.append(lathe(e+V(0,.004,0),e-V(-.004,.050,0),[(0,.0050),(.15,.0066),(.5,.0050),(.85,.0022),(1,.0004)],8));bz.append(bead(e+V(0,.010,0),.0066,.005));wd_+= [bead(at(1.02-L*q),.0050) for q in(.35,.40,.45)]
o=joined('charm_bone',bn,PLAQ);cav(o,np.zeros(len(o.data.vertices)));joined('charm_bronze',bz,BRONZE);joined('charm_wood',wd_,LEA);log('charms')
# crossed collar edges of the robe, running under the breast collar to the sash
def rib_body(name,pth,w):
    pth=np.array(pth);k=np.linspace(0,1,len(pth));t=np.linspace(0,1,46);A_=gf(np.interp(t,k,pth[:,0]),3,mode='nearest');Y_=gf(np.interp(t,k,pth[:,1]),3,mode='nearest');C=np.array([DR.hit(a_,yv,.007) for a_,yv in zip(A_,Y_)]);C=gf(C,2,axis=0,mode='nearest');tg=np.gradient(C,axis=0);tg/=ln(tg)[:,None];ou=RAD(C);sd=np.cross(tg,ou);sd/=ln(sd)[:,None];G=np.stack([C+sd*x*w/2 for x in np.linspace(-1,1,6)],1);sheet(name,G,BAND,RAD(G),th=.0035)
    for s in(-1,1):tube(name+'_edge',C+sd*s*w/2,.0024,LEA)
rib_body('lapel_c',[(pi,1.395),(pi,1.28),(pi,1.12)],.046);rib_body('lapel_a',[(.70,1.45),(.42,1.34),(.18,1.235),(-.06,1.13)],.040);DR=Drape(bvh(TS),bvh(up,sk,bpy.data.objects['lapel_a']),.24,.026);rib_body('lapel_b',[(-.70,1.45),(-.42,1.34),(-.18,1.235),(.06,1.13)],.040)
# ---------------- sleeve borders and wrapped forearms ----------------
zz=V(0,0,1);pt=lambda t,ph,r:SHO+t[...,None]*AD+(np.cos(ph)*r)[...,None]*UP+(np.sin(ph)*r)[...,None]*zz
UT=BVHTree.FromPolygons([v.co.copy() for v in up.data.vertices],[list(p.vertices) for p in up.data.polygons])
ph_=np.linspace(-pi,pi,97);tt_=np.linspace(0,1,6);PH,TT=np.meshgrid(ph_,tt_,indexing='ij');T_=tend(PH)-.030+.044*TT;G=pt(T_,PH,bell(PH,T_)+.0035)
for s in(1,-1):
    Gs=G*V(s,1,1);sheet('cuff_band'+'ab'[s<0],Gs,BAND,(pt(T_,PH,bell(PH,T_)+.02)-pt(T_,PH,0*PH+.0))*V(s,1,1),th=.0035);tube('cuff_pipe',Gs[:-1,-1],.0030,LEA,True)
def wrapr(t,ph,base,pitch,amp,sg=1):s=((t+sg*ph/(2*pi)*pitch)/pitch)%1;return base+amp*(s**.7)*ss(1.,.90,s)
def wrap(p):
    q=ab(p);t,ph,r=armco(q);b=np.interp(t,[.30,.37,.45,.56,.60],[.044,.047,.0445,.0365,.0365]);d=(r-wrapr(t+.0015*np.sin(3*ph),ph,b,.0235,.0042))*.85;return smax(smax(d,.33-t,.004),t-.588,.004)
for sfx,o in zip('ab',field('bracer_wrap',(.40,1.02,-.075),(.74,1.36,.075),.0036,wrap,LINEN,True)):pass
for k,ch in enumerate('NG'):
    def fn(x,yv,k=k):t=np.array(.572-.040*k-yv*.030);ph=np.array(D(38)+x*.030/.045);r=np.array(np.interp(t,[.30,.37,.45,.56,.60],[.044,.047,.0445,.0365,.0365])+.0052);return pt(t,ph,r)
    for x0,y0,x1,y1 in RUNES[ch]:
        q=np.array([fn(x0+(x1-x0)*j,y0+(y1-y0)*j) for j in np.linspace(0,1,4)])
        for s in(1,-1):tube('bracer_rune',q*V(s,1,1),.0019,GLOW)
# ---------------- gloved fists: same place and grip as the Warden, a little finer ----------------
R=np.stack([UP,-AD,V(0,0,1)])
def hand(p):
    q=(p-SHO)@R.T+V(.232,1.51,0);P=lambda a,y,z:(.232+a,y,z);d=ell(q,P(.010,.925,.001),(.029,.049,.049));d=smin(d,rbox(q,P(.016,.918,.001),(.007,.020,.031),.013),.014)
    for k in range(4):z=.0345-k*.0222;L=(0,.004,.002,-.006)[k];d=smin(d,cone(q,P(.024,.906,z),P(.026,.874-L,z),.0120,.0108),.0055);d=smin(d,cone(q,P(.026,.874-L,z),P(-.010,.862-L,z),.0108,.0099),.0055);d=smin(d,cone(q,P(-.010,.862-L,z),P(-.020,.886,z),.0097,.0086),.0035)
    d=smin(d,cone(q,P(-.006,.938,.041),P(-.026,.905,.035),.0125,.0098),.006);d=smin(d,cone(q,P(-.026,.905,.035),P(-.030,.880,.018),.0098,.0086),.004);return smin(d,cone(q,P(0,.945,0),P(0,.99,0),.028,.034),.02)
h0=SHO+AD*.62;field('glove',h0-V(.12,.12,.09),h0+V(.12,.12,.09),.0040,hand,LEA,True)
# a linen turn across the palm and knuckles
# ---------------- soft wrapped boots ----------------
def boot(p):
    q=ab(p);y=q[...,1];ph=np.arctan2(q[...,0]-.10,q[...,2]+.005);d=cone(q,(.10,.47,.000),(.10,.12,-.010),.060,.047);d=smin(d,ell(q,(.10,.37,-.026),(.054,.11,.052)),.03);s=((y+ph/(2*pi)*.040+.004*np.sin(3*ph))/.040)%1;d=d-.0058*(s**.7)*ss(1.,.88,s)*ss(.13,.17,y)
    f=smin(ell(q,(.1035,.004,.040),(.0455,.078,.130)),ell(q,(.10,.080,-.022),(.042,.070,.056)),.045);f=f-.0050*(1-2*np.sqrt(np.sin((q[...,2]*.9-y*.7)*62+1.2*np.sin(q[...,0]*42))**2+.02))*.9*ss(.10,.03,q[...,2])*ss(.02,.04,y);d=smin(d,f,.03);d=smax(d,y-.475,.006);so=smax(ell(q,(.103,.0,.040),(.0495,.6,.1355)),np.abs(y-.006)-.0075,.005);so=smax(so,-.108-q[...,2],.02);return smin(smax(d,.010-y,.004),so,.004)
field('boots',(-.2,-.02,-.14),(.2,.50,.24),.0052,boot,BOOT)
for s in(1,-1):
    for sg in(1,-1):
        t=np.linspace(0,1,60);a_=sg*t*2*pi*1.5+pi*.0;yb=.405-.265*t;r=np.interp(yb,[.10,.20,.33,.45],[.056,.058,.069,.068]);tube('bootstrap',np.stack([s*(.10+np.sin(a_)*r),yb,-.010-.014*np.exp(-((yb-.37)/.10)**2)*np.maximum(0,-np.cos(a_))+np.cos(a_)*r],-1),.0030,LEA)
    a_=np.linspace(-1.75,1.75,25)
    pass
    a_=np.linspace(0,2*pi,41)[:-1];tube('bootstrap',np.stack([s*(.10+np.sin(a_)*.066),.432+0*a_,-.004+np.cos(a_)*.066],-1),.0046,LEA,True)
log('limbs')
# ---------------- the mask ----------------
def cap2(x,y,a,b,r):a=V(*a);b=V(*b);d=b-a;px_=x-a[0];py_=y-a[1];t=np.clip((px_*d[0]+py_*d[1])/(d@d),0,1);return np.hypot(px_-t*d[0],py_-t*d[1])-r
LINES=[((0,1.917),(0,1.872)),((.011,1.921),(.011,1.862)),((.022,1.914),(.022,1.868)),((.033,1.904),(.033,1.876)),((.026,1.806),(.026,1.757)),((.036,1.807),(.036,1.732)),((.046,1.809),(.046,1.762)),((0,1.738),(0,1.708)),((.0085,1.737),(.0085,1.714))]
EYE=[(.0150,1.8175),(.0250,1.8145),(.0370,1.8140),(.0480,1.8165),(.0570,1.8205)]
def slit(x,y):return np.minimum.reduce([cap2(x,y,EYE[i],EYE[i+1],r) for i,r in enumerate((.0022,.0029,.0029,.0022))])
def lines(x,y):return np.minimum.reduce([cap2(x,y,a_,b_,.0011) for a_,b_ in LINES])
def face(q):
    d=ell(q,(0,1.818,.014),(.0755,.114,.086));d=smin(d,ell(q,(0,1.742,.036),(.046,.054,.054)),.040);d=smin(d,ell(q,(.041,1.786,.062),(.024,.030,.026)),.030)
    d=smin(d,cone(q,(.008,1.8420,.0965),(.030,1.8515,.0915),.0050,.0055),.016);d=smin(d,cone(q,(.030,1.8515,.0915),(.062,1.8400,.0680),.0055,.0040),.016)
    d=smin(d,cone(q,(0,1.850,.095),(0,1.788,.1085),.0042,.0068),.010);d=smin(d,ell(q,(.0065,1.7855,.1035),(.0070,.0058,.0080)),.006)
    d=smax(d,-ell(q,(.0360,1.8250,.114),(.0250,.0135,.0215)),.014);d=smin(d,ell(q,(.0365,1.8215,.0790),(.0215,.0105,.0125)),.006)
    d=smin(d,ell(q,(.0060,1.7605,.0890),(.0125,.0042,.0080)),.006);d=smin(d,ell(q,(0,1.7510,.0880),(.0130,.0050,.0085)),.006);return d
def mask(p):
    q=ab(p);x,y,z=q[...,0],q[...,1],q[...,2];d=face(q);d0=d
    d=smax(d,-np.maximum(lines(x,y),-(d0+.0030)),.0009);d=smax(d,-np.maximum(np.minimum(cap2(x,y,(0,1.7556),(.012,1.7563),.0009),cap2(x,y,(.012,1.7563),(.0205,1.7585),.0007)),-(d0+.0035)),.0010);d=smax(d,-np.maximum(slit(x,y),.035-z),.0016)
    inn=smin(ell(q,(0,1.815,.004),(.066,.104,.080)),ell(q,(0,1.742,.028),(.038,.046,.047)),.035);return smax(smax(d,-inn,.003),.014-z+.12*np.abs(y-1.81),.004)
mk=field('mask',(-.09,1.665,.0),(.09,1.945,.13),.0015,mask,MASK);q=ab(verts(mk));e_=face(q);cv=ss(.0010,-.0006,lines(q[:,0],q[:,1]))*ss(-.0004,-.0016,e_);cv=np.maximum(cv,ss(.0016,-.0004,slit(q[:,0],q[:,1]))*.95);cv=np.maximum(cv,.75*ss(-.0004,-.0020,e_)*(e_>-.004));cv=np.maximum(cv,.35*ss(.010,.0,slit(q[:,0],q[:,1]))*(q[:,1]<1.823));cav(mk,cv)
def zmask(x,yv):z=.13;return z
zz_=np.array([[x,yv] for x,yv in EYE]);zf=[]
for x,yv in EYE:
    zs=np.linspace(.13,.0,260);d=face(np.stack([0*zs+x,0*zs+yv,zs],-1));zf.append(zs[np.argmax(d<0)])
for s in(1,-1):tube('eye',np.array([(s*x,yv,z-.0075) for (x,yv),z in zip(EYE,zf)]),[.0032,.0050,.0052,.0050,.0032],GLOW)
field('void',(-.08,1.69,-.03),(.08,1.93,.09),.007,lambda p:ell(p,(0,1.808,.0),(.058,.100,.066)),DARK);log('mask',len(mk.data.polygons))
# ---------------- crown: bronze circlet, antlers, rings and bead threads ----------------
ca=np.linspace(0,2*pi,97)[:-1];CP=lambda a_,dy=0,gap=.004:proj(np.stack([np.sin(a_)*.09,1.9130+.0320*np.cos(a_)+dy+0*a_,np.cos(a_)*.09-.018],-1),cowl,gap,8)
def circ(U,Vv):
    G=np.stack([CP(ca,dy,.0032+.0014*(1-(dy/.008)**2)) for dy in(-.0085,-.004,0,.004,.0085)],1);return G
shell('crown_band',circ,96,5,BRONZE,.0036,.001,1,DBRONZE,.0021,'ab',close=True)
for a_ in np.linspace(-1,1,7)*D(60):c_=CP(np.array([a_]),0,.0075)[0];joined('crown_stud',[lathe(c_+V(0,.0062,0),c_-V(0,.0062,0),[(0,.001),(.5,.0046),(1,.001)],6)],BRONZE)
from scipy.interpolate import CubicSpline
def crv(pts,n):pts=np.array(pts,float);k=np.concatenate([[0],np.cumsum(ln(np.diff(pts[:,:3],axis=0)))]);return CubicSpline(k,pts)(np.linspace(0,k[-1],n))
BEAM=[(.050,1.930,-.012,.0175),(.069,1.985,-.040,.0148),(.112,2.040,-.068,.0132),(.163,2.095,-.076,.0118),(.196,2.158,-.058,.0098),(.200,2.218,-.028,.0066),(.184,2.268,-.004,.0016)]
TINES=[[(.058,1.958,-.026,.0110),(.066,1.985,.022,.0098),(.076,2.024,.056,.0072),(.077,2.066,.070,.0014)],[(.118,2.045,-.070,.0110),(.112,2.082,-.040,.0092),(.104,2.130,-.026,.0066),(.104,2.176,-.030,.0014)],[(.170,2.105,-.076,.0100),(.206,2.128,-.092,.0080),(.228,2.160,-.100,.0056),(.232,2.196,-.096,.0013)],[(.198,2.170,-.052,.0088),(.176,2.205,-.076,.0068),(.158,2.246,-.088,.0014)]]
def antler(s,seed):
    r_=np.random.default_rng(seed);J=lambda pts,k0=1:np.array([[x+(r_.normal()*.0045 if i>=k0 else 0) for x in p[:3]]+[p[3]] for i,p in enumerate(pts)]);C=[crv(J(BEAM,2),26)]+[crv(J(t,2),13) for t in TINES]
    segs=[(c[i],c[i+1]) for c in C for i in range(len(c)-1)]
    ph1,ph2=r_.uniform(0,6,2)
    def raw(p):
        out=None
        for c in C:
            d=np.full(p.shape[:-1],9.);
            for i in range(len(c)-1):d=np.minimum(d,cone(p,c[i,:3],c[i+1,:3],c[i,3],c[i+1,3]))
            out=d if out is None else smin(out,d,.011)
        return out
    TR=np.concatenate(C);from scipy.spatial import cKDTree;KT=cKDTree(TR[:,:3]);TG=np.concatenate([np.gradient(c[:,:3],axis=0) for c in C]);TG/=ln(TG)[:,None];LN=np.concatenate([np.linspace(0,ln(np.diff(c[:,:3],axis=0)).sum(),len(c)) for c in C])
    def groove(p):
        sh=p.shape[:-1];q=p.reshape(-1,3);dd,i=KT.query(q,k=2);w=1/(dd+1e-5)**2;w/=w.sum(1)[:,None];t=(TG[i]*w[...,None]).sum(1);t/=ln(t)[:,None];c0=(TR[i][...,:3]*w[...,None]).sum(1);r=(TR[i][...,3]*w).sum(1);l=(LN[i]*w).sum(1);e1=np.cross(t,V(.2,.3,1));e1/=ln(e1)[:,None];e2=np.cross(t,e1);v_=q-c0;a_=np.arctan2((v_*e2).sum(1),(v_*e1).sum(1))
        g=np.sin(a_*7+l*26+ph1+1.4*np.sin(l*60))+.7*np.sin(a_*12-l*33+ph2);pe=np.sin(a_*9+l*300)*np.sin(l*420+a_*3);return g.reshape(sh),pe.reshape(sh),r.reshape(sh),q[:,1].reshape(sh)
    def f(p):
        d=raw(p);g,pe,r,yv=groove(p);am=np.clip(r/.0135,0,1.2)**1.5;d=d-am*(.00115*g+.0009*pe*ss(2.08,1.96,yv));bu=np.hypot((ln((p-V(.052,1.949,-.018))*V(1,0,1))-.0185)*1.,p[...,1]-1.9525+.35*(p[...,0]-.05))-.0062-.0022*np.sin(9*np.arctan2(p[...,0]-.052,p[...,2]+.018));return smin(d,bu,.006)
    o=field('antler_'+'ab'[s<0],(.015,1.915,-.13),(.262,2.285,.095),.0032,f,ANT);p=verts(o);g,pe,r,yv=groove(p);w=np.clip(.62*ss(.1,-1.3,g)*np.clip(r/.011,0,1)+.55*ss(2.06,1.94,p[:,1]),0,1)*ss(.0015,.0065,r);cav(o,w*.85)
    if s<0:
        for v_ in o.data.vertices:v_.co.x*=-1
        o.data.flip_normals()
    return C
CR=antler(1,3);CL=antler(-1,8);log('antlers',[len(bpy.data.objects['antler_'+k].data.polygons) for k in 'ab'])
# rings and charms hung in the tines
gl=[];gb=[]
def hang(s,C,ci,k,r,drop):
    p=C[ci][k][:3]*V(s,1,1);rr=C[ci][k][3];c_=p+V(0,-(r-rr-.0012),0);tg=(C[ci][k+1][:3]-C[ci][k][:3])*V(s,1,1);ring(c_,r,.0015,tg*V(1,.25,1),BRONZE,'antler_ring');b=c_-V(0,r,0)
    if drop:
        L=drop;tube('antler_thread',[b,b-V(0,L*.5,0),b-V(0,L,0)],.0010,LEA);gb.append(bead(b-V(0,L*.45,0),.0040));gb.append(bead(b-V(0,L*.45+.008,0),.0032));gl.append(lathe(b-V(0,L-.004,0),b-V(0,L+.022,0),[(0,.0022),(.2,.0042),(.55,.0034),(1,.0004)],6))
hang(1,CR,0,13,.0165,.030);hang(1,CR,3,5,.0125,.022);hang(1,CR,0,16,.0145,0);hang(-1,CL,0,12,.0165,.024);hang(-1,CL,3,6,.0120,0);hang(-1,CL,2,7,.0115,.026)
# threads of beads beside the mask
for s in(1,-1):
    for deg,L,k0 in((66,.235,0),(80,.180,2)):
        a_=D(deg)*s;yv=np.linspace(1.916,1.916-L,30);p=np.stack([np.sin(a_)*.13+0*yv,yv,np.cos(a_)*.13-.004+0*yv],-1);p=proj(p,cowl,.0068,6);r=np.hypot(p[:,0],p[:,2]);r=np.maximum.accumulate(maximum_filter1d(r,5));r=gf(r,2,mode='nearest');p=np.stack([np.sin(a_*.93)*r,yv,np.cos(a_*.93)*r],-1);tube('bead_thread',p[::2],.0011,LEA)
        for i,yb in enumerate(np.arange(1.900,1.916-L+.004,-.0118)):
            c_=V(*[np.interp(-yb,-yv,p[:,k]) for k in range(3)]);j=(i+k0)%5;(gl if j in(0,1,3) else gb).append(bead(c_,.0046 if j!=2 else .0056,.0052 if j!=2 else .0036,7))
        e=p[-1];gl.append(lathe(e+V(0,.003,0),e-V(0,.034,0),[(0,.003),(.18,.0055),(.55,.0044),(1,.0005)],7))
o=joined('bead_bone',gl,PLAQ);cav(o,np.zeros(len(o.data.vertices)));joined('bead_bronze',gb,BRONZE)
for o in list(bpy.data.objects):
    if o.name in('form','collide','tc'):o.hide_render=True
log('head',len(bpy.data.objects));bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('runa.blend'),compress=True)
