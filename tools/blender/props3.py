# Set dressing sculpted in Blender: carved frieze, beast corbels, fallen column, rock heaps, battle remains, candles, ivy
import sys,math;sys.path.insert(0,'.')
src=open('props2.py').read();i=src.index("which=sys.argv[1:]");exec(src[:i]);j=src.index("def mc(");k=src.index("if 'tree' in which:");exec(src[j:k])
which=sys.argv[1:] or ['frieze','corbel','column','heap','remains','candles','flames','ivy'];SC=1.
if 'lo' in which:SC=.22;which=[w for w in which if w!='lo'] or ['frieze','corbel','column','heap','remains','candles','flames','ivy']
sfx='' if SC==1. else '_lo'
def out(n,v,f,t,*a):
    finish(n+sfx,v,f,max(40,int(t*SC)),*a)
def hull(pts):
    b=bmesh.new()
    for p in pts:b.verts.new(p)
    r=bmesh.ops.convex_hull(b,input=b.verts);bmesh.ops.delete(b,geom=[g for g in r['geom_interior'] if isinstance(g,bmesh.types.BMVert)],context='VERTS');bmesh.ops.dissolve_limit(b,angle_limit=.16,verts=b.verts,edges=b.edges)
    bmesh.ops.bevel(b,geom=list(b.edges),offset=.018*float(np.ptp(np.array(pts),axis=0).max())+.002,segments=1,affect='EDGES');b.verts.index_update();v=np.array([x.co[:] for x in b.verts]);f=[[x.index for x in q.verts] for q in b.faces];b.free();return v,f
def join(L):
    V_=[];F_=[];o=0
    for v,f in L:V_.append(np.asarray(v,float));F_+=[[int(x)+o for x in q] for q in f];o+=len(v)
    return np.concatenate(V_),F_
def rot(ax,a):
    c,s=math.cos(a),math.sin(a);return np.array({'x':[[1,0,0],[0,c,-s],[0,s,c]],'y':[[c,0,s],[0,1,0],[-s,0,c]],'z':[[c,-s,0],[s,c,0],[0,0,1]]}[ax])
def rock(rng,s):p=rng.normal(size=(16,3));p/=np.linalg.norm(p,axis=1)[:,None];p*=rng.uniform(.75,1.,(16,1));return hull(p*V(1,.72,.86)*s)
if 'frieze' in which: # 2.5 m wide plinth, x along the wall, z out of it, tiles left to right
    def fr(p):
        x,y,z=p[...,0],p[...,1],p[...,2];w=2*math.pi/1.25
        d=np.maximum(y-.98,z-.16);d=smin(d,np.maximum(np.abs(y-.07)-.10,z-.30),.03);d=smin(d,np.maximum(np.abs(y-.90)-.055,z-.27),.03);d=smin(d,np.maximum(np.abs(y-.98)-.035,z-.22),.02)
        Y=(y-.50)
        for s,ph in((1,0),(-1,0),(1,math.pi/2)):
            am=.20 if ph==0 else .10;c=s*am*np.sin(w*x+ph)
            sl=np.sqrt(1+(am*w*np.cos(w*x+ph))**2);q=np.abs(Y-c)/sl;h=.205+.020*s*np.cos(w*x+ph);band=smax(q-.052,z-h,.02);band=smax(band,-np.maximum(np.maximum(.012-q,.012-q),h-.012-z),.006);d=smin(d,band,.012)
        for k in(-1.25,-.625,0,.625,1.25):d=smin(d,smax(np.hypot(x-k,Y)-.035,z-.245,.02),.01)
        n=np.sin(x*2*math.pi/2.5*7+1)*np.sin(y*19)*.5+np.sin(x*2*math.pi/2.5*13+y*31)*np.sin(z*37+y*11)*.5;chip=np.sin(x*2*math.pi/2.5*3+y*5)*np.sin(x*2*math.pi/2.5*5-y*3+2);return smax(d+.0045*n,-(z+.1),.01)+np.where(chip>.86,(chip-.86)*.35*(z>.2),0)
    v,f=mc(fr,(-1.25,-.05,-.06),(1.25,1.06,.36),.0125);v[:,0]=np.clip(v[:,0],-1.25,1.25);out('frieze',v,f,620,48,.35,.0006)
if 'corbel' in which: # a beast's head gripping the wall, z out, about 1.7 m tall
    def co(p):
        q=ab(p);x,y,z=q[...,0],q[...,1],q[...,2]
        d=rbox(p,(0,.62,-.05),(.36,.20,.16),.03);d=smin(d,rbox(p,(0,.86,.06),(.44,.06,.30),.02),.02)
        nk=cone(p,(0,.25,-.05),(0,.42,.40),.34,.30);d=smin(d,nk,.10);sk=ell(p,(0,.42,.55),(.30,.27,.36));d=smin(d,sk,.08);sn=cone(p,(0,.36,.72),(0,.24,1.12),.20,.13);d=smin(d,sn,.06);jaw=cone(p,(0,.12,.52),(0,.00,.96),.17,.085);d=smin(d,jaw,.03)
        d=smax(d,-cone(p,(0,.185,.70),(0,.10,1.16),.035,.055),.02);br=cone(q,(.05,.58,.80),(.26,.62,.52),.065,.075);d=smin(d,br,.03);d=smax(d,-ell(q,(.155,.485,.80),(.062,.045,.07)),.015);d=smin(d,ell(q,(.150,.480,.775),(.042,.036,.045)),.004);d=smax(d,-ell(q,(.055,.31,1.235),(.035,.03,.05)),.015)
        hz=[(.20,.62,.42),(.34,.86,.28),(.50,1.00,.30),(.58,1.02,.52),(.50,.90,.70)];rr=[.115,.10,.085,.062,.02]
        for a,b,r1,r2 in zip(hz[:-1],hz[1:],rr[:-1],rr[1:]):
            c=cone(q,a,b,r1,r2);d=smin(d,c+.010*np.sin(ln(q-V(*hz[0]))*46),.03)
        for i in range(5):t=i/4;d=np.minimum(d,cone(q,(.115-.02*t,.205-.085*t,.74+.36*t),(.105-.02*t,.115-.085*t,.75+.37*t),.022,.004))
        for i in range(4):t=i/3;d=np.minimum(d,cone(q,(.085-.02*t,.13-.075*t,.72+.22*t),(.09-.02*t,.20-.075*t,.73+.23*t),.018,.003))
        an=np.arctan2(p[...,0],p[...,1]-.3);man=np.sin(an*13)*np.sin(z*9+3*np.cos(an*4));d=d+.012*man*ss(.5,.2,z)*ss(-.1,.05,z)+.004*np.sin(x*40)*np.sin(y*37)*np.sin(z*43)
        for i in range(3):d=smax(d,-(np.abs(z-(.80+.10*i)+.5*(y-.3))-.007-np.maximum(0,.0)),.012) if False else d
        return smax(d,-(z+.14),.01)
    v,f=mc(co,(-.75,-.25,-.16),(.75,1.25,1.40),.017);out('corbel',v,f,5200,45,.4,.0006)
if 'column' in which: # a fallen fluted column, broken into three drums, along x
    rng=np.random.default_rng(3);L=[]
    def drum(L0,seed):
        r=np.random.default_rng(seed);ph=r.uniform(0,6,6)
        def g(p):
            x,y,z=p[...,0],p[...,1],p[...,2];a=np.arctan2(y,z);rd=np.hypot(y,z);fl=np.abs(np.sin(a*8));d=rd-(.62-.05*(1-fl)**1.6*1.0);e=L0/2+.10*np.sin(y*5+ph[0])*np.sin(z*4+ph[1])+.05*np.sin(y*13+ph[2])*np.cos(z*11+ph[3]);d=smax(d,np.abs(x)-e,.03);c=np.sin(x*3+ph[4])*np.sin(a*2+ph[5]);return d+np.where(c>.6,(c-.6)*.30,0)+.006*np.sin(x*31)*np.sin(a*19)
        return mc(g,(-L0/2-.2,-.72,-.72),(L0/2+.2,.72,.72),.035)
    x=-2.6
    for i,(l,yaw,dz,ro) in enumerate(((2.1,.06,0,.3),(1.5,-.16,.10,1.4),(1.0,.55,.28,2.6))):
        v,f=drum(l,i);v=v@rot('x',ro).T@rot('y',yaw).T;L.append((v+V(x+l/2,.58,dz),f));x+=l+.18+.12*i
    for i in range(16):v,f=rock(rng,rng.uniform(.07,.24));a=rng.uniform(-3,3.2);v=v@rot('y',rng.uniform(0,6)).T;L.append((v+V(a,-v[:,1].min()-.03,rng.choice([-1,1])*rng.uniform(.6,1.15)),f))
    v,f=join(L);out('column',v,f,5200,40,.5,.0005)
if 'heap' in which:
    rng=np.random.default_rng(8);L=[]
    for i in range(46):
        s=rng.uniform(.10,.42)*(1.1 if i<14 else .55);r=abs(rng.normal(0,.62));a=rng.uniform(0,6.28);v,f=rock(rng,s);v=v@rot('x',rng.uniform(0,6)).T@rot('y',rng.uniform(0,6)).T;L.append((v+V(math.cos(a)*r*1.25,max(0,.42-.36*r)*rng.uniform(.4,1.)-v[:,1].min()*.55-.03,math.sin(a)*r),f))
    for i in range(3): # worked blocks, corners broken off
        h=V(.34,.17,.22)*rng.uniform(.8,1.25);c=np.array([[x,y,z] for x in(-1,1) for y in(-1,1) for z in(-1,1)],float)*h;c=np.concatenate([c*(1-.0),c*V(.8,1,1),c*V(1,1,.75)]);c=c[rng.permutation(len(c))[:20]];v,f=hull(c);v=v@rot('z',rng.uniform(-.7,.7)).T@rot('y',rng.uniform(0,6)).T;L.append((v+V(rng.uniform(-.7,.7),.30+.12*i,rng.uniform(-.4,.4)),f))
    v,f=join(L);out('heap',v,f,2200,30,.5,.0004)
if 'remains' in which: # swords driven into the ground, a split helm, spear hafts
    L=[];rng=np.random.default_rng(12)
    def sword(L0,w):
        def g(p):
            x,y,z=p[...,0],p[...,1],p[...,2];W=w*(1-.25*np.clip(y/L0,0,1));nt=.012*np.maximum(0,np.sin(y*41)*np.sin(y*17+1)-.45);b=smax((np.abs(x)/(W-nt)+np.abs(z)/.0095-1)*.0085,np.maximum(-y,y-L0),.004);b=smax(b,-np.maximum(np.hypot(x,(np.abs(z)-.014)*2.)-.010,y-L0*.75),.002)
            gd=np.maximum(np.maximum(np.abs(y+.02)-.022,np.abs(x)-.125),np.abs(z)-.022);gr=np.hypot(x,z)-.017-.0025*np.sin(y*150);gr=np.maximum(gr,np.maximum(y,-y-.17));pm=ell(p,(0,-.195,0),(.042,.032,.024));return np.minimum(np.minimum(b,gd),np.minimum(gr,pm))
        return mc(g,(-.14,-.24,-.032),(.14,L0+.02,.032),.0055,40)
    for (x,z,ti,ya,l) in((-.55,.1,.22,.4,.86),(.35,-.42,-.30,1.9,.92),(.70,.38,.16,3.6,.80)):
        v,f=sword(l,.031);v=v@rot('x',math.pi).T;v=v-V(0,v[:,1].min()+.24,0);v=v@rot('z',ti).T@rot('y',ya).T;L.append((v+V(x,0,z),f))
    v,f=sword(.88,.03);v=v@rot('z',math.pi/2+.03).T@rot('y',.8).T@np.eye(3);L.append((v+V(.35,.03,.62),f))
    def helm(p):
        x,y,z=p[...,0],p[...,1],p[...,2];o=ell(p,(0,0,0),(.125,.155,.145));i=ell(p,(0,-.006,0),(.117,.147,.137));d=smax(o,-i,.002);d=smax(d,-y-.045,.003);d=np.minimum(d,smax(np.abs(ell(p,(0,0,0),(.130,.160,.150)))-.004,np.abs(y+.03)-.018,.002));d=np.minimum(d,smax(np.abs(x)-.012,np.maximum(np.abs(o-.004)-.005,-y-.04),.002));d=np.minimum(d,smax(np.abs(x)-.016,np.maximum(np.abs(z-.143)-.006,np.abs(y+.075)-.06),.003));cut=np.abs(x-.05-.3*(y-.05))-.006;return smax(d,-np.maximum(np.maximum(cut,-(y-.05)),-z+.01),.002)
    v,f=mc(helm,(-.15,-.16,-.17),(.15,.18,.17),.0065,40);v=v@rot('x',-.55).T@rot('z',.5).T;L.append((v+V(-.1,.10,.45),f))
    for i,(a,b) in enumerate((((-1.,.02,-.35),(.7,.05,-.62)),((-.9,.0,.75),(-.35,1.15,.55)))):v,f=tubes([(np.linspace(V(*a),V(*b),9),.017)],8);L.append((v,f))
    v,f=join(L);out('remains',v,f,3400,40,.25,.0003)
C=[(0,0,.34,.050),(.13,.05,.20,.042),(-.11,.07,.25,.045),(.05,-.13,.15,.05),(-.09,-.10,.11,.040),(.20,-.08,.09,.045),(-.21,-.02,.16,.036)]
if 'candles' in which:
    def ca(p):
        x,y,z=p[...,0],p[...,1],p[...,2];d=smax(np.hypot(x,z)-.30-.03*np.sin(np.arctan2(x,z)*5+1),np.maximum(y-.022-.012*np.sin(x*21)*np.sin(z*19),-y-.03),.02)
        for cx,cz,h,r in C:
            a=np.arctan2(x-cx,z-cz);q=np.hypot(x-cx,z-cz);dr=.010*np.maximum(0,np.sin(a*4+cx*40))**3*ss(h*.1,h*.9,y);c=smax(q-r-dr-.012*ss(.06,0,y),np.maximum(y-h-.012*np.sin(a*2+cx*50),-y-.02),.008);c=smax(c,-ell(p,(cx,h+.012,cz),(r*.72,.026,r*.72)),.006);d=smin(d,c,.018);d=np.minimum(d,np.maximum(np.hypot(x-cx,z-cz)-.0035,np.maximum(y-h-.018,h-.03-y)))
        return d
    v,f=mc(ca,(-.36,-.03,-.36),(.36,.40,.36),.0085,30);out('candles',v,f,2600,50,.2,.0003)
if 'flames' in which:
    L=[]
    for cx,cz,h,r in C:
        t=np.linspace(0,1,7);L.append(tubes([(np.stack([0*t+cx,h+.012+t*.060,0*t+cz],-1),np.array([.003,.009,.0115,.0095,.006,.003,.0008]))],6))
    v,f=join(L);finish('candleflames'+sfx,v,f,600,80,.1,.0001)
if 'ivy' in which: # climbs a wall: x along, y up, z out. Stems plus folded leaves
    rng=np.random.default_rng(17);P=[];lv=[];lf=[]
    def stem(p,a,L0,r,l):
        n=int(L0/.09);q=[p.copy()];
        for i in range(n):
            a+=rng.normal(0,.20)-(a-math.pi/2)*.05;p=p+V(math.cos(a)*.09,math.sin(a)*.09,0);z=.03+.035*abs(math.sin(i*.7+a));q.append(V(p[0],p[1],z))
            if l<2 and rng.random()<.13:stem(p.copy(),a+rng.choice([-1,1])*rng.uniform(.5,1.1),L0*(1-i/n)*rng.uniform(.4,.75),r*.6,l+1)
            for _ in range(rng.integers(1,3)):
                s=rng.uniform(.08,.155);c=V(p[0]+rng.normal(0,.07),p[1]+rng.normal(0,.07),z+rng.uniform(.01,.10));k=len(lv);an=rng.normal(-math.pi/2,.7);d=V(math.cos(an),math.sin(an),rng.uniform(-.1,.35));e=V(-math.sin(an),math.cos(an),0);nn=V(0,0,1)
                for t,w,o in((0,0,0),(.30,.52,.22),(.30,-.52,.22),(.62,.30,.10),(.62,-.30,.10),(1.05,0,-.08),(.35,0,0)):lv.append(c+d*t*s+e*w*s+nn*o*s*.55)
                lf.extend([[k,k+1,k+6],[k+6,k+1,k+3],[k+6,k+3,k+5],[k,k+6,k+2],[k+6,k+4,k+2],[k+6,k+5,k+4]])
        if len(q)>3:P.append((np.array(q),np.linspace(r,r*.3,len(q))))
    for x0 in(-.6,0.,.55):stem(V(x0,0,.03),math.pi/2+rng.normal(0,.25),rng.uniform(2.6,4.2),.022,0)
    if SC<1:lf=lf[:len(lf)//6*6];lf=[q for i in range(0,len(lf),18) for q in lf[i:i+6]]
    sv,sf=tubes(P,4);print('leaves',len(lf)//6,flush=True);out('ivystem',sv,sf,1100,80,.2,.0002)
    lv=np.array(lv);lf2=[q for q in lf]+[q[::-1] for q in lf]
    n=np.zeros_like(lv)
    for q in lf:
        a,b,c=lv[q[0]],lv[q[1]],lv[q[2]];nn=np.cross(b-a,c-a);nn=nn if nn[2]>0 else -nn
        for w in q:n[w]+=nn
    n/=np.maximum(np.linalg.norm(n,axis=1),1e-9)[:,None];used=np.unique(np.array(lf));mp=-np.ones(len(lv),int);mp[used]=range(len(used));dp=np.zeros(len(used),np.dtype([('p','<f4',3),('n','i1',3),('s','u1')]));P0=lv[used].copy();P0[:,2]+=0;dp['p']=P0*(1. if SC==1 else V(1,1,1));dp['n']=np.round(n[used]*127);dp['s']=np.clip(90+P0[:,2]*1200+rng.normal(0,34,len(used)),40,255)
    tri=[]
    for q in lf:
        a,b,c=lv[q[0]],lv[q[1]],lv[q[2]];q=q if np.cross(b-a,c-a)[2]>0 else q[::-1];tri+=[mp[x] for x in q]
    with open('ivyleaf'+sfx+'.bin','wb') as fo:fo.write(struct.pack('<II',len(used),len(tri)));fo.write(dp.tobytes());fo.write(np.array(tri,'<u4').tobytes())
    print('ivyleaf',len(used),len(tri)//3)
