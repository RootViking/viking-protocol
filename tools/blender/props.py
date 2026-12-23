# Stone statues of the Warden and carved dragon-prow posts, exported as light meshes with baked shading
import sys,struct,math,os;sys.path.insert(0,'.')
import bpy,bmesh,numpy as np
bpy.ops.wm.read_factory_settings(use_empty=True)
from core import *
from mathutils.bvhtree import BVHTree
def finish(name,v,f,tris,ang=50,shade=.35,merge=.0015):
    o=obj(name,v,f,None);b=bmesh.new();b.from_mesh(o.data);bmesh.ops.remove_doubles(b,verts=b.verts,dist=merge);bmesh.ops.recalc_face_normals(b,faces=b.faces);b.to_mesh(o.data);b.free()
    n=sum(len(p.vertices)-2 for p in o.data.polygons)
    if n>tris:mod(o,'TRIANGULATE');m=mod(o,'DECIMATE');m.ratio=tris/n
    bpy.context.view_layer.update();me=bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()));me.polygons.foreach_set('use_smooth',[True]*len(me.polygons));me.set_sharp_from_angle(angle=math.radians(ang));me.calc_loop_triangles()
    co=np.array([q.co[:] for q in me.vertices]);vn=np.array([q.normal[:] for q in me.vertices]);T=BVHTree.FromPolygons([Vector(c) for c in co],[list(p.vertices) for p in me.polygons]);rng=np.random.default_rng(1);D=rng.normal(size=(48,3));D/=np.linalg.norm(D,axis=1)[:,None];ao=np.zeros(len(co));R=shade
    for k in range(len(co)):
        s=w=0
        for d in D:
            c=float(d@vn[k]);d=d if c>0 else -d;c=abs(c)+.05;h=T.ray_cast(Vector(co[k]+vn[k]*R*.012),Vector(d),R);s+=c*(1 if h[3] is None else (h[3]/R)**.7);w+=c
        ao[k]=s/w
    lv=np.empty(len(me.loops),int);me.loops.foreach_get('vertex_index',lv);nr=np.empty(len(me.loops)*3);me.corner_normals.foreach_get('vector',nr);nr=nr.reshape(-1,3);tr=np.empty(len(me.loop_triangles)*3,int);me.loop_triangles.foreach_get('loops',tr)
    key=np.concatenate([lv[:,None],np.round(nr*40).astype(int)],1);_,fi,inv=np.unique(key,axis=0,return_index=True,return_inverse=True);inv=inv.ravel();l=lv[fi];P=np.stack([co[l][:,0],co[l][:,2],-co[l][:,1]],-1);Nn=np.stack([nr[fi][:,0],nr[fi][:,2],-nr[fi][:,1]],-1)
    d=np.zeros(len(fi),np.dtype([('p','<f4',3),('n','i1',3),('s','u1')]));d['p']=P;d['n']=np.round(Nn*127);d['s']=np.round(ao[l]*255)
    with open(name+'.bin','wb') as q:q.write(struct.pack('<II',len(d),len(tr)));q.write(d.tobytes());q.write(inv[tr].astype('<u4').tobytes())
    print(name,len(d),'verts',len(tr)//3,'tris',P.min(0).round(2),P.max(0).round(2),flush=True);return o
# ---- statue: the exported Warden posed through its own bone weights ----
raw=open('keep_warden.bin' if os.path.exists('keep_warden.bin') else 'warden.bin','rb').read();o=384;nv,ni=struct.unpack_from('<II',raw,o);o+=8;dt=np.dtype([('p','<f4',3),('n','i1',4),('uv','<u2',2),('m','u1'),('pad','u1',3),('b','u1',4),('w','u1',4)]);v=np.frombuffer(raw,dt,nv,o);o+=nv*dt.itemsize;f=np.frombuffer(raw,'<u4',ni,o).reshape(-1,3)
def rotm(a,b):
    a=a/ln(a);b=b/ln(b);c=np.cross(a,b);d=a@b;K=np.array([[0,-c[2],c[1]],[c[2],0,-c[0]],[-c[1],c[0],0]]);return np.eye(3)+K+K@K/(1+d)
def rx(d):a=math.radians(d);return np.array([[1,0,0],[0,math.cos(a),-math.sin(a)],[0,math.sin(a),math.cos(a)]])
X={k:(np.eye(3),np.zeros(3)) for k in range(41)};J=lambda R,p,q=None:(R,(q if q is not None else p)-R@p)
nk=V(0,1.60,0);X[3]=J(rx(14),nk);dn=V(0,-1,0)
for s,u,l,h in((1,4,5,6),(-1,7,8,9)):
    S=V(s*.232,1.51,0);E0=V(s*.232,1.22,0);W0=V(s*.232,.95,0);T=V(s*.050,1.185,.330) if s>0 else V(s*.050,1.13,.335);d=T-S;L=ln(d);a,b=.29,.27;L=min(L,a+b-.004);x=(a*a-b*b+L*L)/(2*L);y=math.sqrt(max(a*a-x*x,0));dd=d/ln(d);pole=V(s*.9,-.25,-.45);pole-=dd*(pole@dd);pole/=ln(pole);E=S+dd*x+pole*y;T=S+dd*L
    X[u]=J(rotm(dn,E-S),S);X[l]=J(rotm(dn,T-E),E0,E);R2=rotm(dn,T-E);X[h]=J(rotm(dn,V(-s*.75,-.55,.15)),W0,T)
P=v['p'].astype(float);w=v['w']/255.;Q=np.zeros_like(P)
for k in range(4):
    for b in np.unique(v['b'][:,k]):q=(v['b'][:,k]==b);Rm,t=X[int(b)];Q[q]+=(P[q]@Rm.T+t)*w[q,k][:,None]
sword=(v['b'][:,0]==9)&(v['w'][:,0]>250)&(np.abs(P[:,2])>.075)|((v['b'][:,0]==9)&(v['p'][:,2]>.062));keep=~sword[f].any(1);F=[tuple(t) for t in f[keep]];pts=[*Q]
def add(vv,ff):
    k=len(pts);pts.extend(list(np.asarray(vv,float)));F.extend([tuple(i+k for i in q) for q in ff])
def boxm(c,h,tx=1.,tz=1.):
    c=V(*c);p=[c+V((i&1 and h[0] or -h[0])*(tx if i&2 else 1),(i&2 and h[1] or -h[1]),(i&4 and h[2] or -h[2])*(tz if i&2 else 1)) for i in range(8)];add(p,[(4,5,7,6),(1,0,2,3),(5,1,3,7),(0,4,6,2),(2,6,7,3),(0,1,5,4)])
B_=[];Z=.335
for t in np.linspace(0,1,14):
    yy=1.02-t*1.00;wd=.062*(1-.35*t)*(1 if t<.93 else max(.05,(1-t)/.07));th=.013;B_+=[(wd,yy,Z),(0,yy,Z+th),(-wd,yy,Z),(0,yy,Z-th)]
add(B_,[(4*i+k,4*i+(k+1)%4,4*i+4+(k+1)%4,4*i+4+k) for i in range(13) for k in range(4)]);boxm((0,1.035,Z),(.20,.022,.030),.9,.8);boxm((0,1.15,Z),(.016,.10,.016));boxm((0,1.275,Z),(.032,.032,.032),.7,.7)
boxm((0,-.09,.05),(.46,.09,.46));boxm((0,-.22,.05),(.52,.05,.52))
finish('statue',np.array(pts),F,9000,42,.16,.001)
# ---- dragon prow ----
def curve(ts):
    C=np.array([(0,0,0),(0,.9,.02),(0,1.8,-.10),(0,2.6,-.22),(0,3.25,-.02),(0,3.62,.42)],float);n=len(C)-1;out=[]
    for t in ts:
        x=min(t*n,n-1e-6);i=int(x);u=x-i;p=[C[max(0,min(n,i+k))] for k in(-1,0,1,2)];out.append(.5*((2*p[1])+(-p[0]+p[2])*u+(2*p[0]-5*p[1]+4*p[2]-p[3])*u*u+(-p[0]+3*p[1]-3*p[2]+p[3])*u**3))
    return np.array(out)
NC=curve(np.linspace(0,1,26));RR=np.interp(np.linspace(0,1,26),[0,.25,.6,.85,1],[.34,.27,.21,.20,.22])
def dragon(p):
    q=ab(p);d=np.full(p.shape[:-1],9.);par=np.zeros(p.shape[:-1])
    for i in range(25):
        c=cone(q,NC[i],NC[i+1],RR[i],RR[i+1]);par=np.where(c<d,i,par);d=smin(d,c,.03)
    y,z,x=q[...,1],q[...,2],q[...,0];s=np.sin(y*34+3.0*np.cos(np.arctan2(x,-(z+.05))*3));d-=.012*np.clip(s,-.3,1)*ss(.03,.14,x)*ss(3.5,3.2,y)*ss(.25,.5,y)
    H=V(0,3.72,.62);d=smin(d,ell(q,H,(.23,.22,.34)),.12);d=smin(d,ell(q,H+V(0,.02,.40),(.155,.125,.34)),.10);jaw=ell(q,H+V(0,-.235,.30),(.125,.060,.38));d=smin(d,jaw,.05);gap=cone(q,H+V(0,-.135,.20),H+V(0,-.165,.78),.040,.075);d=smax(d,-gap,.02)
    d=smin(d,cone(q,H+V(.07,.13,.02),H+V(.135,.155,.30),.055,.030),.03);d=smax(d,-ell(q,H+V(.165,.055,.16),(.05,.036,.062)),.012);d=np.minimum(d,ell(q,H+V(.150,.055,.16),(.035,.030,.042)));d=smin(d,ell(q,H+V(.055,.085,.70),(.042,.042,.05)),.025);d=smax(d,-ell(q,H+V(.060,.095,.745),(.016,.016,.03)),.006)
    for k in range(5):z0=.32+.095*k;d=smin(d,cone(q,H+V(.095-.008*k,-.055,z0),H+V(.088-.008*k,-.135,z0+.01),.022,.004),.008);d=smin(d,cone(q,H+V(.082-.006*k,-.215,z0+.03),H+V(.078-.006*k,-.150,z0+.04),.018,.004),.008)
    hn=[H+V(.13,.13,-.12),H+V(.24,.30,-.34),H+V(.25,.44,-.62),H+V(.17,.60,-.80)]
    for a,b,r1,r2 in zip(hn,hn[1:],(.070,.052,.034),(.052,.034,.010)):d=smin(d,cone(q,a,b,r1,r2),.02)
    d-=.006*np.sin(ln(q-hn[0])*70)*ss(.12,.2,ln(q-hn[0]))*(z<H[2]-.14)*(y>3.75)
    for k in range(9):
        t=.30+.068*k;c=curve([t])[0];up=curve([min(1,t+.02)])[0]-c;nrm=V(0,up[2],-up[1]);nrm/=ln(nrm);r=np.interp(t,[0,.25,.6,.85,1],[.34,.27,.21,.20,.22]);d=smin(d,smax(cone(q,c+nrm*(r-.03),c+nrm*(r+.17)+V(0,.10,0),.085,.012),x-.035,.012),.03)
    d=smin(d,ell(q,H+V(.20,-.03,-.10),(.05,.13,.16)),.04)  # cheek
    ring=lambda y0,h:smax(np.abs(y-y0)-h,np.hypot(x,z)-.385,.012)
    d=np.minimum(d,ring(.10,.10));d=smin(d,smax(np.abs(y-.62)-.05,np.hypot(x,z-.01)-.335,.012),.012);return smax(d,-y,.004)
ax=[np.arange(-.45,.46,.0155),np.arange(-.02,4.5,.0155),np.arange(-.60,1.55,.0155)];g=np.stack(np.meshgrid(*ax,indexing='ij'),-1);dd=np.concatenate([dragon(g[i:i+8]) for i in range(0,len(g),8)]).astype(np.float32);v2,f2,_,_=marching_cubes(dd,0);v2=v2*.0155+V(-.45,-.02,-.60)
finish('prow',v2,f2,9000,38,.30,.0005)

# ---- longship hull: clinker planks, ribs, benches, gunwale ----
VV=[];FF=[]
def addm(v,f):
    k=len(VV);VV.extend(np.asarray(v,float).tolist());FF.extend([tuple(i+k for i in q) for q in f])
HL=7.6;NS=44;NK=9;ts=np.linspace(-1,1,NS)
def sec(t,p,o=0.):
    a=abs(t);yk=.10+1.25*a**3.4;ys=1.35+2.3*a**3.0;b=1.75*(1-a**2.5)**.72+.075;c=np.sin(p*math.pi/2)**.78;x=b*c;y=yk+(ys-yk)*(1-np.cos(p*math.pi/2))**.86;return V(x+o*math.sin(p*1.5+.1),y-o*math.cos(p*1.5+.1)*.8,t*HL)
for s in(1,-1):
    for k in range(NK):
        p0,p1=k/NK,min(1,(k+1.16)/NK);g=[]
        for t in ts:lo,hi=.052,.006;g+=[sec(t,p0,lo)*V(s,1,1),sec(t,p1,hi)*V(s,1,1),sec(t,p0,lo-.040)*V(s,1,1),sec(t,p1,hi-.040)*V(s,1,1)]
        f=[]
        for i in range(NS-1):
            q=4*i;r=q+4
            for a,b in((0,1),(1,3),(3,2),(2,0)):f.append((q+a,r+a,r+b,q+b))
        addm(g,f)
def sweep(P,w,h,up=V(0,1,0)):
    P=np.array(P);T=np.gradient(P,axis=0);T/=ln(T)[:,None];g=[]
    for p,t in zip(P,T):
        x=np.cross(up,t);x/=max(ln(x),1e-6);y=np.cross(t,x);g+=[p-x*w-y*h,p+x*w-y*h,p+x*w+y*h,p-x*w+y*h]
    n=len(P);addm(g,[(4*i+a,4*i+(a+1)%4,4*i+4+(a+1)%4,4*i+4+a) for i in range(n-1) for a in range(4)]+[(3,2,1,0),(4*n-4,4*n-3,4*n-2,4*n-1)])
for s in(1,-1):sweep([sec(t,1,.01)*V(s,1,1)+V(0,.035,0) for t in ts],.065,.055)
sweep([sec(t,0)+V(0,-.10,0) for t in ts],.075,.11)
for t in np.linspace(-.80,.80,13):
    sweep([sec(t,p,-.075)*V(s,1,1) for s,pp in((-1,np.linspace(1,.02,9)),(1,np.linspace(.02,1,9))) for p in pp],.045,.05,V(0,0,1))
for t in np.linspace(-.62,.62,9):a=sec(t,.80,-.05);sweep([a*V(-1,1,1),a*V(0,1,1),a],.15,.035,V(0,1,0))
for q in(1,-1):sweep([V(0,1.05,q*7.30),V(0,1.5,q*7.60),V(0,2.4,q*7.72),V(0,3.3,q*7.76),V(0,4.15,q*7.80)],.095,.16,V(1,0,0))
g=[];
for yy,r in((.35,.17),(1.1,.165),(1.75,.15),(2.05,.11),(2.12,.16),(2.20,.03)):g+=[(math.sin(i*math.pi/5)*r,yy,math.cos(i*math.pi/5)*r) for i in range(10)]
addm(g,[(10*j+i,10*j+(i+1)%10,10*j+10+(i+1)%10,10*j+10+i) for j in range(5) for i in range(10)])  # snapped mast
finish('ship',np.array(VV),FF,15000,30,.45,.0002)
