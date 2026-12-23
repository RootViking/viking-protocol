# The seven weapons. Grip at the origin, melee weapons point along +z; pistols hang barrel-down (-y) with the sights towards +z
import sys,struct,math;sys.path.insert(0,'.')
import bpy,bmesh,numpy as np
bpy.ops.wm.read_factory_settings(use_empty=True)
from core import *
from mathutils.bvhtree import BVHTree
CL,ME,GL,LE,WO=0,2,3,9,12;RH,LH,RF,LF=9,6,8,5
STEEL=(.62,.64,.66);DARK=(.20,.21,.225);IRONC=(.34,.35,.37);GOLDC=(.86,.62,.27);LEA=(.145,.085,.055);BLK=(.085,.078,.075);JADEC=(.30,.85,.68);WOOD=(.23,.145,.085);BONEC=(.62,.56,.45)
parts=[];out=[]
def add(v,f,c,m,b=RH,tris=2000,ang=35,offs=(0,0,0),colf=None):
    o=obj('p',np.asarray(v,float),f,None);q=bmesh.new();q.from_mesh(o.data);bmesh.ops.remove_doubles(q,verts=q.verts,dist=.00008);bmesh.ops.recalc_face_normals(q,faces=q.faces);q.to_mesh(o.data);q.free();n=sum(len(p.vertices)-2 for p in o.data.polygons)
    if n>tris:mod(o,'TRIANGULATE');mod(o,'DECIMATE').ratio=tris/n
    bpy.context.view_layer.update();me=bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()));me.polygons.foreach_set('use_smooth',[True]*len(me.polygons));me.set_sharp_from_angle(angle=math.radians(ang));me.calc_loop_triangles();parts.append((me,c,m,b,colf))
def mc(fn,lo,hi,h,**k):
    ax=[np.arange(a,b+h,h) for a,b in zip(lo,hi)];v,f,_,_=marching_cubes(fn(np.stack(np.meshgrid(*ax,indexing='ij'),-1)).astype(np.float32),0);v=v*h+V(*lo)
    e=h*.05
    for _ in range(2):d=fn(v);g=np.stack([(fn(v+e*np.eye(3)[i])-d)/e for i in range(3)],-1);v=v-np.clip(d,-h,h)[:,None]*g/np.maximum((g*g).sum(-1),.3)[:,None]
    return v,f
def tb(P,R,seg=12,flat=1.,hint=(0,1,0)):
    P=np.array(P,float);R=np.broadcast_to(R,(len(P),));T=np.gradient(P,axis=0);T/=np.maximum(ln(T),1e-9)[:,None];x=np.cross(V(*hint),T[0]);x/=max(ln(x),1e-9);vv=[]
    for p,t,r in zip(P,T,R):
        x=x-t*(x@t);x/=max(ln(x),1e-9);y=np.cross(t,x)
        for j in range(seg):a=(j+.5)*2*math.pi/seg;vv.append(p+x*math.cos(a)*r*flat+y*math.sin(a)*r)
    n=len(P);return np.array(vv),[(i*seg+j,i*seg+(j+1)%seg,(i+1)*seg+(j+1)%seg,(i+1)*seg+j) for i in range(n-1) for j in range(seg)]+[tuple(range(seg))[::-1],tuple((n-1)*seg+j for j in range(seg))]
def lathe(pr,seg=24):P=[(0,0,z) for z,_ in pr];return tb(P,[r for _,r in pr],seg)
def ringk(c,ax,up,r,t,cc=GOLDC,b=RH,n=40,tris=400,m=ME):
    a=np.linspace(0,2*math.pi,n+1);ax=V(*ax);up=V(*up);s=np.cross(ax,up);v,f=tb(V(*c)+np.cos(a)[:,None]*up*r+np.sin(a)[:,None]*s*r,t,8,1,ax);add(v,f[:-2],cc,m,b,tris,60)
def knot(c,ax,up,r,t,cc=GOLDC,b=RH,m=ME):
    k=np.linspace(0,2*math.pi,97);ax=V(*ax);up=V(*up);s=np.cross(ax,up);e=r/3;P=V(*c)+(e*(np.sin(k)+2*np.sin(2*k)))[:,None]*s+(e*(np.cos(k)-2*np.cos(2*k)))[:,None]*up-(t*.9*np.sin(3*k))[:,None]*ax;v,f=tb(P,t,6,1,ax);add(v,f[:-2],cc,m,b,900,70)
def wrap(z0,z1,r,c,b=RH,turns=11,m=LE,fl=1.,c0=V(0,0,0)):
    n=turns*20;z=np.linspace(z0,z1,n);fn=lambda p:np.maximum(np.hypot(p[...,0]*fl,p[...,1])-(r*(1+.075*np.abs(np.sin((p[...,2]-z0)/(z1-z0)*turns*math.pi+np.arctan2(p[...,1],p[...,0])*.5)))),np.maximum(z0-p[...,2],p[...,2]-z1));v,f=mc(fn,(-r*1.4,-r*1.4,z0-.004),(r*1.4,r*1.4,z1+.004),.0022);add(v+c0,f,c,m,b,1600,50)
def poly(P):
    P=np.array(P,float)
    def f(x,y):
        d=np.full(x.shape,1e9);s=np.ones(x.shape);n=len(P)
        for i in range(n):
            a,b=P[i],P[i-1];ex,ey=b-a;wx,wy=x-a[0],y-a[1];t=np.clip((wx*ex+wy*ey)/(ex*ex+ey*ey),0,1);d=np.minimum(d,(wx-ex*t)**2+(wy-ey*t)**2);c1=y>=a[1];c2=y<b[1];c3=ex*wy>ey*wx;fl=(c1&c2&c3)|(~c1&~c2&~c3);s=np.where(fl,-s,s)
        return s*np.sqrt(d)
    return f
def done(name):
    vs=[];fs=[]
    for me,*_ in parts:k=len(vs);vs+=[Vector(v.co) for v in me.vertices];fs+=[[i+k for i in p.vertices] for p in me.polygons]
    T=BVHTree.FromPolygons(vs,fs);rng=np.random.default_rng(1);D=rng.normal(size=(36,3));D/=np.linalg.norm(D,axis=1)[:,None];VV=[];II=[];base=0;Rr=.05
    for me,c,m,b,colf in parts:
        co=np.array([v.co[:] for v in me.vertices]);vn=np.array([v.normal[:] for v in me.vertices]);ao=np.ones(len(co))
        if m!=GL:
            for k in range(len(co)):
                s=w=0
                for d in D:
                    q=float(d@vn[k]);d=d if q>0 else -d;q=abs(q)+.05;h=T.ray_cast(Vector(co[k]+vn[k]*.0009),Vector(d),Rr);s+=q*(1 if h[3] is None else (h[3]/Rr)**.6);w+=q
                ao[k]=s/w
        lv=np.empty(len(me.loops),int);me.loops.foreach_get('vertex_index',lv);nr=np.empty(len(me.loops)*3);me.corner_normals.foreach_get('vector',nr);nr=nr.reshape(-1,3);tr=np.empty(len(me.loop_triangles)*3,int);me.loop_triangles.foreach_get('loops',tr);key=np.concatenate([lv[:,None],np.round(nr*50).astype(int)],1);_,fi,inv=np.unique(key,axis=0,return_index=True,return_inverse=True);inv=inv.ravel();l=lv[fi];P=np.stack([co[l][:,0],co[l][:,2],-co[l][:,1]],-1);Nn=np.stack([nr[fi][:,0],nr[fi][:,2],-nr[fi][:,1]],-1)
        d=np.zeros(len(fi),np.dtype([('p','<f4',3),('n','i1',3),('m','u1'),('c','u1',3),('b','u1')]));C=np.tile(np.array(c,float),(len(l),1));C=colf(P,C) if colf else C;d['p']=P;d['n']=np.round(Nn*127);d['m']=m;d['c']=np.clip(C*(.38+.72*ao[l])[:,None],0,1)*255;d['b']=b;VV.append(d);II.append(inv[tr]+base);base+=len(d)
    v=np.concatenate(VV);i=np.concatenate(II).astype('<u4');out.append(struct.pack('<II',len(v),len(i))+v.tobytes()+i.tobytes());print(name,len(v),len(i)//3,v['p'].min(0).round(3),v['p'].max(0).round(3),flush=True);parts.clear()
# 1 ---- staff
v,f=lathe([(z,.0155+.0018*math.sin(z*9)+(.002 if int(abs(z)*40)%9==0 else 0)) for z in np.linspace(-.80,1.12,97)],12);add(v,f,(.16,.095,.06),WO,tris=1500)
wrap(-.17,.17,.0195,BLK,turns=15);wrap(.52,.66,.0190,LEA,turns=7);wrap(-.60,-.46,.0190,LEA,turns=7)
for s,z in((1,1.12),(-1,-.80)):
    v,f=lathe([(z-s*.10,.017),(z-s*.095,.025),(z-s*.075,.027),(z-s*.06,.021),(z-s*.02,.022),(z,.030),(z+s*.012,.030),(z+s*.02,.020)][::s]);add(v,f,GOLDC,ME,tris=700)
    v,f=lathe([(z+s*.004,.004),(z+s*.03,.019),(z+s*.075,.024),(z+s*.125,.013),(z+s*.155,.001)][::s],6);add(v,f,JADEC,GL,ang=10)
    for k in range(4):a=k*math.pi/2;c=V(math.cos(a),math.sin(a),0);t=np.linspace(0,1,14);P=[c*(.024+.030*math.sin(q*math.pi)*(1-.3*q))+V(0,0,z+s*(.0+.165*q)) for q in t];v,f=tb(P,np.interp(t,[0,.2,.8,1],[.006,.0062,.0045,.001]),6,1,c);add(v,f,IRONC,ME,tris=260)
for z in(-.19,.19,.50,.68,-.44,-.62):ringk((0,0,z),(0,0,1),(0,1,0),.0185,.0045,tris=300)
done('staff')
# 2 ---- bearded axe, right hand; the game mirrors it for the left
def axe():
    t=np.linspace(-.20,.50,40);P=np.stack([0*t,.010*np.sin(t*5.5),t],-1);v,f=tb(P,np.interp(t,[-.2,-.17,-.1,.1,.35,.5],[.021,.022,.0155,.0150,.0165,.0175]),14,.78,(1,0,0));add(v,f,WOOD,WO,tris=1100)
    pr=poly([(-.036,.352),(-.036,.448),(.020,.452),(.070,.480),(.150,.520),(.172,.470),(.180,.400),(.172,.315),(.150,.245),(.118,.262),(.085,.318),(.045,.348)])
    def head(p):
        x,y,z=p[...,0],p[...,1],p[...,2];d=pr(y,z);th=np.interp(y,[-.036,0,.03,.10,.165,.185],[.0165,.0215,.0135,.0085,.0035,.0008]);b=smax(d,np.abs(x)-th,.0025);b=smax(b,-(np.hypot(x,z-0*z-.40)*0+np.hypot(x*1.25,(y))-.0150)*1,.0015) if 0 else b
        for u in(.0,.012):b=smax(b,-np.maximum(np.abs(np.abs(d)-.013)-.0011,.003+0*x-(np.abs(x)-th+.0012)),.0004) if u==0 else b
        return b
    v,f=mc(head,(-.025,-.045,.235),(.025,.192,.53),.0019);edge=lambda P,C:np.where((P[:,1]>.150)[:,None],np.array((.80,.82,.84)),C);add(v,f,(.40,.415,.435),ME,tris=4200,ang=28,colf=edge)
    for s in(1,-1):knot((s*.0150,.062,.402),(s,0,0),(0,0,1),.026,.0030)
    v,f=lathe([(.449,.010),(.452,.0165),(.470,.0165),(.482,.010),(.486,.002)]);add(v+V(0,.006,0),f,GOLDC,ME);v,f=lathe([(-.232,.004),(-.226,.019),(-.206,.024),(-.190,.021),(-.186,.012)]);add(v-V(0,.009,0),f,GOLDC,ME);wrap(-.13,.09,.0170,BLK,turns=13,fl=1.2);v,f=tb([(0,.026,.36),(0,.026,.44)],.0055,6);add(v-V(0,.062,0),f,GOLDC,ME)
axe();done('axe')
# 3 ---- hammer
s_=.064
def ham(p):
    y,z,x=p[...,1]/s_,-(p[...,2]-.88)/s_,p[...,0]/s_;X,Y,Z=y,z,x;ax=np.abs(X);az=np.abs(Z);tp=.10*np.maximum(ax-1.7,0);d=np.maximum(np.maximum(ax-3.0,np.abs(Y)-1.35-tp),az-1.25-tp);d=smax(d,(np.abs(Y)+az-2.25-1.4*tp)*.707,.05);d=smax(d,(ax+np.abs(Y)-4.05)*.707,.05);d=smax(d,(ax+az-3.95)*.707,.05);d=smax(d,-np.maximum(np.maximum(np.abs(ax-1.30)-.72,np.abs(Y)-.84),1.15-az),.03)
    q=ax-1.30
    for s in(1,-1):yy=.44*np.sin((q+.72)/1.44*math.pi*3)*s;d=smin(d,np.maximum(np.hypot((Y-yy)*.80,az-1.17)-.095,np.abs(q)-.70),.02)
    for xx in(2.28,2.80):d=smin(d,np.maximum(np.maximum(np.abs(ax-xx)-.085,np.abs(Y)-1.42-tp),az-1.32-tp),.02)
    return d*s_
v,f=mc(ham,(-.125,-.225,.76),(.125,.225,1.0),.0026);add(v,f,(.37,.385,.405),ME,tris=6500,ang=30)
v,f=lathe([(-.50,.020),(-.2,.0190),(.3,.0200),(.80,.0225)],14);add(v,f,WOOD,WO);wrap(-.30,.02,.0225,BLK,turns=17);wrap(.36,.58,.0235,LEA,turns=11)
for z in(-.32,.04,.34,.60,.77):ringk((0,0,z),(0,0,1),(0,1,0),.0225,.0052)
v,f=lathe([(-.575,.006),(-.565,.026),(-.535,.035),(-.505,.030),(-.495,.019)]);add(v,f,GOLDC,ME);ringk((0,0,-.605),(1,0,0),(0,1,0),.026,.0058)
for s in(1,-1):
    ringk((s*.0835,0,.88),(1,0,0),(0,1,0),.030,.0042,JADEC,tris=300,m=GL);a=np.linspace(0,2*math.pi,33);v,f=tb(np.stack([np.sin(a)*.045,0*a+s*.1935,.88+np.cos(a)*.045],-1),.0032,6,1,(0,1,0));add(v,f[:-2],JADEC,GL)
done('hammer')
# 4 ---- storm gauntlets, both arms at once in bind space (x = +-.232, y as in the rig)
for s in(1,-1):
    hb,fb=(LH,LF) if s>0 else(RH,RF);X=s*.232
    def sh(fn,nu,nv,c,b,th=.0035,tris=900,m=ME):
        u,v_=np.meshgrid(np.linspace(0,1,nu),np.linspace(0,1,nv),indexing='ij');P=fn(u,v_);N_=np.cross(np.gradient(P,axis=0),np.gradient(P,axis=1));N_/=np.maximum(ln(N_),1e-9)[...,None];ctr=V(X,0,0);sg=np.sign(((P-ctr*V(1,0,1))*V(1,0,1)*N_).sum(-1).mean());N_*=sg;A=P.reshape(-1,3);B_=(P+N_*th).reshape(-1,3);k=nu*nv;q=lambda i,j:i*nv+j;F=[(q(i,j),q(i+1,j),q(i+1,j+1),q(i,j+1)) for i in range(nu-1) for j in range(nv-1)];F2=[tuple(a+k for a in g)[::-1] for g in F];E=[]
        for i in range(nu-1):E+=[(q(i,0),q(i,0)+k,q(i+1,0)+k,q(i+1,0)),(q(i+1,nv-1),q(i+1,nv-1)+k,q(i,nv-1)+k,q(i,nv-1))]
        for j in range(nv-1):E+=[(q(0,j+1),q(0,j+1)+k,q(0,j)+k,q(0,j)),(q(nu-1,j),q(nu-1,j)+k,q(nu-1,j+1)+k,q(nu-1,j+1))]
        add(np.concatenate([A,B_]),F+F2+E,c,m,b,tris,40)
    out_=lambda a:np.stack([np.cos(a)*s,0*a,np.sin(a)],-1)
    for k in range(3):sh(lambda u,v_:V(X,0,0)+out_(np.radians(-150+300*u))*(.074-.003*k+.006*v_)[...,None]+np.stack([0*u,1.155-.058*k-.066*v_-.012*np.cos(np.radians(-150+300*u))*v_,0*u],-1),40,7,(.34,.355,.375),fb)
    for y in(1.150,.985):a=np.radians(np.linspace(-150,150,40));v,f=tb(V(X,y,0)+out_(a)*(.0795 if y>1.1 else .0765),.0042,8,1,(0,1,0));add(v,f,GOLDC,ME,fb)
    sh(lambda u,v_:V(X,0,0)+out_(np.radians(-62+124*u))*(.040+.010*np.sin(v_*math.pi))[...,None]*V(1.05,1,1.15)+np.stack([0*u,.972-.075*v_,0*u],-1),20,8,(.38,.40,.42),hb)
    for k in range(4):
        z=.0355-k*.0228;v,f=tb([(X+s*.030,.892,z),(X+s*.045,.886,z),(X+s*.064,.878,z),(X+s*.082,.866,z)],[.0125,.0120,.0070,.0008],6,1,(0,0,1));add(v,f,GOLDC,ME,hb,ang=20)
    for z in(-.022,0,.022):v,f=tb([(X+s*(.079 if z==0 else .076),1.125,z),(X+s*(.079 if z==0 else .076),1.005,z*.8)],.0036,6,1,(1,0,0));add(v,f,(.45,.85,1.),GL,fb)
    ringk((X+s*.0545,.935,0),(1,0,0),(0,1,0),.013,.0028,(.45,.85,1.),hb,tris=200,m=GL)
done('gauntlets')
# 5 ---- rune bow (left hand)
for s in(1,-1):
    t=np.linspace(0,1,40);P=np.stack([0*t,-.02-.125*np.sin(t*2.35)+.275*t**2.3+.030*np.maximum(t-.86,0)/.14*0,s*(.055+.72*t)],-1);v,f=tb(P,np.interp(t,[0,.1,.5,.85,1],[.021,.024,.0185,.011,.0065]),12,1.45,(1,0,0));f_=f;add(v,f_,(.19,.115,.07),WO,LH,1700);T_=P[-1];t2=np.linspace(0,1,14);Q=T_+np.stack([0*t2,.055*np.sin(t2*1.9),s*(.055*t2-.03*t2**2)],-1);v,f=tb(Q,np.interp(t2,[0,.3,1],[.0085,.0085,.0015]),10,1.3,(1,0,0));add(v,f,BONEC,CL,LH,500)
    for u in(.10,.36,.66,.93):q=P[int(u*39)];tg=P[int(u*39)]-P[int(u*39)-2];tg/=ln(tg);r=np.interp(u,[0,.1,.5,.85,1],[.021,.024,.0185,.011,.0065])*1.32;ringk(q,tg,np.cross(tg,V(1,0,0)),r,.0040,b=LH,tris=260)
    v,f=tb([P[-1]+V(0,.018,s*.006),V(0,.13,0)],.0022,5,1,(1,0,0));add(v,f,JADEC,GL,LH)
    for u in(.20,.28,.46,.54):q=P[int(u*39)];
    v,f=tb(P[6:14]+V(.0,-.024,0),.0030,5,1,(1,0,0));add(v,f,JADEC,GL,LH)
wrap(-.075,.075,.0265,LEA,LH,turns=9,c0=V(0,-.014,0));knot((0,-.043,0),(0,-1,0),(0,0,1),.018,.0028,b=LH);done('bow')
# 6 ---- pistol (right hand; mirrored for the left)
G=lambda P:[(a,b) for a,b in P]
def gun():
    fr=poly([(.066,-.030),(.066,.012),(-.205,.012),(-.205,-.012),(-.075,-.014),(-.060,-.022),(-.012,-.026),(.010,-.034),(.030,-.034)]);sl=poly([(.070,.014),(.074,.022),(.070,.050),(-.225,.050),(-.238,.040),(-.238,.016),(-.232,.012),(.060,.012)]);gr=poly([(.062,-.020),(.070,-.034),(.052,-.092),(.044,-.140),(.034,-.148),(-.012,-.136),(-.016,-.128),(-.004,-.080),(-.002,-.026),(.010,-.018)])
    # profile space: a = along the barrel (negative y is forward), b = up
    def F(fn,w,ch=.0025):return lambda p:smax(fn(p[...,1],p[...,2]),np.abs(p[...,0])-w,ch)
    v,f=mc(lambda p:np.maximum(F(fr,.0125)(p),-np.maximum(np.maximum(np.abs(p[...,1]+.12)-.045,np.abs(p[...,2]+.003)-.0035),.0095-np.abs(p[...,0]))),(-.02,-.22,-.05),(.02,.09,.03),.0016);add(v,f,DARK,ME,tris=1800,ang=30)
    def slide(p):
        d=F(sl,.0150,.0045)(p);a=p[...,1];
        for k in range(7):d=smax(d,-np.maximum(np.abs(a-.018-.0078*k)-.0016,.0132-np.abs(p[...,0])),.0006)
        for k in range(4):d=smax(d,-np.maximum(np.abs(a+.190+.0078*k)-.0016,.0132-np.abs(p[...,0])),.0006)
        d=smax(d,-np.maximum(np.maximum(np.abs(a+.045)-.030,-p[...,0]+.004),np.abs(p[...,2]-.040)-.0085),.001);d=smax(d,-(np.hypot(p[...,0],p[...,2]-.031)-.0075+np.maximum(a+.228,0)*9),.0006);return smax(d,-np.maximum(np.maximum(np.abs(p[...,0])-.0042,np.abs(a+.13)-.075),.0465-p[...,2]),.0008)
    v,f=mc(slide,(-.022,-.25,.005),(.022,.085,.056),.0014);add(v,f,(.30,.31,.33),ME,tris=4200,ang=28)
    v,f=tb([(0,-.228,.031),(0,-.262,.031),(0,-.2625,.031),(0,-.235,.031)],[.0088,.0088,.0052,.0050],16,1,(1,0,0));add(v,f,GOLDC,ME);v,f=tb([(0,-.075,.040),(0,-.018,.040)],.0088,12,1,(1,0,0));add(v,f,GOLDC,ME)
    def grip(p):
        d=F(gr,.0155,.007)(p);n=np.abs(np.sin((p[...,1]*.9+p[...,2])*330))*np.abs(np.sin((p[...,1]*.9-p[...,2])*330));return d+.0009*(1-n)*(np.abs(p[...,0])>.010)
    v,f=mc(grip,(-.024,-.03,-.155),(.024,.08,-.012),.0015);add(v,f,LEA,LE,tris=2600,ang=60)
    for s in(1,-1):knot((s*.0165,.027,-.075),(s,0,0),(0,.35,1),.0125,.0020)
    a=np.linspace(-.15,math.pi*1.02,22);P=[V(0,-.030-.028*math.cos(q)*1.0,-.024-.032*math.sin(q)) for q in a];v,f=tb(P,.0034,8,1.5,(1,0,0));add(v,f,DARK,ME,tris=420);v,f=tb([(0,-.020,-.022),(0,-.026,-.036),(0,-.022,-.048)],[.0042,.0036,.0020],8,.9,(1,0,0));add(v,f,GOLDC,ME)
    for z0,w in((-.225,.0024),(.055,.0058)):v,f=mc(lambda p:smax(np.maximum(np.abs(p[...,0])-w,np.abs(p[...,1]-z0)-.0055),np.abs(p[...,2]-.0525)-.0045,.001),(-.009,z0-.009,.045),(.009,z0+.009,.060),.0009);add(v,f,DARK,ME,tris=160)
    v,f=tb([(0,.076,.022),(0,.088,.036),(0,.083,.044)],[.0052,.0046,.0030],8,.8,(1,0,0));add(v,f,GOLDC,ME)
    for s in(1,-1):v,f=tb([(s*.0152,-.095,.031),(s*.0152,-.182,.031)],.0021,5,1,(1,0,0));add(v,f,JADEC,GL)
    v,f=mc(lambda p:F(poly([(.052,-.138),(.046,-.156),(-.018,-.142),(-.014,-.128)]),.0170,.004)(p),(-.024,-.03,-.165),(.024,.07,-.12),.0018);add(v,f,GOLDC,ME,tris=400)
gun();done('pistol')
# 7 ---- katana
L=.90;n=90;t=np.linspace(0,1,n);zz=.128+L*t;yy=.062*t**2;wd=np.interp(t,[0,.955,1],[.0165,.0122,.0006]);th=np.interp(t,[0,.95,1],[.0040,.0030,.0004]);vv=[];
for i in range(n):
    w=wd[i];tp=yy[i]+(.0122*.0 if t[i]<.955 else (t[i]-.955)/.045*.010)
    vv+=[(0,tp-w,zz[i]),(th[i]*.62,tp-w*.40,zz[i]),(th[i],tp+w*.28,zz[i]),(th[i]*.55,tp+w,zz[i]),(-th[i]*.55,tp+w,zz[i]),(-th[i],tp+w*.28,zz[i]),(-th[i]*.62,tp-w*.40,zz[i])]
f=[(i*7+j,i*7+(j+1)%7,(i+1)*7+(j+1)%7,(i+1)*7+j) for i in range(n-1) for j in range(7)]+[tuple(range(7))[::-1],tuple((n-1)*7+j for j in range(7))]
def ham_(P,C):
    u=(P[:,2]-.128)/L;c=.062*u**2;d=(P[:,1]-c)/np.interp(u,[0,.955,1],[.0165,.0122,.0006]);k=d<-.35;C=np.where(k[:,None],np.array((.90,.92,.94)),np.array((.46,.48,.51)));return C
add(vv,f,STEEL,ME,tris=4000,ang=12,colf=ham_)
v,f=mc(lambda p:smax(np.maximum(np.hypot(p[...,0]*3.0,p[...,1])-.0205,0*p[...,0]-1),np.abs(p[...,2]-.128)-.014,.0015),(-.012,-.024,.108),(.012,.024,.148),.0014);add(v,f,GOLDC,ME,tris=400)
def tsuba(p):
    x,y,z=p[...,0],p[...,1],p[...,2];r=np.hypot(x,y);a=np.arctan2(x,y);d=smax(r-.041-.0022*np.cos(a*4),np.abs(z-.106)-.0038,.002);
    for k in range(4):q=k*math.pi/2+math.pi/4;d=smax(d,-(np.hypot(x-math.sin(q)*.0255,y-math.cos(q)*.0255)-.0085),.001)
    return smin(d,np.maximum(np.abs(r-.040)-.0026,np.abs(z-.106)-.0052),.001)
v,f=mc(tsuba,(-.047,-.047,.098),(.047,.047,.114),.0013);add(v,f,(.30,.27,.22),ME,tris=2600,ang=35);ringk((0,0,.106),(0,0,1),(0,1,0),.0405,.0020)
v,f=tb([(0,0,z) for z in np.linspace(-.176,.100,24)],.0150,16,.76,(0,1,0));add(v,f,(.30,.26,.20),LE,tris=500)
for s in(1,-1):
    for ph in(0,math.pi):
        a=np.linspace(0,5.5*2*math.pi,150);z=np.linspace(-.160,.090,150);v,f=tb(np.stack([np.sin(a*s+ph)*.0163*.78,np.cos(a*s+ph)*.0163,z],-1),.0034,5,1.7,(0,0,1));add(v,f,BLK,LE,tris=1500,ang=60)
v,f=lathe([(-.196,.003),(-.193,.0145),(-.180,.0185),(-.166,.0180),(-.163,.0150)],20);add(v*V(.82,1,1),f,GOLDC,ME);v,f=lathe([(.088,.0160),(.091,.0190),(.099,.0190),(.101,.016)],20);add(v*V(.82,1,1),f,GOLDC,ME)
for s in(1,-1):knot((s*.0145,0,-.045),(s,0,0),(0,0,1),.0105,.0018)
v,f=tb([(0,.0125,.150),(0,.0145,.235)],.0016,5,1,(1,0,0));add(v+V(.0036,-.006,0),f,JADEC,GL);add(v+V(-.0036,-.006,0),f,JADEC,GL);done('katana')
open('weapons.bin','wb').write(struct.pack('<I',len(out))+b''.join(out));print(sum(map(len,out))//1024,'KB')
