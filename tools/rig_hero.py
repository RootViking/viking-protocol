# Rigs the supplied sculpt: hollow cloth coat, new legs and fists, colours, bone weights, two detail levels.
import trimesh,numpy as np,struct,json,sys
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree
from skimage.measure import marching_cubes
import fast_simplification as fs
SC=1.067
HIPS,SPINE,CHEST,HEAD,LA,LF,LH,RA,RF,RH,LT,LS,LFT,RT,RS,RFT,TAIL=range(17);SK=17
CLOTH,SKIN,METAL,GLOW,MASK,FLOOR,STONE,HAIR,LENS,LEATHER=range(10)
S=np.array([.185,1.40,-.035]);E=np.array([.228,1.145,-.035]);W=np.array([.252,.885,.055])
B=np.array([[0,1.0,0],[0,1.14,0],[0,1.35,0],[0,1.585,-.012],[.200,1.494,-.02],[.200,1.218,-.02],[.200,.923,-.02],[-.200,1.494,-.02],[-.200,1.218,-.02],[-.200,.923,-.02],[.10,.97,0],[.10,.53,0],[.10,.09,0],[-.10,.97,0],[-.10,.53,0],[-.10,.09,0],[0,1.0,-.06]])
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
m=trimesh.load('m.glb',force='mesh',process=False);V=np.array(m.vertices);F=np.array(m.faces);N=np.array(m.vertex_normals)
ed=np.r_[F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]];L=np.linalg.norm(V[ed[:,0]]-V[ed[:,1]],axis=1);G=coo_matrix((L,(ed[:,0],ed[:,1])),(len(V),)*2).tocsr()
x,y,z=V.T;ax=abs(x)
# ---- arms by distance along the surface from the fingertips
armg=[]
for s in(1,-1):
    c=np.where((x*s>.243)&(y<.795)&(y>.755)&(z>.03))[0];armg.append(dijkstra(G,directed=False,indices=c,min_only=True))
g=np.where(x>0,armg[0],armg[1]);uarm=(1.36-y)  # height based ramp near the shoulder
def segd(p,a,b):d=b-a;t=np.clip((p-a)@d/(d@d),0,1);return np.linalg.norm(p-a-t[:,None]*d,axis=1)
Vm=np.c_[ax,y,z];axd=np.minimum(np.minimum(segd(Vm,S,E),segd(Vm,E,W)),segd(Vm,W,np.array([.272,.76,.08])))
isarm=(g<.60)&(axd<.115)&np.where(y>.872,ax>np.interp(y,[.872,.9,1.0,1.1,1.19,1.27,1.31,1.36],[.207,.205,.193,.176,.166,.166,.172,.185]),(g<.175)&(y>.70))
from scipy.sparse.csgraph import connected_components
keep=np.zeros(len(V),bool)
for s in(1,-1):
    k=np.where(isarm&(x*s>0))[0];nc,lb=connected_components(G[k][:,k],False);keep[k[lb==np.bincount(lb).argmax()]]=1
isarm=keep
# ---- regions
boot=(y<.232)&(((ax-.16)/.09)**2+((z-.035)/.20)**2<1.3)
ang=np.arctan2(x,z);rad=np.hypot(x,z);coat=(y<.80)&(y>.20)&~isarm&~boot
ai=((ang+np.pi)/(2*np.pi)*48).astype(int)%48;yi=(y/.02).astype(int);R=np.zeros((48,100))
for a,b,r in zip(ai[coat],yi[coat],rad[coat]):R[a,b]=max(R[a,b],r)
R=np.max([np.roll(R,k,0) for k in(-1,0,1)],0);nr=(N[:,0]*x+N[:,2]*z)/(rad+1e-9);inner=coat&((nr<np.where(y<.26,-.45,-.05))|(rad<.70*R[ai,yi]))
hand=isarm&(y<.872)
kill=inner|hand|((y<.45)&~boot&~coat&~isarm)
fk=~kill[F].any(1)
_f=F[fk];_e=np.r_[_f[:,[0,1]],_f[:,[1,2]]];_n,_l=connected_components(coo_matrix((np.ones(len(_e)),(_e[:,0],_e[:,1])),(len(V),)*2),False);_c=np.bincount(_l);fk&=_c[_l[F[:,0]]]>1500
fb=boot[F].all(1);head=(V[F].mean(1)[:,1]>1.425)&(ax[F].mean(1)<.12)&~fb
front=(V[F][:,:,2].min(1)>0)&(np.sign(V[F][:,:,0]).min(1)!=np.sign(V[F][:,:,0]).max(1))&(V[F][:,:,1].max(1)<.93)&(V[F][:,:,1].min(1)>.2) # open the coat from the waist
back=(V[F][:,:,2].max(1)<0)&(np.sign(V[F][:,:,0]).min(1)!=np.sign(V[F][:,:,0]).max(1))&(V[F][:,:,1].max(1)<.62)
parts={'boot':F[fb],'head':F[fk&head&~fb],'body':F[fk&~head&~fb&~front&~back]}
def sub(f):
    u,i=np.unique(f,return_inverse=True);return V[u],i.reshape(-1,3),u
def simp(v,f,t):
    if t>=len(f):return v,f
    import subprocess;open('/tmp/vp_in.bin','wb').write(struct.pack('<III',len(v),len(f)*3,int(t)*3)+v.astype('<f4').tobytes()+f.astype('<u4').tobytes());print(subprocess.run(['node','simp.js'],capture_output=True,text=True).stdout.strip());g=np.frombuffer(open('/tmp/vp_out.bin','rb').read(),'<u4').reshape(-1,3).astype(int);u,i=np.unique(g,return_inverse=True);return v[u],i.reshape(-1,3)
tree=cKDTree(V);Barm=isarm.astype(float)
# ---- cloth chains: 8 around, 3 long. bind joints in final space
CA=(np.arange(8)+.5)*np.pi/4;CY=np.array([1.0,.74,.49,.235])
def coatR(a,yy):
    b=int(((a+np.pi)%(2*np.pi))/(2*np.pi)*48)%48;return R[b,min(int(yy/SC/.02),39)]*SC if yy/SC<.8 else .17
CJ=np.array([[[np.sin(a)*(coatR(a,yy) if yy<.85 else .175),yy,np.cos(a)*(coatR(a,yy) if yy<.85 else .135)] for yy in CY] for a in CA])
def skirtw(p):
    n=len(p);a=np.arctan2(p[:,0],p[:,2])%(2*np.pi);k=a/(np.pi/4)-.5;k0=np.floor(k).astype(int);f=k-k0;c0=k0%8;c1=(k0+1)%8
    fr=((c0==7)&(p[:,1]<1.0));f=np.where(fr,(f>.5)*1.,f);bk=((c0==3)&(p[:,1]<.66));f=np.where(bk,(f>.5)*1.,f);f=ss(0.,1.,f)
    yy=p[:,1];h=np.zeros(n,int);t=np.zeros(n)  # two bones along the chain with soft joints
    h=np.where(yy>CY[1],0,np.where(yy>CY[2],1,2));t=np.where(yy>CY[1]+.05,0,np.where(yy>CY[1]-.05,(CY[1]+.05-yy)/.1,np.where(yy>CY[2]+.05,0,np.where(yy>CY[2]-.05,(CY[2]+.05-yy)/.1,0))))
    h=np.where(yy>CY[1]-.05,0,np.where(yy>CY[2]-.05,1,2));h1=np.minimum(h+1,2)
    id=np.stack([SK+c0*3+h,SK+c0*3+h1,SK+c1*3+h,SK+c1*3+h1],1);w=np.stack([(1-f)*(1-t),(1-f)*t,f*(1-t),f*t],1)
    top=ss(1.03,.93,yy)[:,None];return id,w,top[:,0]
def top4(I,Wt):
    o=np.argsort(-Wt,1)[:,:4];I=np.take_along_axis(I,o,1);Wt=np.take_along_axis(Wt,o,1);return I,Wt/Wt.sum(1,keepdims=True)
def torso(yy):
    n=len(yy);W0=np.zeros((n,4));a=ss(1.03,1.13,yy);b=ss(1.19,1.34,yy);W0[:,0]=1-a;W0[:,1]=a*(1-b);W0[:,2]=a*b;return W0
def rotto(a,b):
    a=a/np.linalg.norm(a);b=b/np.linalg.norm(b);v=np.cross(a,b);c=a@b;K=np.array([[0,-v[2],v[1]],[v[2],0,-v[0]],[-v[1],v[0],0]]);return np.eye(3)+K+K@K/(1+c)
def body(v):
    p=v*SC;s=np.sign(v[:,0]);arm=Barm[tree.query(v)[1]]
    sm=np.array([np.average(Barm[i],weights=None) for i in tree.query(v,k=24)[1]]) if len(v)<4e5 else arm
    top=ss(1.49,1.405,v[:,1]+.25*(np.abs(v[:,0])-.19)*0)*0
    out=ss(.150,.205,np.abs(v[:,0]))*ss(1.455,1.36,v[:,1]);wa=np.where(sm>.5,1.,0.);wa=np.maximum(wa*ss(1.44,1.33,v[:,1]),np.where(sm>.5,0,out*ss(1.20,1.27,v[:,1]))*(v[:,1]>1.27))
    wa=np.where((v[:,1]<1.27),(sm>.5)*1.,np.clip(wa,0,1));wa=np.where(v[:,1]<.862,0.,wa)
    I=np.zeros((len(v),11),int);Wt=np.zeros((len(v),11));I[:,0:3]=[HIPS,SPINE,CHEST];Wt[:,:3]=torso(p[:,1])[:,:3]
    id,w,t=skirtw(p);I[:,3:7]=id;Wt[:,3:7]=w*t[:,None];Wt[:,:3]*=(1-t)[:,None];Wt[:,:7]*=(1-wa)[:,None]
    fo=ss(1.205,1.085,v[:,1]);I[:,7]=np.where(s>0,LA,RA);I[:,8]=np.where(s>0,LF,RF);Wt[:,7]=wa*(1-fo);Wt[:,8]=wa*fo
    # straighten the arms into the bind pose
    q=p.copy()
    for sg in(1,-1):
        M=np.array([sg,1,1]);k=(s==sg)|((s==0)&(sg>0));Ss,Es,Ws=S*M*SC,E*M*SC,W*M*SC;A=LA if sg>0 else RA
        Ru=rotto(Es-Ss,np.array([0,-1.,0]));Rf=rotto(Ws-Es,np.array([0,-1.,0]))
        pu=(p[k]-Ss)@Ru.T+B[A];pf=(p[k]-Es)@Rf.T+B[A+1];q[k]=p[k]*(1-wa[k])[:,None]+pu*Wt[k,7:8]+pf*Wt[k,8:9]
    I,Wt=top4(I,Wt);return q,I,Wt,wa
class Out:
    def __init__(s):s.v=[];s.f=[];s.c=[];s.m=[];s.i=[];s.w=[];s.n=0
    def add(s,v,f,c,mt,I,Wt):
        n=len(v);s.v.append(v);s.f.append(f+s.n);s.c.append(np.broadcast_to(c,(n,3)).astype(float));s.m.append(np.broadcast_to(mt,(n,)).astype(int));s.i.append(np.broadcast_to(I,(n,4)).astype(int));s.w.append(np.broadcast_to(Wt,(n,4)).astype(float));s.n+=n
COAT=np.array([.105,.110,.120]);GOLD=np.array([.95,.66,.26]);SKC=np.array([.735,.480,.305]);HR=np.array([.115,.085,.066]);BT=np.array([.10,.085,.075])
def mix(a,b,t):return a*(1-t)[:,None]+b*t[:,None]
def paintHead(v):
    x,y,z=v.T;a=abs(x);n=len(v);c=np.tile(SKC,(n,1));mt=np.full(n,SKIN);nz=lambda f:np.sin(x*f*1.3+3*np.sin(y*f*.7))*np.sin(z*f+2*np.sin(x*f*.9))
    G=lambda v,c,w:np.exp(-((v-c)/w)**2);c=mix(c,np.array([.70,.38,.30]),np.clip(.35*G(y,1.612,.018)*G(a,0,.022)*(z>.10)+.22*G(a,.05,.02)*G(y,1.60,.02)+.3*((a>.074)&(y>1.56)&(y<1.66)),0,1))
    br=G(y,1.6785-.10*np.clip(a-.05,0,1)+.05*np.clip(.03-a,0,1)*0,.0052)*ss(.008,.014,a)*ss(.072,.060,a)*(z>.06);c=mix(c,HR,.9*np.clip(br*1.3,0,1))
    lip=G(y,1.5515,.0050)*ss(.030,.022,a)*(z>.095);c=mix(c,np.array([.52,.29,.24]),.55*lip)
    line=1.738-.012*ss(.03,.075,a)-.30*np.clip(.02-z,0,1)*(z<.02);fade=ss(-.105,-.008,y-line+.0)*ss(.050,.030,z);fade=np.where((a>.074)&(y<1.668)&(z<.03)&(z>-.045),0,fade);c=mix(c,HR,.88*fade*(.9+.1*nz(900)))
    hair=ss(-.004,.003,y-line);c=mix(c,HR,hair);mt[hair>.5]=HAIR
    mus=ss(1.5845,1.578,y)*ss(1.5535,1.558,y)*ss(.052,.044,a)*(z>.075);jaw=ss(1.56,1.535,y)*(z>-.02);c=mix(c,HR,.24*jaw*(z<.095));c=mix(c,HR*1.15,.90*mus);mt[mus>.6]=HAIR
    bd=(z>np.where(y>1.50,.088-.05*np.clip(y-1.52,0,.03),.092))&(y<1.5455+.006*(a<.012))&(a<.058)&((y>1.462)|(z>.105));edge=np.where(y>1.525,ss(.054,.040,a),1.);w=bd*edge;c=mix(c,HR*(1+.35*np.sin(x*700+8*np.sin(y*90)))[:,None]*1.15 if False else HR*1.15,w*.97);mt[w>.5]=HAIR
    yc=1.575-.41*z;coat=(y<yc)&~(w>.3)&~((z>.075)&(y>1.505)&(a<.055));c[coat]=COAT;mt[coat]=CLOTH
    neck=(y<1.575)&~coat&(z<.055);c[neck]*=.80
    ez=((a-.0440)/.0305)**2+((y-1.6320)/.0325)**2
    lens=(ez<1.0)&(z>np.where(a>.06,.105-1.1*(a-.06),.1185))&(a>.0125+.42*np.clip(1.648-y,0,1));c[lens]=[.012,.022,.022];mt[lens]=LENS
    ep=(a>.0655)&(a<.084)&(y>1.6465)&(y<1.6655)&(z>.072)&(z<.125);c[ep]=GOLD*.8;mt[ep]=METAL
    return c,mt,coat
def paintBody(v,q):
    n=len(v);c=np.tile(COAT,(n,1));mt=np.full(n,CLOTH)
    return c,mt
def mc(f,lo,hi,h):
    g=[np.arange(a,b+h,h) for a,b in zip(lo,hi)];P=np.stack(np.meshgrid(*g,indexing='ij'),-1).reshape(-1,3);d=f(P).reshape([len(k) for k in g]);v,t,_,_=marching_cubes(d,0,spacing=(h,)*3);return v+np.array(lo),t
def cone(p,a,b,ra,rb):
    a,b=np.array(a,float),np.array(b,float);d=b-a;t=np.clip((p-a)@d/(d@d),0,1);return np.linalg.norm(p-a-t[:,None]*d,axis=1)-(ra+(rb-ra)*t)
def smin(a,b,k):h=np.maximum(k-abs(a-b),0)/k;return np.minimum(a,b)-h*h*k*.25
def rbox(p,c,h,r):q=abs(p-np.array(c))-np.array(h)+r;return np.linalg.norm(np.maximum(q,0),axis=1)+np.minimum(q.max(1),0)-r
def build(o,TB,TH,lod):
    v,f,_=sub(parts['boot']);v,f=simp(v,f,4200//lod);s=np.sign(v[:,0]);p=v*SC;cx=.16*SC;th=np.radians(9)*s;d=p-np.c_[cx*s,np.zeros(len(p)),np.full(len(p),.0)];q=np.c_[d[:,0]*np.cos(th)-d[:,2]*np.sin(th)+.10*s,p[:,1],d[:,0]*np.sin(th)+d[:,2]*np.cos(th)-.02];tk=ss(.170,.215,q[:,1])[:,None];ce=np.c_[.10*s,q[:,1],np.full(len(q),-.012)];dd=q-ce;rr=np.hypot(dd[:,0],dd[:,2])[:,None]+1e-6;q=np.where(tk>0,ce+dd*np.c_[1+0*rr,1+0*rr,1+0*rr]*(1-tk+tk*np.minimum(1,.050/rr)),q)
    I=np.zeros((len(v),4),int);w=np.zeros((len(v),4));I[:,0]=np.where(s>0,LFT,RFT);I[:,1]=np.where(s>0,LS,RS);t=ss(.09,.15,q[:,1]);w[:,0]=1-t;w[:,1]=t;tr=ss(.118,.124,q[:,1]);c=mix(np.tile(BT,(len(v),1)),np.array([.075,.078,.086]),tr);c[q[:,1]<.028]=[.03,.028,.026];o.add(q,f,c,np.where(tr>.5,CLOTH,LEATHER),I,w)
    face(o,lod)
    hf=parts['head'];hf=hf[(V[hf][:,:,1]<1.500-.41*V[hf][:,:,2]).all(1)&~((V[hf][:,:,2]>.075)&(V[hf][:,:,1]>1.435)).any(1)];v,f,_=sub(hf);v,f=simp(v,f,TH//5);c=np.tile(COAT,(len(v),1));mt=np.full(len(v),CLOTH);ct=np.ones(len(v),bool);q=v*SC;I=np.zeros((len(v),4),int);w=np.zeros((len(v),4));I[:,0]=CHEST;I[:,1]=HEAD;t=ss(1.560,1.600,q[:,1]);t=np.where(ct,t*.35,t);t=np.where((v[:,2]>.075)&(v[:,1]>1.435)&~ct,1.,t);w[:,0]=1-t;w[:,1]=t;o.add(q,f,c,mt,I,w)
    v,f,_=sub(parts['body']);v,f=simp(v,f,TB);f=fill(v,f);q,I,w,wa=body(v);c,mt=paintBody(v,q);q[:,1]=np.where((v[:,1]<.30)&(wa<.5),np.maximum(q[:,1],.268),q[:,1]);o.add(q,f,c,mt,I,w);dress(o,lod)
    ball=trimesh.creation.icosphere(subdivisions=2 if lod==1 else 1,radius=1.)
    def dot(c,r,b,b2=0,t=0.,col=GOLD):o.add(ball.vertices*np.array(r)+np.array(c),ball.faces,col,METAL,[b,b2,0,0],[1-t,t,0,0])
    fz=lambda x0,y0:V[(abs(x-x0)<.006)&(abs(y-y0)<.006)&(z>0),2].max()
    for by in(1.051,.965):Y=by*SC;t=float(ss(1.19,1.34,Y));u=float(ss(1.03,1.13,Y));dot([.012,Y,fz(.012/SC,by)*SC+.004],[.0125,.0125,.006],SPINE if u>.5 and t<.99 else CHEST if t>=.99 else HIPS,CHEST if t<.99 else 0,t if t<.99 else 0,BTN)
    m_=20 if lod==1 else 12;lv=[(1.02,.140,.100),(1.12,.138,.102),(1.24,.166,.112),(1.34,.188,.112),(1.43,.188,.104),(1.51,.140,.075)];P=np.array([[np.sin(t_)*a_,h_,np.cos(t_)*b_] for h_,a_,b_ in lv for t_ in np.arange(m_)*2*np.pi/m_]);ff=[]
    for i_ in range(len(lv)-1):
        for j_ in range(m_):A,Bq,C,D=i_*m_+j_,i_*m_+(j_+1)%m_,(i_+1)*m_+j_,(i_+1)*m_+(j_+1)%m_;ff+=[[A,Bq,C],[Bq,D,C]]
    for s_ in(1,-1):o.add(ball.vertices*np.array([.046,.115,.066])+np.array([s_*.166,1.365,-.022]),ball.faces,COAT*.8,CLOTH,[CHEST,LA if s_>0 else RA,SPINE,0],[.62,.23,.15,0])
    W0=torso(P[:,1]);o.add(P,np.array(ff),COAT*.8,CLOTH,[HIPS,SPINE,CHEST,0],W0)  # solid body under the coat, seen when an arm lifts
    for s in(1,-1):
        T,Sn=(LT,LS) if s>0 else (RT,RS);X=.10*s
        def fl(p):
            d=cone(p,[X*.95,.99,-.004],[X,.54,.004],.100,.064);d=smin(d,cone(p,[X,.54,.004],[X,.18,-.012],.064,.066),.05);d=smin(d,np.linalg.norm((p-[X,.37,-.022])/[1,2.1,1],axis=1)-.058,.05);a=np.arctan2(p[:,0]-X,p[:,2]);d=d-.004*np.exp(-a*a/.035)+.0045*np.exp(-((p[:,1]-.53)/.06)**2)*np.sin(p[:,1]*105+a*1.5);return np.maximum(np.maximum(d,.205-p[:,1]),p[:,1]-1.03)
        v,f=mc(fl,[X-.13,.19,-.13],[X+.13,1.05,.13],.0105*(1+.8*(lod-1)));I=np.zeros((len(v),4),int);w=np.zeros((len(v),4));I[:]=[T,HIPS,Sn,0];a=ss(.88,1.0,v[:,1])*.7;b=ss(.60,.46,v[:,1]);w[:,1]=a;w[:,2]=b*(1-a);w[:,0]=1-w[:,1]-w[:,2];o.add(v,f,np.array([.075,.078,.086]),CLOTH,I,w)
        P=lambda a,yy,zz:np.array([.200*s+s*a,yy-.027,zz-.02])
        def fh(p):
            d=rbox(p,P(.014,.922,.001),[.0145,.030,.040],.013);d=smin(d,cone(p,P(0,.995,0),P(.006,.940,0),.0275,.024),.02)
            for k in range(4):
                zz=.0335-k*.0215;r=.0098 if k==3 else .0112;yy=.003 if k in(0,3) else 0;g_=cone(p,P(.0185,.912,zz),P(.0215,.878+yy,zz),.012,r+.0012);g_=smin(g_,cone(p,P(.0215,.878+yy,zz),P(-.005,.8655+yy,zz),r+.0012,r),.004);g_=smin(g_,cone(p,P(-.005,.8655+yy,zz),P(-.0215,.884+yy,zz),r,r*.92),.004);d=smin(d,g_,.0035)
            t=cone(p,P(.006,.942,.034),P(-.017,.922,.043),.0145,.0118);t=smin(t,cone(p,P(-.017,.922,.043),P(-.029,.898,.026),.0118,.01),.005);return smin(d,t,.007)
        c0=P(0,.91,0);v,f=mc(fh,c0-[.055,.075,.06],c0+[.055,.085,.07],.0036*(1+.9*(lod-1)));I=np.zeros((len(v),4),int);w=np.zeros((len(v),4));I[:]=[LH if s>0 else RH,LF if s>0 else RF,0,0];t=ss(.905,.945,v[:,1]);w[:,0]=1-t;w[:,1]=t;o.add(v,f,SKC,SKIN,I,w)
def fill(v,f): # closes small holes left where the sculpted hands touched the coat
    e=np.r_[f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]];S_=set(map(tuple,e));nx={}
    for a,b in e:
        if (b,a) not in S_:nx[b]=a
    seen=set();add=[]
    for s0 in list(nx):
        if s0 in seen:continue
        L_=[s0];seen.add(s0);c=nx[s0]
        while c in nx and c not in seen:L_.append(c);seen.add(c);c=nx[c]
        p=v[L_]
        if c==s0 and 3<=len(L_)<90 and np.ptp(p,axis=0).max()<.12 and p[:,1].min()>.35:add+=[[L_[0],L_[i],L_[i+1]] for i in range(1,len(L_)-1)]
    return np.r_[f,np.array(add,int)] if add else f
def tube(P,r,seg=8,closed=False,flat=1.):
    P=np.array(P);n=len(P);T=np.roll(P,-1,0)-np.roll(P,1,0) if closed else np.gradient(P,axis=0);T/=np.linalg.norm(T,axis=1,keepdims=True);up=np.array([0,0,1.]) if closed and np.ptp(P[:,1])>1e-6 else np.array([0,1.,0]);X=np.cross(up,T);X/=np.linalg.norm(X,axis=1,keepdims=True);Y=np.cross(T,X);a=np.arange(seg)*2*np.pi/seg
    v=(P[:,None]+r*(np.cos(a)[None,:,None]*X[:,None]+flat*np.sin(a)[None,:,None]*Y[:,None])).reshape(-1,3);f=[]
    for i in range(n if closed else n-1):
        for k in range(seg):A,Bq,C,D=i*seg+k,i*seg+(k+1)%seg,((i+1)%n)*seg+k,((i+1)%n)*seg+(k+1)%seg;f+=[[A,Bq,C],[Bq,D,C]]
    return v,np.array(f)
def smoothc(P,k):
    P=np.array(P);t=np.linspace(0,len(P)-1,k);from scipy.interpolate import CubicSpline;return CubicSpline(np.arange(len(P)),P)(t)
def glasses(o,lod):
    hv=V[(y>1.55)&(y<1.72)&(ax<.10)];hz=lambda X,Y,r=.0045:hv[(abs(hv[:,0]-X)<r)&(abs(hv[:,1]-Y)<r),2].max()
    n=56 if lod==1 else 28;H=[[HEAD,0,0,0]];W1=[[1.,0,0,0]]
    for s in(1,-1):
        th=np.arange(n)*2*np.pi/n;ex=.0440+.0318*np.cos(th);ey=1.6320+.0338*np.sin(th)
        smp=np.array([[X,Y,hz(s*X,Y)] for X,Y in[(.030,1.640),(.044,1.655),(.044,1.6320),(.044,1.612),(.056,1.640),(.060,1.625),(.036,1.628),(.052,1.650)]]);A=np.c_[np.ones(8),smp[:,0],smp[:,1],smp[:,0]**2];co=np.linalg.lstsq(A,smp[:,2],rcond=None)[0];zf=lambda X,Y:np.c_[np.ones_like(X),X,Y,X**2]@co+.0034
        rim=np.c_[s*ex,ey,zf(ex,ey)]*SC;v,f=tube(rim,.00165,8,True,1.35);o.add(v,f,GOLD,METAL,H,W1)
        rings=[np.array([[s*.044,1.6320,0]])]+[np.c_[s*(.044+.0318*q*np.cos(th)),1.6320+.0338*q*np.sin(th),np.zeros(n)] for q in(.35,.7,1.)];lv=np.concatenate(rings);dome=1-(((abs(lv[:,0])-.044)/.0318)**2+((lv[:,1]-1.6320)/.0338)**2);lv[:,2]=zf(abs(lv[:,0]),lv[:,1])+.0016*np.clip(dome,0,1);f=[[0,1+k,1+(k+1)%n] for k in range(n)]
        for q in range(2):
            for k in range(n):a_,b_=1+q*n+k,1+q*n+(k+1)%n;f+=[[a_,a_+n,b_],[b_,a_+n,b_+n]]
        f=np.array(f);f=f if s>0 else f[:,::-1];o.add(lv*SC,f,np.array([.012,.022,.022]),LENS,H,W1)
        px=[];
        for zz in(.106,.085,.060,.035,.012):
            Y=1.6535+.055*(.106-zz);k=(x*s>.05)&(abs(z-zz)<.004)&(abs(y-Y)<.007);px.append([s*(ax[k].max()-.0004),Y,zz])
        px=[[s*.0762,1.6440,float(zf(np.array([.0755]),np.array([1.644]))[0])]]+px;v,f=tube(smoothc(px,22 if lod==1 else 10)*SC,.0023,8,False,1.5);o.add(v,f,GOLD,METAL,H,W1)
    zb=float(zf(np.array([.0135]),np.array([1.642]))[0]);v,f=tube(smoothc([[-.0135,1.6410,zb],[-.006,1.6455,zb+.003],[.006,1.6455,zb+.003],[.0135,1.6410,zb]],13)*SC,.0015,7);o.add(v,f,GOLD,METAL,H,W1)
def mantle(o,lod): # fur mantle over the shoulders, wide belt with buckle, leather bracers
    T=trimesh.Trimesh(V,F,process=False);tn=np.array(T.vertex_normals);c=V[F].mean(1);aa=np.arctan2(c[:,0],c[:,2])
    lim=1.335+.030*np.sin(aa*5+1)+.018*np.sin(aa*11)-.05*np.exp(-((abs(aa)-np.pi)/.7)**2);gap=(c[:,2]>0)&(abs(c[:,0])<.045+.10*np.clip(1.43-c[:,1],0,1))
    k=fk&(c[:,1]>lim)&(c[:,1]<1.478-.36*c[:,2]*.6)&(np.hypot(c[:,0],c[:,2])>.058)&~gap;f=F[k];u,i=np.unique(f,return_inverse=True);f=i.reshape(-1,3);v=V[u];e=np.r_[f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]];from collections import Counter
    cn=Counter(map(lambda t:tuple(sorted(t)),e.tolist()));bd=np.zeros(len(v),bool)
    for (a_,b_),q in cn.items():
        if q==1:bd[a_]=bd[b_]=1
    dt=cKDTree(v[bd]).query(v)[0];th=ss(0,.028,dt);ph=np.arctan2(v[:,0],v[:,2]);nz=np.sin(ph*37+v[:,1]*60)*.5+np.sin(ph*83-v[:,1]*140)*.3+np.sin(ph*19+v[:,1]*230)*.4
    v2=v+tn[u]*(.004+(.019+.006*nz)*th)[:,None]
    if lod>1:
        v2_,f_=simp(v2,f,5200);idx=cKDTree(v2).query(v2_)[1];v2,f,nz,v=v2_,f_,nz[idx],v[idx]
    q,I,w,wa=body(v);q2,_,_,_=body(v);off=(v2-v)*SC;o.add(q+off,f,np.array([.24,.205,.175])*(1+.55*nz)[:,None],HAIR,I,w)
    n=48 if lod==1 else 24;an=np.arange(n)*2*np.pi/n
    for yy,rr,cl,mt in((1.055,0,np.array([.17,.10,.06]),LEATHER),):
        ring=[]
        for t_ in an:
            d=np.array([np.sin(t_),np.cos(t_)]);kk=(abs(y-yy/SC)<.012)&~isarm&(abs(np.arctan2(x,z)-(t_+np.pi)%(2*np.pi)+np.pi)<.12);ring.append(rad[kk].max() if kk.any() else np.nan)
        ring=np.array(ring);g_=np.isfinite(ring);ring=np.interp(an,an[g_],ring[g_],period=2*np.pi);R0=ring*SC+.004;prof=[(-.030,.000),(-.030,.009),(0,.012),(.030,.009),(.030,.000)]
        P=np.array([[[np.sin(t_)*(R0[i_]+e_),yy+h_,np.cos(t_)*(R0[i_]+e_)] for h_,e_ in prof] for i_,t_ in enumerate(an)]);m_=len(prof);vv=P.reshape(-1,3);ff=[]
        for i_ in range(n):
            for j_ in range(m_-1):A,Bq,C,D=i_*m_+j_,((i_+1)%n)*m_+j_,i_*m_+j_+1,((i_+1)%n)*m_+j_+1;ff+=[[A,Bq,C],[Bq,D,C]]
        o.add(vv,np.array(ff),cl,mt,[HIPS,SPINE,0,0],[.75,.25,0,0]);zf=R0[0]+.013
        bx=trimesh.creation.box((.075,.062,.012));o.add(bx.vertices+[0,yy,zf],bx.faces,GOLD,METAL,[HIPS,SPINE,0,0],[.75,.25,0,0])
        for a_ in(-1,0,1):
            for b_ in(-.5,.5):bx=trimesh.creation.box((.013,.013,.012));o.add(bx.vertices+[a_*.020,yy+b_*.024,zf+.008],bx.faces,np.array([.06,.07,.075]),LEATHER,[HIPS,SPINE,0,0],[.75,.25,0,0])
    for s_ in(1,-1):
        prof=[(1.000,.0580),(1.010,.0680),(1.075,.0730),(1.140,.0780),(1.150,.0680)];nn=24 if lod==1 else 12;P=np.array([[[.200*s_+np.sin(t_)*r_*.95,h_,-.02+np.cos(t_)*r_] for h_,r_ in prof] for t_ in np.arange(nn)*2*np.pi/nn]);m_=len(prof);ff=[]
        for i_ in range(nn):
            for j_ in range(m_-1):A,Bq,C,D=i_*m_+j_,((i_+1)%nn)*m_+j_,i_*m_+j_+1,((i_+1)%nn)*m_+j_+1;ff+=[[A,Bq,C],[Bq,D,C]]
        o.add(P.reshape(-1,3),np.array(ff),np.array([.17,.10,.06]),LEATHER,[LF if s_>0 else RF,0,0,0],[1.,0,0,0])
        for h_,r_ in((1.012,.0695),(1.138,.0790)):t_=np.arange(nn)*2*np.pi/nn;v_,f_=tube(np.c_[.200*s_+np.sin(t_)*r_*.95,np.full(nn,h_),-.02+np.cos(t_)*r_][:, :],.0032,6,True);o.add(v_,f_,GOLD,METAL,[LF if s_>0 else RF,0,0,0],[1.,0,0,0])
BTN=np.array([.16,.165,.175]);FACE=11;HS,HO=.97,np.array([0,1.750,.047]);lin2s=lambda c:np.clip(np.where(c<=.0031308,c*12.92,1.055*np.clip(c,1e-9,1)**(1/2.4)-.055),0,1)
def face(o,lod): # the approved head: measured from the owner's portrait
    d=np.load('game_hi.npz' if lod==1 else 'game_lo.npz');g=lambda k:[d[f'{k}_{q}'] for q in 'vnfwc']
    v,_,f,w,c=g('head');v2,f2=simp(v,f,30000 if lod==1 else 6000);k=cKDTree(v).query(v2)[1];q=v2*HS+HO;t=ss(1.585,1.630,q[:,1]);I=np.zeros((len(q),4),int);W_=np.zeros((len(q),4));I[:,0]=CHEST;I[:,1]=HEAD;I[:,3]=np.round(w[k]*40);W_[:,0]=1-t;W_[:,1]=t;o.add(q,f2,lin2s(c[k]),FACE,I,W_)
    for n,mt in(('hair',HAIR),('beard',HAIR),('core',HAIR),('gold',METAL),('lens',LENS)):v,_,f,w,c=g(n);o.add(v*HS+HO,f,lin2s(c),mt,[HEAD,0,0,0],[1.,0,0,0])
def flat(o,fz): # press the old buttons and flap under the new shirt front
    for v in o.v[-2:]:
        k=(abs(v[:,0])<.075)&(v[:,1]>1.120)&(v[:,1]<1.62)&(v[:,2]>.02);v[k,2]=np.minimum(v[k,2],fz(v[k,0],v[k,1])-.0035)
def dress(o,lod): # black shirt, notched lapels, shirt and coat collars, six-square pin
    from scipy.interpolate import griddata
    from scipy.ndimage import gaussian_filter,median_filter
    k=(z>0)&(ax<.20)&(y>.90)&(y<1.50)&~isarm&(N[:,2]>-.2);gx,gy=np.linspace(-.20,.20,81),np.linspace(.96,1.60,129);XX,YY=np.meshgrid(gx,gy,indexing='ij');Z=griddata(V[k][:,:2]*SC,V[k][:,2]*SC,(XX,YY),'linear');Z2=griddata(V[k][:,:2]*SC,V[k][:,2]*SC,(XX,YY),'nearest');Z=np.where(np.isfinite(Z),Z,Z2);Z=gaussian_filter(median_filter(Z,7),1.2)
    from scipy.interpolate import RegularGridInterpolator as RG;zi=RG((gx,gy),Z,bounds_error=False,fill_value=None);fz=lambda X,Y:zi(np.c_[np.ravel(X),np.ravel(Y)]).reshape(np.shape(X));flat(o,fz)
    vee=lambda Y:.078*np.clip((Y-1.135)/.43,0,1)**.85;K=1 if lod==1 else 2
    def edge(Y):
        w=.092*np.clip((Y-1.135)/.32,0,1)**.70;return vee(Y)+np.where(Y>1.462,np.where(Y<1.478,.060,.078-.040*np.clip((Y-1.478)/.10,0,1)),w)
    def grid(X,Y,Zz,col,flip,bw=None):
        nj,nu=X.shape;v=np.c_[X.ravel(),Y.ravel(),Zz.ravel()];i=np.arange(nj*nu).reshape(nj,nu);a,b,c,d=i[:-1,:-1].ravel(),i[:-1,1:].ravel(),i[1:,:-1].ravel(),i[1:,1:].ravel();f=np.r_[np.c_[a,b,c],np.c_[b,d,c]];f=f[:,::-1] if flip else f
        if bw is None:I=np.zeros((len(v),4),int);I[:,:3]=[HIPS,SPINE,CHEST];W_=torso(v[:,1])
        else:I,W_=bw(v)
        o.add(v,f,col,CLOTH,I,W_)
    SHIRT=np.array([.050,.052,.058]);LAP=np.array([.135,.140,.152])
    for s in(1,-1):
        Y=np.linspace(1.137,1.590,44//K)[:,None];u=np.linspace(0,1,9//K+1)[None];X=u*(vee(Y)+.012);grid(s*X,Y+0*X,fz(s*X,Y+0*X)+.0035+.0012*np.sin(Y*120+u*3)*u,SHIRT,s<0)
        Y=np.linspace(1.139,1.588,72//K)[:,None];u=np.r_[np.linspace(0,1,9//K+1),1.0][None];X=vee(Y)+(edge(Y)-vee(Y))*u;z_=fz(s*X,Y+0*X)+.0115+.004*np.sin(u*np.pi);z_[:,-1]-=.013;grid(s*X,Y+0*X,z_,LAP,s<0)
        def wrap(a0,a1,n,top,mid,bot,col,up):
            a=np.linspace(a0,a1,n);u=np.linspace(0,1,n);r=[np.array([fn(c_,z_,u_) for c_,z_,u_ in zip(np.cos(a),np.sin(a),u)]) for fn in(top,mid,bot)];P=np.stack(r,1);P[:,:,0]*=s
            def bw(v):I=np.zeros((len(v),4),int);I[:]=[CHEST,HEAD,0,0];t=np.tile([up,0,0],n);return I,np.c_[1-t,t,0*t,0*t]
            grid(P[:,:,0],P[:,:,1],P[:,:,2],col,s>0,bw)
        zc=.002;lf=lambda u:np.clip(1-abs(u-.13)/.20,0,1)**1.1;st=lambda c,z_,u:np.array([c*.0705,1.632-.046*np.clip((z_-.2)/.8,0,1)**1.2,z_*.0715+zc])
        def sb(c,z_,u):
            p=np.array([c*.088+.005+.012*lf(u),1.572-.010*(z_>0)-.086*lf(u),z_*.092+zc+.016*lf(u)])
            if z_>.2:p[2]=max(p[2],float(fz(np.array(s*p[0]),np.array(p[1])))+.0125)
            return p
        wrap(np.pi/2,-np.pi*.53,34//K,st,lambda c,z_,u:st(c,z_,u)*.55+sb(c,z_,u)*.45+np.array([c*.007,0,z_*.007]),sb,SHIRT*1.25,.25)
        e=lambda u:ss(0,.35,u);ct=lambda c,z_,u:np.array([c*.090,1.585+.038*e(u),z_*.092+zc-.004])
        cb=lambda c,z_,u:np.array([c*.140,1.556-.004*e(u),z_*.126+zc-.010]);wrap(np.pi*.20,-np.pi*.53,26//K,ct,lambda c,z_,u:ct(c,z_,u)*.65+cb(c,z_,u)*.35+np.array([c*.010,.012,z_*.010]),cb,LAP,0)
    def bx(X,Y,h,col,mt,off,b=CHEST):
        n=np.array([-(float(fz(np.array(X+.01),np.array(Y)))-float(fz(np.array(X-.01),np.array(Y))))/.02,0,1.]);n/=np.linalg.norm(n);xa=np.cross([0,1,0],n);M_=np.c_[xa,[0,1,0],n];q=trimesh.creation.box(np.array(h)*2);o.add(q.vertices@M_.T+[X,Y,float(fz(np.array(X),np.array(Y)))+off],q.faces,col,mt,[b,0,0,0],[1.,0,0,0])
    for i in range(6):bx(.098+(i%3)*.0165,1.405+(i//3)*.0165,[.0058,.0058,.0025],GOLD,METAL,.0165)
    bx(.128,1.330,[.040,.0055,.0035],LAP,CLOTH,.004)
    for Y in(1.215,1.300,1.385,1.470):bx(0,Y,[.0052,.0052,.0022],BTN,LEATHER,.0065)
def facetex():
    d=np.load('game_hi.npz');Rm,S_,C=d['R'],float(d['S']),d['C'];X0,Y0,W_,H_=500,270,620,775;from PIL import Image
    im=Image.open('gtex.png').convert('RGB').crop((X0,Y0,X0+W_,Y0+H_)).resize((512,640),Image.LANCZOS).quantize(256,dither=0);pal=np.array(im.getpalette()[:768],np.uint8);pal=np.r_[pal,np.zeros(768-len(pal),np.uint8)]
    A=Rm.T/S_/HS;b=C-A@HO;u=np.r_[A[0]/W_,(b[0]-X0)/W_];v=np.r_[-A[1]/H_,(-b[1]-Y0)/H_] # p@R = R.T p
    return struct.pack('<8f',*u,*v)+pal.tobytes()+np.array(im,np.uint8).tobytes()
def finish(o):
    v=np.concatenate(o.v);f=np.concatenate(o.f);c=np.concatenate(o.c);mt=np.concatenate(o.m);I=np.concatenate(o.i);w=np.concatenate(o.w)
    n=np.zeros_like(v);fn=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])
    for k in range(3):np.add.at(n,f[:,k],fn)
    n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-12;w8=np.round(w*255).astype(int);w8[np.arange(len(w8)),w8.argmax(1)]+=255-w8.sum(1)
    print('verts',len(v),'tris',len(f),v.min(0).round(2),v.max(0).round(2));b=struct.pack('<II',len(v),len(f)*3)
    a=np.zeros(len(v),dtype=[('p','<i2',4),('n','i1',4),('c','u1',4),('i','u1',4),('w','u1',4)]);a['p'][:,:3]=np.round(v/2.2*32767);a['n'][:,:3]=np.round(n*127);a['c'][:,:3]=np.clip(c*255,0,255);a['c'][:,3]=mt;a['i']=I;a['w']=w8;return b+a.tobytes()+f.astype('<u4').tobytes(),(v,f,c,mt)
h=Out();build(h,34000,34000,1);l=Out();build(l,7000,10500,2)
bh,D=finish(h);bl,_=finish(l);open('hero.bin','wb').write(struct.pack('<%df'%(51+96),*B.flatten(),*CJ.flatten())+bh+bl+facetex());print('bytes',len(bh)+len(bl))
np.savez('hero.npz',v=D[0],f=D[1],c=D[2],m=D[3])
