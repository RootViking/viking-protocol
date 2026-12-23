# Hair, beard, shades, painted sides and a stand-in bust for the approval preview.
import numpy as np,sys
LO=len(sys.argv)>1 and sys.argv[1]=='lo';PART={}
from PIL import Image,ImageDraw,ImageFilter
from scipy.spatial import cKDTree
from scipy.interpolate import CubicSpline
h=np.load('head.npz');v,N,R,S,C=h['v'],h['N'],h['R'],float(h['S']),h['C'];zf,ytop,chin,e0=float(h['zf']),float(h['ytop']),float(h['chin']),h['ear'];Q=np.load('q.npy');rng=np.random.default_rng(3)
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1));lin=lambda c:np.where(np.array(c)/255<=.04045,np.array(c)/255/12.92,((np.array(c)/255+.055)/1.055)**2.4)
def proj(p):q=(p@R)/S+C;return np.c_[q[:,0],-q[:,1]]
def unproj(px,z):
    a=(np.array([px[0],-px[1],0.])-C)*S;d=R@np.array([0,0,1.]);a=R@a;return a+d*((z-a[2])/d[2])
def save(n,v,N,f,uv,w,c):PART[n]=(v,N,f,np.broadcast_to(w,(len(v),)).astype(float),np.broadcast_to(c,(len(v),3)).astype(float))
def normals(v,f):
    fn=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]);n=np.zeros_like(v)
    for k in range(3):np.add.at(n,f[:,k],fn)
    return n/(np.linalg.norm(n,axis=1,keepdims=True)+1e-12)
uv=proj(v);x,y,z=v.T;ax=abs(x);_p=np.array(Image.open('por.png').convert('RGB')).astype(float);_c=np.median(np.r_[_p[690:740,615:660].reshape(-1,3),_p[770:800,690:720].reshape(-1,3)],0);print('cheek colour',_c)
SKINs,SHADE,HAIR=lin(_c),lin([150,96,62]),lin([24,20,19])
# hairline measured on the portrait
hx=np.array([560,585,612,680,740,795,850,930,975,990,1015]);hy=np.array([470,372,328,303,300,306,298,297,330,385,470])
front=np.interp(uv[:,0],hx,hy)
isF=h['face']>.05
hairF=isF&(uv[:,1]<front+4)&(uv[:,0]>625)&(uv[:,0]<965)
ly=ytop+.002-.30*np.clip(zf-.045-z,0,.03)-.12*np.clip(zf-.075-z,0,1)   # lower edge of the long hair on the sides
ln=ly+.0025*np.sin(z*900)+.0012*rng.normal(size=len(v));side=ss(zf-.026,zf-.034,z+.0015*rng.normal(size=len(v)));hair=side*ss(ln-.007,ln+.007,y);hair=np.maximum(hair,hairF*1.);hair=np.maximum(hair,ss(ytop+.012,ytop+.020,y))
fade=ss(e0[1]+.004,ly,y)*ss(zf-.026,zf-.040,z);fade=np.where(z<zf-.100,ss(e0[1]-.045,ly,y),fade);stip=.74+.26*rng.random(len(v))
plane=ss(.010,-.020,y+.55*(z-(zf-.045)))*ss(zf-.005,zf-.03,z)*.65;c=SKINs*(1-plane)[:,None]+SHADE*plane[:,None]
under=ss(chin+.012,chin-.006,y)*.75;c=c*(1-under)[:,None]+SHADE*.8*under[:,None];jl=np.interp(z,[zf-.125,zf-.080,zf-.018,zf],[chin+.066,chin+.033,chin+.004,chin]);jb=ss(.0015,-.0025,y-jl)*ss(-.075,-.004,y-jl)*ss(zf-.128,zf-.095,z)*.92;c=c*(1-jb)[:,None]+SHADE*.38*jb[:,None];nap=ss(zf-.12,zf-.16,z)*.3;c=c*(1-nap)[:,None]
k=np.clip(fade*stip*.93,0,1);c=c*(1-k)[:,None]+HAIR*k[:,None];c=c*(1-hair)[:,None]+HAIR*hair[:,None]
earm=(np.linalg.norm((v*[0,1,1]-e0*[0,1,1])/[1,.036,.027],axis=1)<1)&(ax>.0745);de=np.stack([ax,y,z],1)-e0;ca,sa=np.cos(.42),np.sin(.42);dx=de[:,0]*ca+de[:,2]*sa;dz=-de[:,0]*sa+de[:,2]*ca;con=(1-ss(.55,1.05,np.hypot(de[:,1]/.021,dz/.0125)))*(1-ss(.0015,.0065,dx));c[earm]=(SKINs*(1-con)[:,None]+SHADE*.42*con[:,None])[earm]
# the portrait is trusted where the surface faces it; sides are painted to match
w=ss(.10,.34,h['face'])*ss(.0625,.0510,ax)*ss(zf-.066,zf-.046,z);w=np.where((z>zf-.012)&(ax<.050),np.maximum(w,ss(-.35,-.05,h['face'])),w);w=np.where(earm,0,w);w*=ss(chin-.006,chin+.006,y);w*=1-hair*ss(front+30,front-10,uv[:,1])
f=h['f'];save('head',v,N,f,uv,w,c)
# portrait texture: drop the coded lenses, keep the painted shadow under the frames
im=Image.open('por.png').convert('RGB');m=Image.new('L',im.size,0);d=ImageDraw.Draw(m);d.polygon([(536,474),(762,458),(752,600),(560,622)],fill=255);d.polygon([(812,456),(1042,452),(1022,612),(830,604)],fill=255);im=Image.composite(Image.new('RGB',im.size,(96,58,36)),im,m.filter(ImageFilter.GaussianBlur(3)));A_=np.array(im).astype(float);gm=np.clip((A_[...,1]-np.maximum(A_[...,0],A_[...,2]*.9)-14)/22,0,1);gm[:960]=0;gm=np.array(Image.fromarray((gm*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2)))[...,None]/255.;Image.fromarray((A_*(1-gm)+np.array([30,31,34])*gm).astype(np.uint8)).save('gtex.png')
tree=cKDTree(v)
def tubes(paths,wid,flat,cols,seg=5):
    V,F,Cc=[],[],[];b=0;an=np.arange(seg)*2*np.pi/seg
    for P,wd,cl in zip(paths,wid,cols):
        P=np.asarray(P);n=len(P);T=np.gradient(P,axis=0);T/=np.linalg.norm(T,axis=1,keepdims=True)+1e-12;up=N[tree.query(P)[1]];X=np.cross(up,T);X/=np.linalg.norm(X,axis=1,keepdims=True)+1e-12;Y=np.cross(T,X)
        V.append((P[:,None]+(wd[:,None,None]*(np.cos(an)[None,:,None]*X[:,None]+flat*np.sin(an)[None,:,None]*Y[:,None]))).reshape(-1,3));i=np.arange(n-1)[:,None]*seg;j=np.arange(seg)[None];A=b+i+j;B=b+i+(j+1)%seg;F.append(np.stack([np.stack([A,B,A+seg],-1),np.stack([B,B+seg,A+seg],-1)],2).reshape(-1,3));Cc.append(np.repeat(np.linspace(.75,1.25,n)[:,None]*cl,seg,0));b+=n*seg
    V=np.concatenate(V);F=np.concatenate(F);return V,F,np.concatenate(Cc)
def put(n,V,F,c):save(n,V,normals(V,F),F,np.zeros((len(V),2)),0,c)
# ---- slicked-back hair in clumps following the skull
cc=np.array([0,ytop-.004,zf-.0935]);ra=np.array([.0790,.0740,.0960]);P_,W_,K_=[],[],[]
def skull(a,b,off):return cc+np.array([np.sin(a),np.cos(a)*np.sin(b),np.cos(a)*np.cos(b)])*(ra+off)
hl=tree.query(np.array([unproj((q,r),zf-.01) for q,r in zip(hx[2:9],hy[2:9])]))[1];hv=(v[hl]-cc)/ra;print('hairline angles',np.degrees(np.arctan2(hv[:,1],hv[:,2])).round(),np.degrees(np.arcsin(np.clip(hv[:,0],-1,1))).round())
ha=np.arcsin(np.clip(hv[:,0],-1,1));hb=np.arctan2(hv[:,1],hv[:,2]);o_=np.argsort(ha)
NH=9 if not LO else 6
for i in range(460 if not LO else 150):
    a=rng.uniform(-1.18,1.18);b0=np.interp(a,ha[o_],hb[o_]) if abs(a)<.75 else np.radians(20)+(abs(a)-.75)*.55;st=rng.random()**1.5 if i>(130 if not LO else 60) else 0;b_=b0+(np.radians(176)-b0)*st*.80;L_=rng.uniform(.55,1.05);t=np.linspace(0,1,NH);bb=b_+L_*t;g_=round(a*9)/9;aa=a+(g_-a)*.45*t+.11*np.sin(g_*7)*t*(1-.4*t)+rng.normal(0,.014)*t
    u=(bb-b0)/(np.radians(176)-b0);lift=(.0015+(.0200+.0010*np.sin(a*9+1))*np.sin(np.clip(u*1.5,0,1)*np.pi/2)**1.0*np.cos(a)**.8*(1-.72*np.clip(u-.40,0,1)/.60))*np.where(u<1,1,.6)+rng.uniform(-.0015,.0022)*(t>0)
    P_.append([skull(p,q,l) for p,q,l in zip(aa,bb,lift)]);wd=rng.uniform(.0034,.0058)*(1 if not LO else 1.75);W_.append(wd*np.sin(np.clip(t*1.12+.10,0,1)*np.pi)**.55*(1-.55*t)+.0002);K_.append(lin([32,29,30])*(rng.uniform(.5,1.2) if rng.random()<.8 else rng.uniform(2.2,4.2)))
V,F,cl=tubes(P_,W_,.62,K_,4 if not LO else 3);put('hair',V,F,cl)
# ---- beard: measured outline, strands falling to a point
tip=unproj((815,1118),Q[152,2]+.010);print('beard tip',tip.round(3),'chin',Q[152].round(3))
poly=Image.new('L',(1600,2000),0);ImageDraw.Draw(poly).polygon([(782,738),(828,738),(852,775),(905,822),(944,858),(940,915),(900,950),(720,950),(672,920),(664,868),(712,822),(764,775)],fill=255);pm=np.array(poly)
ip=np.clip(uv.astype(int),0,[1599,1999]);inb=np.where((pm[ip[:,1],ip[:,0]]>0)&(z>zf-.075)&(y<Q[17,1]-.002)&(h['face']>-.6))[0];P_,W_,K_=[],[],[]
NT=170;ti=inb[rng.integers(len(inb),size=NT)];tp=v[ti];tt=cKDTree(tp);ph=rng.uniform(0,6.28,NT);am=rng.uniform(.0010,.0032,NT);tl=rng.uniform(.55,1.0,NT);tx_=tp[:,0]*rng.uniform(.20,.62,NT)
NB_=8 if not LO else 5
for i in range(1000 if not LO else 200):
    s_=inb[rng.integers(len(inb))];p0=v[s_];n0=N[s_];k=tt.query(p0)[1];L_=tl[k]*rng.uniform(.82,1.04);tipy=tip[1]+.007;end=np.array([tx_[k]+rng.normal(0,.0012),tipy+(1-L_)*(p0[1]-tipy)+abs(tx_[k])*1.05,tip[2]-.004-.35*abs(tx_[k])+rng.normal(0,.0015)+.006*np.sin(ph[k]*3)]);m1=p0+n0*(.007+.005*rng.random())+np.array([0,-.010,.003]);t=np.linspace(0,1,NB_)[:,None];tw=t[:,0]
    B=(1-t)**3*p0+3*(1-t)**2*t*m1+3*(1-t)*t**2*(end+np.array([p0[0]*.60,.020,.007]))+t**3*end;B+=np.c_[np.sin(tw*7.5+ph[k])*am[k],np.zeros(NB_),np.cos(tw*6.5+ph[k])*am[k]]*np.sin(tw*np.pi*.9)[:,None]+np.array([np.sign(p0[0])*.0030*np.cos(ph[k]),0,.0025*np.sin(ph[k]*2)])*t**4
    P_.append(B);W_.append(rng.uniform(.0013,.0026)*(1 if not LO else 2.0)*np.sin(np.clip(tw*1.02+.14,0,1)*np.pi)**.55*(1-.35*tw)+.0001);K_.append(lin([30,25,24])*rng.uniform(.4,1.1) if rng.random()<.90 else lin([62,54,50])*rng.uniform(.6,1.1))
# moustache
vis=np.where((h['face']>.05)&(z>zf-.045))[0];ut=cKDTree(uv[vis])
def onskin(px):d,k=ut.query(px,k=4);w_=1/(d+.5);return (v[vis[k]]*w_[...,None]).sum(1)/w_.sum(1)[:,None],N[vis[k[:,0]]]
for s in(1,-1):
    top=CubicSpline([0,.4,.75,1],np.array([[800+s*7,640],[800+s*52,650],[800+s*96,682],[800+s*124,722]]));bot=CubicSpline([0,.4,.75,1],np.array([[800+s*7,660],[800+s*50,672],[800+s*90,700],[800+s*121,730]]))
    for i in range(150 if not LO else 45):
        u=rng.random()**1.1*.93;q=rng.random();a_=top(u)*(1-q)+bot(u)*q;u2=min(u+rng.uniform(.10,.20),1);q2=np.clip(q+rng.uniform(.0,.35),0,1);b_=top(u2)*(1-q2)+bot(u2)*q2;t=np.linspace(0,1,4)[:,None];B,n_=onskin(a_*(1-t)+b_*t);B=B+n_*(.0003+.0016*np.sin(t*np.pi*.85));P_.append(B);W_.append((.00085 if not LO else .0017)*(1-.8*t[:,0])+.00007);K_.append(lin([32,26,24])*rng.uniform(.5,1.3))
V,F,cl=tubes(P_,W_,.8,K_,3);put('beard',V,F,cl)
# ---- gold rectangular shades, corners measured on the portrait
zs=max(Q[[9,8,168,6,107,336],2].max(),0)+.0065;wrap=lambda X:zs-2.6*X*X
def place(q):return np.array([q[0],q[1],wrap(q[0])+.10*(q[1]-GY)]) # level frame, sized from the portrait
GY=(unproj((652,480),zs)[1]+unproj((652,604),zs)[1])/2;GH=.0212;GX0,GX1=.0100,.0690;print('shades centre',GY,'nose z',Q[1,2])
def rnd(P,r=.0085,m=7):
    P=np.array(P,float);o=[]
    for i in range(len(P)):
        a,b,c_=P[i-1],P[i],P[(i+1)%len(P)];u=b+(a-b)/np.linalg.norm(a-b)*r;w_=b+(c_-b)/np.linalg.norm(c_-b)*r
        for t in np.linspace(0,1,m):o.append((1-t)**2*u+2*t*(1-t)*b+t*t*w_)
    return np.array(o)
def ring(P,r,flat=1.,closed=True,seg=8):
    P=np.array(P);n=len(P);T=(np.roll(P,-1,0)-np.roll(P,1,0)) if closed else np.gradient(P,axis=0);T/=np.linalg.norm(T,axis=1,keepdims=True);up=np.array([0,0,1.]) if closed else np.array([0,1.,0]);X=np.cross(up,T);X/=np.linalg.norm(X,axis=1,keepdims=True)+1e-9;Y=np.cross(T,X);an=np.arange(seg)*2*np.pi/seg;V=(P[:,None]+r*(np.cos(an)[None,:,None]*X[:,None]+flat*np.sin(an)[None,:,None]*Y[:,None])).reshape(-1,3);F=[]
    for i in range(n if closed else n-1):
        for k in range(seg):A,B,C_,D=i*seg+k,i*seg+(k+1)%seg,((i+1)%n)*seg+k,((i+1)%n)*seg+(k+1)%seg;F+=[[A,B,C_],[B,D,C_]]
    return V,np.array(F)
GV,GF,LV,LF_=[],[],[],[];gb=lb=0
def gold(V,F):
    global gb
    GV.append(V);GF.append(F+gb);gb+=len(V)
for sgn in(-1,1):
    cor=[(sgn*GX0,GY+GH*.97),(sgn*GX1,GY+GH*1.02),(sgn*(GX1-.0045),GY-GH*.98),(sgn*(GX0+.0085),GY-GH*.96)]
    p2=rnd(cor);P3=np.array([place(q) for q in p2]);gold(*ring(P3,.00135,1.5));cen=p2.mean(0);rs=[1.,.75,.5,.25,0.];g=np.array([[place(cen+(q-cen)*r)+[0,0,.0016*(1-r*r)] for q in p2] for r in rs]).reshape(-1,3);n=len(p2);F=[[i*n+k,i*n+(k+1)%n,(i+1)*n+k] for i in range(4) for k in range(n)]+[[i*n+(k+1)%n,(i+1)*n+(k+1)%n,(i+1)*n+k] for i in range(4) for k in range(n)];LV.append(g);LF_.append(np.array(F)+lb);lb+=len(g)
    o=place((sgn*(GX1+.0035),GY+GH*.55));et=np.array([sgn*(e0[0]-.001),e0[1]+.0265,e0[2]+.010]);side_=[o,o+[sgn*.0035,0,-.010],[sgn*(max(ax[(abs(y-et[1])<.006)&(abs(z-(zf-.045))<.01)].max(),.074)+.003),et[1]+.001,zf-.045],[sgn*(ax[(abs(y-et[1]-.002)<.005)&(abs(z-(zf-.066))<.008)].max()+.0025),et[1],zf-.066],et+[0,0,-.004]];t=np.arange(5);gold(*ring(CubicSpline(t,np.array(side_))(np.linspace(0,4,26)),.0017,2.1,False))
    b=place((sgn*(GX1+.0012),GY+GH*.55));bx=np.array([[i,j,k] for i in(-1,1) for j in(-1,1) for k in(-1,1)])*[.0036,.0046,.0022]+b+[0,0,-.001];gold(bx,np.array([[0,1,3],[0,3,2],[4,6,7],[4,7,5],[0,4,5],[0,5,1],[2,3,7],[2,7,6],[0,2,6],[0,6,4],[1,5,7],[1,7,3]]))
for yy,r in((GY+GH*.70,.0026),):gold(*ring(CubicSpline([0,1,2],np.array([place((-GX0-.0006,yy)),place((0,yy+.0012))+[0,0,.002],place((GX0+.0006,yy))]))(np.linspace(0,2,14)),r,1.4,False))
V=np.concatenate(GV);F=np.concatenate(GF);put('gold',V,F,np.array([1.,.62,.20])*.95);V=np.concatenate(LV);F=np.concatenate(LF_);nn=normals(V,F);cx_=np.sign(V[:,0])*.039;nn=np.c_[5.2*V[:,0]+3.2*(V[:,0]-cx_),4.2*(V[:,1]-V[:,1].mean()),np.ones(len(V))];nn/=np.linalg.norm(nn,axis=1,keepdims=True);save('lens',V,nn,F,np.zeros((len(V),2)),0,np.array([.0035,.0075,.0065])[None]*(1+2.6*ss(-.4,1,(V[:,1]-GY)/GH+.35*np.sin(V[:,0]*60)))[:,None])

from skimage.measure import marching_cubes
g=[np.arange(-.055,.055,.004),np.arange(tip[1]-.01,chin+.045,.004),np.arange(zf-.085,zf+.050,.004)];G=np.stack(np.meshgrid(*g,indexing='ij'),-1);G[...,0]=abs(G[...,0])
def cone(a,b,ra,rb):a,b=np.array(a),np.array(b);d=b-a;t=np.clip((G-a)@d/(d@d),0,1);return np.linalg.norm(G-a-t[...,None]*d,axis=-1)-(ra+(rb-ra)*t)
def sm(a,b,k):q=np.maximum(k-abs(a-b),0)/k;return np.minimum(a,b)-q*q*k*.25
D=sm(cone([0,chin-.004,zf-.020],[0,tip[1]+.020,tip[2]-.012],.030,.0035),cone([.004,chin+.002,zf-.022],[.024,chin+.008,zf-.030],.024,.017),.02);cv,cf,_,_=marching_cubes(D,0,spacing=(.004,)*3);cv+=[g[0][0],g[1][0],g[2][0]];put('core',cv,cf,lin([22,18,17]))
np.savez('game_lo.npz' if LO else 'game_hi.npz',**{f'{k}_{q}':a for k,t in PART.items() for q,a in zip('vnfwc',t)},R=R,S=S,C=C,zf=zf,chin=chin)
for k,t in PART.items():print(k,len(t[0]),len(t[2]))
