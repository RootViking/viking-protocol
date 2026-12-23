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

which=sys.argv[1:]
def mc(fn,lo,hi,h,ch=10):
    ax=[np.arange(a,b+h,h,np.float32) for a,b in zip(lo,hi)];out=[]
    for i in range(0,len(ax[0]),ch):out.append(fn(np.stack(np.meshgrid(ax[0][i:i+ch],ax[1],ax[2],indexing='ij'),-1)).astype(np.float32))
    v,f,_,_=marching_cubes(np.concatenate(out),0);return v*h+V(*lo),f
def tubes(paths,seg=8):
    VV=[];FF=[]
    for P,R in paths:
        P=np.asarray(P,float);T=np.gradient(P,axis=0);T/=np.maximum(ln(T),1e-6)[:,None];u=V(0,1,0) if abs(T[0][1])<.8 else V(1,0,0);x=np.cross(T[0],u);x/=ln(x);k0=len(VV);n=len(P)
        for p,t,r in zip(P,T,np.broadcast_to(R,(n,))):
            x=x-t*(x@t);x/=ln(x);y=np.cross(t,x)
            for j in range(seg):a=j*2*math.pi/seg;VV.append(p+(x*math.cos(a)+y*math.sin(a))*r)
        FF+=[(k0+i*seg+j,k0+i*seg+(j+1)%seg,k0+(i+1)*seg+(j+1)%seg,k0+(i+1)*seg+j) for i in range(n-1) for j in range(seg)]+[tuple(k0+j for j in range(seg))[::-1],tuple(k0+(n-1)*seg+j for j in range(seg))]
    return np.array(VV),FF
def march(fn,o,d,n=60,tmax=12.):
    t=np.zeros(len(o))
    for _ in range(n):t=np.minimum(t+fn(o+d*t[:,None])*.7,tmax)
    return o+d*t[:,None]
if 'tree' in which:
    NS=8;rng=np.random.default_rng(5);ph=rng.uniform(0,6.28,NS);rr=rng.uniform(.85,1.2,NS)
    def trunk(p):
        x,y,z=p[...,0],p[...,1],p[...,2];d=np.full(x.shape,99.,np.float32);cx=.5*np.sin(y*.12);cz=.5*np.cos(y*.10)-.5
        for k in range(NS):
            a=k*2*math.pi/NS+y*.085+.25*np.sin(y*.22+ph[k]);R=3.3-.018*y+.25*np.sin(y*.3+ph[k]);r=(2.15-.022*y)*rr[k]+.12*np.sin(y*.8+ph[k]);q=np.hypot(x-cx-np.sin(a)*R,z-cz-np.cos(a)*R)-r;d=smin(d,q*.93,.42)
        an=np.arctan2(x,z);rad=np.hypot(x,z)
        for k in range(12):
            a0=k*2*math.pi/12+.2*math.sin(k*2.4);da=(an-a0-.16*np.sin(rad*.7+k)+math.pi)%(2*math.pi)-math.pi;h=3.6*np.exp(-np.maximum(rad-4.6,0)*.62)*(.75+.35*((k*7)%5)/4)-.25;w=.62-.045*rad;q=np.hypot(da*rad,np.maximum(y-(h-w),0)*1.)-w;q=np.where(y<h-w,np.abs(da*rad)-w,q);q=np.maximum(q,rad-9.0-.4*(k%3));d=smin(d,q*.85,.55)
        g=np.sin(an*34+y*.9+2.2*np.sin(y*.55+an*3))*.5+.5;g2=np.sin(an*71-y*1.7+3*np.sin(y*.9));d=d-.10*g**2-.028*g2-.05*np.sin(y*2.3+an*9)*np.sin(an*13)
        return d
    v,f=mc(trunk,(-10.4,-1.,-10.4),(10.4,31.,10.4),.115,6);print('trunk',len(f),flush=True)
    paths=[];rng=np.random.default_rng(9)
    def branch(p,d,L,r,lv):
        n=max(6,int(L/1.1));P=[p];R=[r];q=p.copy();dd=d/ln(d)
        for i in range(n):
            dd=dd+rng.normal(0,.13,3)+V(0,.05 if lv==0 else -.02,0);dd/=ln(dd);q=q+dd*L/n;P.append(q.copy());R.append(r*(1-.82*((i+1)/n)**.9))
            if lv<2 and i>n*.25 and rng.random()<(.52 if lv==0 else .36):
                s=rng.normal(0,1,3);s-=dd*(s@dd);s/=ln(s);branch(q,dd*.62+s*.8,L*rng.uniform(.38,.58),R[-1]*.68,lv+1)
        paths.append((P,np.array(R)))
    for k in range(11):a=k*2*math.pi/11+.2;h=24+5.5*((k*5)%7)/6;branch(V(math.sin(a)*2.6,h,math.cos(a)*2.6),V(math.sin(a),.42+.25*(k%3),math.cos(a)*1.15),rng.uniform(17,25),1.45,0)
    bv,bf=tubes(paths,7);print('branches',len(paths),len(bf),flush=True)
    finish('tree',v,f,17000,60,1.4,.002);finish('boughs',bv,bf,12000,70,1.,.002)
    def surf(a,y):o=np.stack([np.sin(a)*11.5,y,np.cos(a)*11.5],-1);d=np.stack([-np.sin(a),0*a,-np.cos(a)],-1);return march(trunk,o,d)-d*.03
    pr=[];a=np.linspace(0,2*math.pi,361)
    for y0,A,F in((6.6,.62,9),(13.2,.8,8)):
        for s in(1,-1):pr.append((surf(a,y0+s*A*np.sin(F*a)),.055))
        for o_ in(-1,1):pr.append((surf(a,y0+o_*(A+.35)+0*a),.032))
    gl=[[(0,0),(0,1)],[(0,1),(.45,.72)],[(0,.62),(.45,.35)],[(-.3,0),(-.3,1),(.3,0),(.3,1)],[(0,0),(0,1),(.4,.7),(0,.45)],[(-.35,.2),(0,.6),(.35,.2)],[(-.35,.9),(0,.5),(.35,.9)],[(0,0),(0,1)],[(-.3,.65),(.3,.35)]]
    for k in range(22):
        a0=k*2*math.pi/22;y0=9.2+.5*math.sin(k*2.1)
        for q in(gl[(k*2)%9],gl[(k*2+1)%9],gl[7]):
            q=np.array(q,float);t=np.linspace(0,len(q)-1,8*(len(q)-1)+1);x=np.interp(t,range(len(q)),q[:,0]);yy=np.interp(t,range(len(q)),q[:,1]);pr.append((surf(a0+x*.13,y0+yy*1.25),.045))
    gv,gf=tubes(pr,5);finish('treerune',gv,gf,9000,70,.3,.0005)
if 'ring' in which:
    R0=7.6
    def ring(p):
        x,y,z=p[...,0],p[...,1],p[...,2];r=np.hypot(x,y);a=np.arctan2(x,y);u=r-R0;b=np.maximum(np.abs(u)-.78,np.abs(z)-.62);b=smax(b,(np.abs(u)+np.abs(z)-1.18)*.707,.05);seg=np.abs(((a/(2*math.pi)*16)%1)-.5)*2*math.pi/16*r;b=smax(b,-(np.maximum(.06-(2*math.pi/32*r-seg),-9)*-1.*-1) if 0 else -np.maximum(np.abs(2*math.pi/32*R0-seg)-.045,.62-np.maximum(np.abs(u)*.8,np.abs(z))),.02)
        w=.27*np.sin(a*24);k1=np.hypot(u-w,(np.abs(z)-.63))-.085;k2=np.hypot(u+w,(np.abs(z)-.63))-.085;b=smin(b,np.minimum(k1,k2),.02)
        for uu in(-.60,.60):b=smin(b,np.hypot(u-uu,np.abs(z)-.60)-.055,.03)
        a2=(a+math.pi/4)%(math.pi/2)-math.pi/4;X=np.sin(a2)*r;Y=np.cos(a2)*r-R0;boss=smax(smax(np.abs(X)-.95,np.abs(Y)-1.12,.06),np.abs(z)-.86,.08);b=smin(b,boss,.03);b=smin(b,smax(np.abs(np.hypot(X,Y)-.55)-.07,np.abs(z)-.94,.02),.02);n=np.sin(x*3.1+1)*np.sin(y*2.7)*np.sin(z*3.3+2);return b+.018*n
    v,f=mc(ring,(-8.9,-8.9,-1.05),(8.9,8.9,1.05),.05,8);print('ring',len(f),flush=True);finish('ring',v,f,16000,42,.5,.0005)
    pr=[];n=48
    for s in(1,-1):
        for k in range(n):
            if k%12 in(0,11,1):continue
            a=k*2*math.pi/n;c=V(math.sin(a),math.cos(a),0);t=V(math.cos(a),-math.sin(a),0)
            for q in([(0,-.26),(0,.26)],[(0,.26),(.13,.10)] if k%2 else [(-.12,-.05),(.12,.12)]):P=[c*(R0-.0+qq[1])*1.+t*qq[0] for qq in q];P=[p+V(0,0,s*.625) for p in P];pr.append((np.array([P[0]+(P[1]-P[0])*u for u in(0,.5,1)]),.030))
        for k in range(4):a=np.linspace(0,2*math.pi,33);c=V(math.sin(k*math.pi/2),math.cos(k*math.pi/2),0)*R0;pr.append((np.stack([c[0]+np.sin(a)*.34,c[1]+np.cos(a)*.34,0*a+s*.875],-1),.045))
    gv,gf=tubes(pr,5);finish('ringrune',gv,gf,7000,70,.3,.0005)
if 'hammer' in which:
    def ham(p):
        x,y,z=p[...,0],p[...,1],p[...,2];ax=np.abs(x);az=np.abs(z);tp=.10*np.maximum(ax-1.7,0)
        d=np.maximum(np.maximum(ax-3.1,np.abs(y)-1.35-tp),az-1.25-tp);d=smax(d,(np.abs(y)+az-2.25-1.4*tp)*.707,.05);d=smax(d,(ax+np.abs(y)-4.15)*.707,.05);d=smax(d,(ax+az-4.05)*.707,.05)
        d=smax(d,-np.maximum(np.maximum(np.abs(ax-1.30)-.72,np.abs(y)-.84),1.17-az),.03)
        X=ax-1.30;kk=9.
        for s in(1,-1):
            yy=.44*np.sin((X+.72)/1.44*math.pi*3)*s;d=smin(d,np.maximum(np.hypot((y-yy)*.80,az-1.19)-.085,np.abs(X)-.70),.02)
        for xx in(.34,2.28,2.86):d=smin(d,np.maximum(np.maximum(np.abs(ax-xx)-.085,np.abs(y)-1.41-tp),az-1.31-tp),.02)
        r=np.hypot(x,z);h=smax(r-.40-.035*np.sin(y*9+np.arctan2(x,z)*2),np.maximum(-y,y-6.6),.05);d=smin(d,h,.04)
        for yy,rr in((1.55,.62),(6.5,.62),(4.0,.50)):d=smin(d,smax(r-rr,np.abs(y-yy)-.17,.05),.03)
        tor=np.hypot(np.hypot(x,y-7.35)-.62,z)-.15;return np.minimum(smin(d,tor,.08),9.)+.010*np.sin(x*5)*np.sin(y*6+1)*np.sin(z*5)
    v,f=mc(ham,(-3.4,-1.7,-1.7),(3.4,8.3,1.7),.045,8);print('hammer',len(f),flush=True);finish('hammer',v,f,13000,40,.4,.0005)
    pr=[]
    for s in(1,-1):
        for t,q in enumerate((((0,-.62),(0,.62)),((-.20,.30),(0,.62),(.20,.30)),((-.20,-.62),(.20,-.20)),((.20,-.62),(-.20,-.20)))):pr.append((np.array([V(a,b,s*1.285) for a,b in q]),.045))
        for e in(1,-1):
            a=np.linspace(0,2*math.pi,41);pr.append((np.stack([0*a+e*3.115,np.sin(a)*.72,np.cos(a)*.72],-1),.05))
    gv,gf=tubes(pr,6);finish('hammerrune',gv,gf,3000,70,.3,.0005)
