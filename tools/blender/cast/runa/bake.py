# Studio model -> game asset: light mesh, baked textures, bone weights. Writes warden.bin + two JPEGs
import sys,time,struct,os;sys.path.insert(0,'.')
import bpy,numpy as np,math,addon_utils
from core import AD,UP,TH,V,ss
import bodies
WHO=os.environ.get('WHO','warden');SHO=bodies.SH[WHO];BAKE=not os.environ.get('NOBAKE')
from scipy.spatial import cKDTree
bpy.ops.wm.open_mainfile(filepath=WHO+'.blend');addon_utils.enable('cycles',default_set=True);S=bpy.context.scene;S.render.engine='CYCLES';S.cycles.use_denoising=False;S.render.threads_mode='FIXED';S.render.threads=2;T0=time.time();SZ=int(os.environ.get('SZ',2048))
log=lambda *a:print('%5.1f'%(time.time()-T0),*a,flush=True)
src=[o for o in S.objects if o.type in('MESH','CURVE') and not o.hide_render and o.name!='headkeep']
# (layer, triangle budget, texel density) by name
RUNA={'coat_upper':(1,3300,.9),'coat_skirt_over':(4,1200,.85),'coat_skirt':(1,2400,.85),'trousers':(0,600,.3),'cowl_band':(5,420,1.5),'cowl':(3,3500,1.),'bootstrap':(4,90,.4),'boots':(0,1700,.75),'glove':(0,800,1.),
 'band_hem':(2,420,1.45),'band_edge':(2,260,1.45),'band_over':(5,420,1.45),'band_panel':(3,420,1.6),'band_rune':(6,30,.5),'piping':(4,90,.3),'lapel_a_edge':(5,60,.4),'lapel_b_edge':(5,60,.4),'lapel_c_edge':(5,60,.4),'lapel':(4,170,1.4),'cuff_band':(2,420,1.4),'cuff_pipe':(4,150,.3),
 'neck_lea_edge':(2,100,.4),'neck_bra_edge':(2,100,.4),'neck_brb_edge':(2,100,.4),'neck_lea':(4,300,.9),'neck_br':(5,240,1.),'neck_bone':(6,600,1.7),'neck_fang':(6,480,1.7),'neck_stud':(2,24,.7),
 'sash_wrap':(2,950,.9),'belt_a':(3,220,.8),'belt_b':(5,220,.8),'buckle_disc':(6,700,1.9),'charm_cord':(6,60,.3),'charm_ring':(4,60,.6),'charm_bone':(5,440,1.2),'charm_bronze':(4,200,.9),'charm_wood':(4,160,.8),
 'bracer_wrap':(0,800,1.1),'bracer_rune':(6,30,.5),'mask':(4,2800,2.4),'eye':(6,60,.6),'void':(0,120,.2),'crown_band_trim':(6,130,.4),'crown_band':(5,480,1.1),'crown_stud':(6,24,.7),'antler_ring':(4,54,.6),'antler_thread':(4,20,.3),'antler':(5,1430,1.35),'bead_thread':(2,60,.3),'bead_bone':(6,1100,1.1),'bead_bronze':(5,600,.9)}
TINY=('piping','bootstrap','charm_cord','charm_wood','charm_bronze','charm_ring','bead','antler_thread','antler_ring','neck_stud','neck_lea_edge','neck_br','lapel_a_edge','lapel_b_edge','lapel_c_edge','cuff_pipe','crown_band_trim','crown_stud','belt')
SHEET=('coat_upper','coat_skirt','band_hem','band_edge','band_over','band_panel','lapel_a','lapel_b','lapel_c','cuff_band','cowl_band')
sheet=lambda n:n.startswith(SHEET) and '_edge.' not in n+'.' or n.startswith('band_edge')
def spec(n):
    n=n.split('.')[0]
    if WHO=='hero':
        if '_plate' in n:return(3,60,.7)
        for k,v in {'shirt_hem':(4,120,.6),'shirt':(0,2000,.8),'trousers':(0,900,.4),'coat_upper':(1,6200,1.05),'coat_skirt':(1,3400,.95),'piping':(4,170,.4),'lapel':(2,560,1.1),'turncollar':(3,800,1.1),'belt':(2,420,.8),'harness':(3,240,.8),'buckle_ring':(4,200,1.),'buckle':(5,520,1.),'clasp_ring':(4,110,.8),'clasp':(5,220,.8),'pin_ring':(4,110,1.),'pin':(5,260,1.),'halfbelt':(2,160,.8),'button':(4,50,.8),'yoke':(3,260,.9),'cuffband':(4,130,.6),'cuff':(3,700,1.),'hand':(0,2600,1.5),'glove':(2,1100,1.3),'stud':(4,24,.5),'boots':(0,2400,.85),'bootstrap':(4,120,.5),'bootbuckle':(5,40,.6)}.items():
            if n.startswith(k):return v
        return(4,150,.55) if '_trim' in n else(5,60,.6)
    if WHO=='runa':
        for k,v in RUNA.items():
            if n.startswith(k):return v
        print('no spec for',n);return(5,60,.6)
    for k,v in {'coat_upper':(1,5200,1.),'coat_skirt':(1,3000,.9),'trousers':(0,900,.35),'neck':(0,420,.7),'boots':(0,2200,.8),'glove':(0,1000,1.1),'helm':(3,1500,1.2),'mask':(4,3000,2.4),'void':(0,160,.2),'eye':(5,60,.6),'collar':(2,700,1.),'gorget':(3,520,1.),'paul_cap':(3,420,1.),'pauldron':(3,260,.95),'slim':(3,240,.95),'bracer_ridge':(4,90,.9),'bracer':(3,420,1.),'greave':(3,340,.8),'knee':(4,240,.8),'belt2':(4,480,.8),'belt':(2,600,.9),'sashb':(2,360,.8),'sash':(2,340,.8),'placket_pipe':(4,120,.5),'placket':(2,280,.9),'toggle':(5,56,.8),'loop':(5,44,.5),'buckle_plate':(3,90,1.),'buckle_b':(5,160,.7),'buckle':(5,220,1.),'knot':(5,520,1.),'blade':(1,150,1.),'grip':(1,60,.8),'guard':(2,90,.8),'pommel':(2,60,.8),'bstrap':(4,110,.6),'bootstrap':(4,110,.5),'piping':(4,170,.4)}.items():
        if n.startswith(k):return v
    if '_trim' in n:return(4,190,.55)
    return(5,60,.6)
import bmesh
def outward(me,name):
    q=bmesh.new();q.from_mesh(me)
    if name.startswith('cowl'):pass
    elif not (sheet(name) if WHO=='runa' else name.startswith(('coat_upper','coat_skirt'))):bmesh.ops.recalc_face_normals(q,faces=q.faces)
    q.faces.ensure_lookup_table()
    if name.startswith(('coat_skirt','coat_upper')) and name!='coat_skirt_over':
        s=sum((f.normal.x*f.calc_center_median().x+f.normal.y*f.calc_center_median().y)*f.calc_area() for f in q.faces if abs(f.calc_center_median().x)<.16)
        if s<0:bmesh.ops.reverse_faces(q,faces=q.faces)
    q.to_mesh(me);q.free();me.update()
dg=bpy.context.evaluated_depsgraph_get();layers={};lows={}
MI={'leather':9,'metal':2,'bone':4,'cloth':0,'glow':3,'skin':1}
for o in src:
    ly,bud,den=spec(o.name);single=sheet(o.name) if WHO=='runa' else o.name.startswith(('coat_upper','coat_skirt'))
    hi=bpy.data.meshes.new_from_object(o.evaluated_get(dg));outward(hi,'cowl' if o.name=='cowl' else 'hi');h=bpy.data.objects.new('H_'+o.name,hi);h.matrix_world=o.matrix_world.copy();S.collection.objects.link(h)
    if single:
        for m in o.modifiers:m.show_viewport=m.type!='SOLIDIFY' and m.type!='SUBSURF'
        bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
    if o.type=='CURVE':o.data.bevel_resolution=0;bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
    lm=bpy.data.meshes.new_from_object(o.evaluated_get(dg));outward(lm,o.name);l=bpy.data.objects.new('L_'+o.name,lm);l.matrix_world=o.matrix_world.copy();S.collection.objects.link(l)
    n=sum(len(p.vertices)-2 for p in lm.polygons)
    if n>bud:
        t=l.modifiers.new('t','TRIANGULATE');d=l.modifiers.new('d','DECIMATE');d.ratio=bud/n;d.use_collapse_triangulate=True
    bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();m2=bpy.data.meshes.new_from_object(l.evaluated_get(dg));l.modifiers.clear();l.data=m2;m2.transform(l.matrix_world);l.matrix_world.identity()
    a=m2.attributes.new('part','INT','POINT');idx=len(lows);a.data.foreach_set('value',[idx]*len(m2.vertices));a=m2.attributes.new('matid','INT','POINT');mm=o.data.materials[0].name.split('.')[0];mi=MI[mm];a.data.foreach_set('value',[mi]*len(m2.vertices));l['den']=den;lows[idx]=o.name;layers.setdefault(ly,([],[]));layers[ly][0].append(h);layers[ly][1].append(l);o.hide_render=True;o.hide_viewport=True
if WHO=='runa':
    from collections import Counter
    cn=Counter()
    for a in layers.values():
        for l in a[1]:cn[l.name[2:].split('.')[0]]+=len(l.data.polygons)
    print(cn.most_common(60))
log('split',sum(len(l.data.polygons) for a in layers.values() for l in a[1]),'tris')
def sel(os,act):
    for o in S.objects:o.select_set(False)
    for o in os:o.select_set(True)
    bpy.context.view_layer.objects.active=act
# unwrap each piece, size its islands by real area, pack everything once
al=[l for a in layers.values() for l in a[1]]
for l in al:
    [l.data.uv_layers.remove(x) for x in list(l.data.uv_layers)];sel([l],l);l.data.uv_layers.new(name='uv');bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.uv.smart_project(angle_limit=1.52 if WHO=='runa' and l.name[2:].startswith(TINY) else 1.15,island_margin=0);bpy.ops.object.mode_set(mode='OBJECT')
    if WHO=='runa' and l.name[2:].startswith(('eye','band_rune','bracer_rune')):  # light carries no picture: one small patch each
        q=np.array([v.co[:] for v in l.data.vertices]);lv=np.empty(len(l.data.loops),int);l.data.loops.foreach_get('vertex_index',lv);l.data.uv_layers[0].data.foreach_set('uv',(q[lv][:,[0,2]]).ravel())
    m=l.data;uv=np.empty(len(m.loops)*2);m.uv_layers[0].data.foreach_get('uv',uv);uv=uv.reshape(-1,2);co=np.array([v.co[:] for v in m.vertices]);A=U=0
    for p in m.polygons:
        q=co[list(p.vertices)];w=uv[p.loop_start:p.loop_start+len(q)]
        for k in range(1,len(q)-1):A+=np.linalg.norm(np.cross(q[k]-q[0],q[k+1]-q[0]));a,b=w[k]-w[0],w[k+1]-w[0];U+=abs(a[0]*b[1]-a[1]*b[0])
    m.uv_layers[0].data.foreach_set('uv',(uv*math.sqrt(A/max(U,1e-12))*l['den']*(.25 if WHO=='runa' and l.name[2:].startswith(('eye','band_rune','bracer_rune')) else 1 if WHO=='runa' else .35 if '_trim' in l.name or 'piping' in l.name or 'strap' in l.name else 1)*.2).ravel())
sel(al,al[0]);bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.uv.select_all(action='SELECT');bpy.ops.uv.pack_islands(margin=.0013 if WHO=='runa' else .0018,rotate=True,shape_method='CONCAVE' if WHO=='runa' else 'CONVEX');bpy.ops.object.mode_set(mode='OBJECT');log('uv',round(sum(abs(np.dot(w[:,0],np.roll(w[:,1],1))-np.dot(w[:,1],np.roll(w[:,0],1)))/2 for l in al for d in[np.array([x.uv[:] for x in l.data.uv_layers[0].data])] for p in l.data.polygons for w in[d[p.loop_start:p.loop_start+p.loop_total]]),3))
img={k:bpy.data.images.new(k,SZ,SZ,float_buffer=False,is_data=k!='col') for k in('col','nrm','rgh','ao')}
for k in img:img[k].colorspace_settings.name='Non-Color';img[k].generated_color=(.5,.5,1,1) if k=='nrm' else (0,0,0,1)
bm=bpy.data.materials.new('bake');bm.use_nodes=True;node=bm.node_tree.nodes.new('ShaderNodeTexImage');bm.node_tree.nodes.active=node
low={}
for ly,(hs,ls) in layers.items():
    sel(ls,ls[0]);bpy.ops.object.join();L=bpy.context.object;L.data.materials.clear();L.data.materials.append(bm);L.data.polygons.foreach_set('use_smooth',[True]*len(L.data.polygons));L.data.polygons.foreach_set('material_index',[0]*len(L.data.polygons));low[ly]=L
B=S.render.bake;B.use_selected_to_active=True;B.margin=0;B.use_clear=True;B.normal_space='TANGENT'
masks={};tmp=bpy.data.images.new('tmp',SZ,SZ,alpha=True,float_buffer=True,is_data=True);acc={k:np.zeros((SZ,SZ,4),np.float32) for k in img}
def run(kind,im,sp,**k):
    node.image=tmp;S.cycles.samples=sp
    for ly,(hs,ls) in layers.items():
        for a in S.objects:a.hide_render=True
        for h in hs:h.hide_render=False
        low[ly].hide_render=False
        if kind=='AO':
            for q in layers.values():
                for h in q[0]:h.hide_render=False
        sel(hs+[low[ly]],low[ly]);B.cage_extrusion=.010 if ly!=1 else .016;B.max_ray_distance=.030;bpy.ops.object.bake(type=kind,**k);a=np.empty(SZ*SZ*4,np.float32);tmp.pixels.foreach_get(a);a=a.reshape(SZ,SZ,4);q=a[...,3]>.5
        if kind=='NORMAL':q=masks[ly]
        masks[ly]=q;acc[im][q]=a[q];acc[im][q,3]=1
    log(kind,im)
if not BAKE:run=lambda *a,**k:None
run('ROUGHNESS','rgh',4);run('NORMAL','nrm',4)
# contact shading: rays from every light-mesh vertex, painted into the skin
def shade():
    from mathutils.bvhtree import BVHTree
    from mathutils import Vector
    vs=[];fs=[]
    for L in low.values():k=len(vs);vs+=[v.co.copy() for v in L.data.vertices];fs+=[[i+k for i in p.vertices] for p in L.data.polygons]
    T=BVHTree.FromPolygons(vs,fs);rng=np.random.default_rng(3);D=rng.normal(size=(40,3));D/=np.linalg.norm(D,axis=1)[:,None];out=np.ones((SZ,SZ),np.float32)
    for L in low.values():
        m=L.data;n=len(m.vertices);co=np.array([v.co[:] for v in m.vertices]);no=np.array([v.normal[:] for v in m.vertices]);ao=np.zeros(n)
        for k in range(n):
            o=Vector(co[k]+no[k]*.004);d=np.where((D@no[k])[:,None]<0,-D,D);w=np.abs(D@no[k])+.05;s=0
            for q in range(40):
                h=T.ray_cast(o,Vector(d[q]),.20);s+=w[q]*(1 if h[3] is None else min(1,h[3]/.20)**.7)
            ao[k]=s/w.sum()
        m.calc_loop_triangles();uv=np.empty(len(m.loops)*2);m.uv_layers[0].data.foreach_get('uv',uv);uv=uv.reshape(-1,2)*SZ;lv=np.empty(len(m.loops),int);m.loops.foreach_get('vertex_index',lv)
        for t in m.loop_triangles:
            a,b_,c=(uv[i] for i in t.loops);A=[ao[lv[i]] for i in t.loops];x0,y0=np.floor(np.minimum(np.minimum(a,b_),c)-2).astype(int);x1,y1=np.ceil(np.maximum(np.maximum(a,b_),c)+2).astype(int);x0,y0=max(x0,0),max(y0,0);x1,y1=min(x1,SZ-1),min(y1,SZ-1);de=(b_[0]-a[0])*(c[1]-a[1])-(c[0]-a[0])*(b_[1]-a[1])
            if abs(de)<1e-9 or x1<=x0 or y1<=y0:continue
            X,Y=np.meshgrid(np.arange(x0,x1)+.5,np.arange(y0,y1)+.5);u=((X-a[0])*(c[1]-a[1])-(c[0]-a[0])*(Y-a[1]))/de;v=((b_[0]-a[0])*(Y-a[1])-(X-a[0])*(b_[1]-a[1]))/de;e=2.2/math.sqrt(abs(de));k=(u>-e)&(v>-e)&(u+v<1+e);u=np.clip(u,0,1);v=np.clip(v,0,1);val=np.clip(A[0]+(A[1]-A[0])*u+(A[2]-A[0])*v,0,1);s=out[y0:y1,x0:x1];s[k]=val[k]
    log('contact shading',float(out.mean()));return out
AO=shade() if BAKE else None
for m in bpy.data.materials:
    if m.name=='bake' or not m.use_nodes:continue
    nt=m.node_tree;b=next((n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'),None)
    if not b:continue
    b.inputs['Emission Strength'].default_value=1;i=b.inputs['Base Color']
    if i.links:nt.links.new(i.links[0].from_socket,b.inputs['Emission Color'])
    else:b.inputs['Emission Color'].default_value=i.default_value
run('EMIT','col',4)
from scipy.ndimage import distance_transform_edt
def px(k):
    a=acc[k];q=a[...,3]>.5;log(k,'covered',round(float(q.mean()),3))
    if not q.any():return a[...,:3]
    g,i=distance_transform_edt(~q,return_indices=True);o=a[i[0],i[1],:3];o[g>14]=(.5,.5,1) if k=='nrm' else a[q][:,:3].mean(0);return o
c=np.clip(px('col'),0,1);ao=(AO if BAKE else np.ones((SZ,SZ)))[...,None];n=px('nrm');r=px('rgh')[...,:1];c=c*(.30+.70*np.clip(ao,0,1)**1.1);c=np.where(c<.0031308,c*12.92,1.055*np.maximum(c,1e-6)**(1/2.4)-.055)
from PIL import Image
sv=lambda a,f,q:Image.fromarray((np.clip(a,0,1)*255+.5).astype(np.uint8)[::-1]).save(f,quality=q,subsampling=0 if q>88 else 2,optimize=True)
def fit(a,f,q,kb):  # best quality that keeps the file inside its budget
    while True:
        sv(a,f,q)
        if os.path.getsize(f)<kb*1000 or q<70:log(f,'quality',q);return
        q-=1
if BAKE:np.save(WHO+'_ao.npy',AO);fit(c,WHO+'_col.jpg',92,880);fit(np.concatenate([n[...,:2],r],-1),WHO+'_nrm.jpg',92,1940);log('saved',os.path.getsize(WHO+'_col.jpg')//1024,os.path.getsize(WHO+'_nrm.jpg')//1024,'KB')
# ---------------- skin and export ----------------
HIPS,SPINE,CHEST,HEAD,LA,LF,LH,RA,RF,RH,LT,LS,LFT,RT,RS,RFT,TAIL,NB=range(18)
sk=bpy.data.objects['coat_skirt'];nu,nv,A0,A1=(124,56,-14,358) if WHO!='hero' else (128,58,16,344);g=np.array([v.co[:] for v in sk.data.vertices]);g=np.stack([g[:,0],g[:,2],-g[:,1]],-1);G=g.reshape(nu,nv,3);tree=cKDTree(g);ang=np.radians(A0+np.repeat(np.linspace(0,1,nu),nv)*(A1-A0));vv=np.tile(np.linspace(0,1,nv),nu)
CY=[0,.36,.69,1.];CJ=np.zeros((8,4,3))
for k in range(8):
    for l in range(4):a=(k+.5)*math.pi/4;u=(math.degrees(a)-A0)/(A1-A0)*(nu-1);p=G[int(round(u)),int(round((.035+.965*CY[l])*(nv-1)))];CJ[k,l]=p*V(.97,1,.97)
ys=CJ[:,:,1].mean(0);CJ[:,0,1]=ys[0]
if WHO=='runa':  # shoulder blend of the mantle, worked out on the dense cloth so the mantle and its border always agree
    m=bpy.data.objects['cowl'].data;p=np.empty(len(m.vertices)*3);m.vertices.foreach_get('co',p);p=p.reshape(-1,3);p=np.stack([p[:,0],p[:,2],-p[:,1]],-1);e=np.empty(len(m.edges)*2,int);m.edges.foreach_get('vertices',e);COWLF=(cKDTree(p),bodies.armw(WHO,p,e.reshape(-1,2),60)[0])
def weights(P,part,ed=None):
    n=len(P);W=np.zeros((n,41));x,y,z=P.T;s=np.where(x>0,1,-1);q=np.stack([abs(x),y,z],-1);nm=lows[part];fold=np.zeros(n)
    def bodyw():
        w=np.zeros((n,41));c=ss(1.22,1.36,y);sp=ss(1.03,1.14,y);w[:,CHEST]=c;w[:,SPINE]=(1-c)*sp;w[:,HIPS]=(1-c)*(1-sp);return w
    t=(q-SHO)@AD;i=np.arange(n);A=np.where(s>0,LA,RA)
    b=nm.split('.')[0]
    if b.startswith('cowl'):  # hood on the head, folds between, mantle rides with the coat's shoulders
        f=COWLF[1][COWLF[0].query(P,k=4)[1]].mean(1);f=f*ss(1.60,1.54,y);h=ss(1.60,1.72,y);W[:,HEAD]=h;W[:,CHEST]=(1-h)*(1-f);W[i,A]+=(1-h)*f;fold=(1-h)*f
    elif b.startswith(('antler','crown','bead')):W[:,HEAD]=1
    elif b.startswith(('neck_','lapel')):
        if b[0]=='n':W[:,CHEST]=1
        else:W=bodyw()
    elif b.startswith(('band_panel','band_rune','piping_p')):  # hangs between the two front chains
        _,j=tree.query(P);v=np.clip((1.058-y)/.955,0,1);hh=np.where(v<CY[1],0,np.where(v<CY[2],1,2));tt=np.zeros(n)
        for q_ in(1,2):m=abs(v-CY[q_])<.05;hh=np.where(m,q_-1,hh);tt=np.where(m,(v-CY[q_]+.05)/.1,tt)
        h1=np.minimum(hh+1,2);top=ss(.02,.10,v);W[:,HIPS]=1-top;fr=ss(-.075,.075,x)
        for c,wc in((0,fr),(7,1-fr)):np.add.at(W,(i,17+c*3+hh),top*wc*(1-tt));np.add.at(W,(i,17+c*3+h1),top*wc*tt)
    elif b.startswith('coat_upper'):
        f,_=bodies.armw(WHO,P,ed,5);e=ss(.235,.345,t);W=bodyw()*(1-f)[:,None];W[i,A]+=f*(1-e);W[i,A+1]+=f*e;fold=f
    elif b.startswith(('pauldron','paul_cap','slim','yoke')):W[:,CHEST]=.45;W[i,A]=.55;fold[:]=.55
    elif b.startswith(('bracer','bstrap','cuff')):W[i,A+1]=1;fold[:]=1
    elif b.startswith(('glove','hand','stud','Sphere')) and (y.mean()<1.3):W[i,A+2]=1;fold[:]=1
    elif b.startswith(('blade','grip','guard','pommel')):W[:,RH]=1;fold[:]=1
    elif b.startswith(('trousers','boots','greave','knee','bootstrap','bootbuckle')):
        T=np.where(s>0,LT,RT);h=ss(.86,1.,y)*.75;kn=ss(.60,.47,y);ft=ss(.15,.10,y)
        if b.startswith('greave') :W[i,T+1]=1
        elif b.startswith('knee'):W[i,T+1]=.55;W[i,T]=.45
        elif b.startswith(('bootstrap','bootbuckle')):W[i,T+1]=1
        else:W[:,HIPS]=h;W[i,T]+=(1-h)*(1-kn);W[i,T+1]+=(1-h)*kn*(1-ft);W[i,T+2]+=(1-h)*kn*ft
    elif b.startswith(('coat_skirt','piping','band_','charm')):
        _,j=tree.query(P);a=ang[j];v=vv[j];u=a/(math.pi/4)-.5;c0=np.floor(u).astype(int);fr=u-c0;lo=c0<0;hi=c0>=7;c0=np.clip(c0,0,7);c1=np.minimum(c0+1,7);fr=np.where(lo|hi,0,fr);fr=fr*fr*(3-2*fr);hh=np.where(v<CY[1],0,np.where(v<CY[2],1,2));tt=np.zeros(n)
        for q_ in(1,2):m=abs(v-CY[q_])<.05;hh=np.where(m,q_-1,hh);tt=np.where(m,(v-CY[q_]+.05)/.1,tt)
        h1=np.minimum(hh+1,2);top=ss(.02,.10,v);W[:,HIPS]=1-top
        for c,wc in((c0,1-fr),(c1,fr)):
            np.add.at(W,(i,17+c*3+hh),top*wc*(1-tt));np.add.at(W,(i,17+c*3+h1),top*wc*tt)
    elif b.startswith(('helm','mask','void','eye')) or (b.startswith('Sphere')):W[:,HEAD]=1
    elif b.startswith('neck'):h=ss(1.55,1.70,y);W[:,HEAD]=h;W[:,CHEST]=1-h
    elif b.startswith(('collar','gorget')):W[:,CHEST]=1
    elif b.startswith(('buckle','knot','belt','halfbelt','button','sash_wrap')):c=.3;W[:,HIPS]=1-c;W[:,SPINE]=c
    elif '_trim' in b and b.split('_trim')[0].rstrip('0123456789') in('pauldron',):pass
    else:
        W=bodyw();f=np.zeros(n)
    return W,fold,s
VT=[];IX=[];LOD=[]
def pack(objs):
    out=[];idx=[];base=0
    for L in objs:
        m=L.data;m.calc_loop_triangles();nl=len(m.loops);co=np.empty(len(m.vertices)*3);m.vertices.foreach_get('co',co);co=co.reshape(-1,3);lv=np.empty(nl,int);m.loops.foreach_get('vertex_index',lv);nr=np.empty(nl*3);m.corner_normals.foreach_get('vector',nr);nr=nr.reshape(-1,3);uv=np.empty(nl*2);m.uv_layers[0].data.foreach_get('uv',uv);uv=uv.reshape(-1,2);pa=np.empty(len(co),int);m.attributes['part'].data.foreach_get('value',pa);mi=np.empty(len(co),int);m.attributes['matid'].data.foreach_get('value',mi);tr=np.empty(len(m.loop_triangles)*3,int);m.loop_triangles.foreach_get('loops',tr)
        P=np.stack([co[:,0],co[:,2],-co[:,1]],-1);N_=np.stack([nr[:,0],nr[:,2],-nr[:,1]],-1);W=np.zeros((len(P),41));F=np.zeros(len(P));sg=np.where(P[:,0]>0,1,-1)
        for p in np.unique(pa):k=pa==p;rmap=-np.ones(len(P),int);rmap[k]=np.arange(k.sum());ee=np.empty(len(m.edges)*2,int);m.edges.foreach_get('vertices',ee);ee=rmap[ee.reshape(-1,2)];ee=ee[(ee>=0).all(1)];W[k],F[k],_=weights(P[k],p,ee)
        if (W.sum(1)<.5).any():print('unweighted',{lows[p] for p in pa[W.sum(1)<.5]})
        def rot(q,o):
            x=q[:,0]*sg_-o[0];y=q[:,1]-o[1];c,s=math.cos(TH),math.sin(TH);return np.stack([(x*c+y*s+o[0])*sg_,-x*s+y*c+o[1],q[:,2]],-1)
        # raised arm -> hanging bind pose. AD must land on (0,-1)
        sg_=sg;R_=rot(P,SHO);c,s=math.cos(TH),math.sin(TH);chk=np.array([AD[0]*c+AD[1]*s,-AD[0]*s+AD[1]*c]);assert chk[1]<-.99,chk
        P2=P+(R_-P)*F[:,None];sg_=sg[lv];Rn=rot(N_,(0,0));N2=N_+(Rn-N_)*F[lv][:,None];N2/=np.maximum(np.linalg.norm(N2,axis=1),1e-6)[:,None]
        o4=np.argsort(-W,1)[:,:4];w4=np.take_along_axis(W,o4,1);w4/=w4.sum(1)[:,None];wi=np.round(w4*255).astype(int);wi[:,0]+=255-wi.sum(1)
        key=np.concatenate([lv[:,None],np.round(N2*50).astype(int),np.round(uv*8192).astype(int)],1);_,fi,inv=np.unique(key,axis=0,return_index=True,return_inverse=True);inv=inv.ravel();l=lv[fi]
        d=np.zeros(len(fi),np.dtype([('p','<f4',3),('n','i1',4),('uv','<u2',2),('m','u1'),('part','u1'),('pad','u1',2),('b','u1',4),('w','u1',4)]));d['p']=P2[l];d['n'][:,:3]=np.round(N2[fi]*127);d['uv']=np.round(np.clip(np.stack([uv[fi,0],1-uv[fi,1]],-1),0,1)*65535);d['m']=mi[l];d['part']=np.array([1 if lows[q].startswith(('coat_skirt','piping')+(('band_','charm') if WHO=='runa' else ())) else 2 if lows[q].startswith(('blade','grip','guard','pommel')) else 3 if lows[q].startswith(('paul','slim')) else 0 for q in range(len(lows))])[pa[l]];d['b']=o4[l];d['w']=wi[l];out.append(d);idx.append(inv[tr]+base);base+=len(d)
    return np.concatenate(out),np.concatenate(idx).astype('<u4')
def write(f,sets):
    with open(f,'wb') as q:
        q.write(CJ.astype('<f4').tobytes())
        for d,i in sets:q.write(struct.pack('<II',len(d),len(i)));q.write(d.tobytes());q.write(i.tobytes());log(len(d),'verts',len(i)//3,'tris')
hiS=pack(low.values())
for L in low.values():
    m=L.modifiers.new('d','DECIMATE');m.ratio=.27 if WHO=='runa' else .30
bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
for L in low.values():me=bpy.data.meshes.new_from_object(L.evaluated_get(dg));L.modifiers.clear();L.data=me
write(WHO+'.bin',[hiS,pack(low.values())]);log('done',os.path.getsize(WHO+'.bin')//1024,'KB')
