#pragma once
#define HDR "#version 300 es\nprecision highp float;precision highp int;precision highp sampler2DShadow;\n"
// ---- shared by every mesh: skinned characters, the hall, shards ----
static const char* VS_MESH = HDR R"(
layout(location=0) in vec3 aP; layout(location=1) in vec3 aN; layout(location=2) in vec4 aC; layout(location=3) in vec4 aB; layout(location=4) in vec4 aW;
uniform vec4 uB[123]; uniform mat4 uVP; uniform float uOut; uniform int uMode,uBk; uniform float uAsm,uT,uCheer; uniform vec3 uCam;
out vec3 W,O; centroid out vec3 N,LM; centroid out vec4 C; out float Fw; flat out int M,K;
void main(){
  vec3 p=aP,n=aN; O=aP; LM=vec3(aB.x/255.,aW.x,aW.w); C=aC; M=int(aC.a*255.+.5); K=max(aB.x,aB.y)>16.5?1:0; Fw=aB.w/40.; if(uMode==2){K=aB.w>.5?3:2; if(K==3) O=(aB.xyz-128.)*.01;}
  if(uBk>0){ C=vec4((aC.xz*256.+aC.yw)*(255./65535.),0.,1.); M=int(length(aN)+.5)-1; Fw=0.; } // baked skins carry texture coordinates in the colour, material in the normal's length
  if(uMode==0){
    ivec4 b=ivec4(aB+.5)*3; vec4 r0=uB[b.x]*aW.x+uB[b.y]*aW.y+uB[b.z]*aW.z+uB[b.w]*aW.w,r1=uB[b.x+1]*aW.x+uB[b.y+1]*aW.y+uB[b.z+1]*aW.z+uB[b.w+1]*aW.w,r2=uB[b.x+2]*aW.x+uB[b.y+2]*aW.y+uB[b.z+2]*aW.z+uB[b.w+2]*aW.w;
    vec4 q=vec4(aP,1); p=vec3(dot(r0,q),dot(r1,q),dot(r2,q)); n=normalize(vec3(dot(r0.xyz,aN),dot(r1.xyz,aN),dot(r2.xyz,aN)));
  }else if(uMode==1){ K=2;
    float k=clamp((uAsm-aW.y*2.6)/1.1,0.,1.); float e=1.-pow(1.-k,4.);
    if(aB.z>.5){float ph=aB.w*.0246*6.28; p.y+=abs(sin(uT*(4.2+aB.w*.012)+ph))*(.03+.42*uCheer)*aW.z; p.x+=sin(uT*1.3+ph)*.06*aW.z; }
    p.y+=(1.-e)*(aB.y>0.5?34.:-22.); if(k<=0.) p=vec3(0,-9999,0);
  }
  W=p; N=n; gl_Position=uVP*vec4(p,1);
})";
static const char* FS_DEPTH = HDR "void main(){}";
static const char* FS_MESH = HDR R"(
in vec3 W,O; centroid in vec3 N,LM; centroid in vec4 C; in float Fw; flat in int M,K; layout(location=0) out vec4 o;
uniform vec3 uCam,uSun,uRim,uGlow,uFog,uAmb,uLin; uniform mat4 uSVP; uniform sampler2DShadow uShadow,uShadowF; uniform mat4 uSVF; uniform sampler2D uRefl,uFace,uLm; uniform float uLmOn; uniform mediump sampler2DArray uTex,uSkin; uniform int uBk; uniform float uTexOn,uSkinOn,uLite; uniform vec3 uTint,uTintM,uEye; uniform float uNear; uniform vec3 uMark; uniform vec4 uFu,uFv;
uniform vec2 uRes; uniform float uT,uReflOn,uAsm,uSlow,uBurn; uniform int uPass,uDyn; uniform vec4 uL[8]; uniform vec3 uLC[8]; uniform vec4 uWave; uniform mediump samplerCube uEnv; uniform float uEnvOn; uniform vec3 uKey,uEnvP;
// the arena captured from inside, blurred by roughness; rays are bent so that walls line up with where they really stand
vec3 envAt(vec3 r,float l){ vec3 a=(vec3(60.,r.y>0.?30.:0.,75.)*sign(r)-W)/(abs(r)+1e-4)*sign(r); if(abs(W.x)<60.&&abs(W.z)<75.&&W.y>-1.) r=W+r*max(min(a.x,min(a.y,a.z)),1.5)-uEnvP; return textureLod(uEnv,r,l).rgb; }
float h21(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
float vn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h21(i),h21(i+vec2(1,0)),f.x),mix(h21(i+vec2(0,1)),h21(i+vec2(1,1)),f.x),f.y);}
float n3(vec3 p){return (vn(p.xy+p.z*.37)+vn(p.yz+p.x*.41)+vn(p.zx+p.y*.43))/3.;}
// material layer: projected along the three axes. Returns colour detail in x, height in y; bends n along the surface relief
vec2 mat3x(float L,vec3 q,inout vec3 n,vec3 an,float sc,float k){ vec3 w=pow(an,vec3(uLite>.5?48.:7.)); w/=w.x+w.y+w.z; vec3 dx=dFdx(q)*sc,dy=dFdy(q)*sc; q*=sc; vec2 r=vec2(0); vec3 g=vec3(0); vec4 t;
  if(w.x>.03){t=textureGrad(uTex,vec3(q.zy,L),dx.zy,dy.zy); r+=t.xw*w.x; g+=vec3(0,t.z-.5,t.y-.5)*w.x;} if(w.y>.03){t=textureGrad(uTex,vec3(q.xz,L),dx.xz,dy.xz); r+=t.xw*w.y; g+=vec3(t.y-.5,0,t.z-.5)*w.y;} if(w.z>.03){t=textureGrad(uTex,vec3(q.xy,L),dx.xy,dy.xy); r+=t.xw*w.z; g+=vec3(t.y-.5,t.z-.5,0)*w.z;}
  g-=n*dot(g,n); n=normalize(n-g*k); return r;}
float farShadow(vec3 n){ vec4 s=uSVF*vec4(W+n*.16,1); vec3 q=s.xyz*.5+.5; if(any(greaterThan(abs(q-.5),vec3(.499)))) return 1.; float k=0.; for(int i=0;i<4;i++) k+=texture(uShadowF,vec3(q.xy+(vec2(i&1,i>>1)-.5)*.0007,q.z-.0012)); return k*.25; } // the whole arena, once: long views keep their shadows
float shadow(vec3 n){
  vec4 s=uSVP*vec4(W+n*.035,1); vec3 q=s.xyz*.5+.5; float ed=smoothstep(.43,.49,max(abs(q.x-.5),abs(q.y-.5))); if(ed>=1.||abs(q.z-.5)>.495) return farShadow(n);
  float k=0.,a=h21(gl_FragCoord.xy)*6.28; mat2 r=mat2(cos(a),sin(a),-sin(a),cos(a)); int nk=uLite>.5?4:6; for(int i=0;i<6;i++){if(i>=nk)break;float t=float(i)*2.4; k+=texture(uShadow,vec3(q.xy+r*vec2(cos(t),sin(t))*(.0003+.00026*float(i)),q.z-.0011));} k/=float(nk); return ed>0.?mix(k,farShadow(n),ed):k;
}
#define SKINFACE 11
void main(){
  if(uNear<.99){ vec2 q=floor(mod(gl_FragCoord.xy,4.)); float b=fract(dot(q,vec2(.25,.5))+floor(q.y*.5)*.125+floor(q.x*.5)*.0625); if(b>=uNear) discard; } // bodies against the lens dissolve
  if(uPass==1&&W.y<0.02) discard; int M0=M,m=M==SKINFACE?1:M;
  vec3 v=normalize(uCam-W),n=dot(N,N)>1e-8?normalize(N):vec3(0,1,0); bool room=m==5||m==6||m==12||(m==2&&K>=2); bool back=!room&&(gl_FrontFacing==(uPass==1)); if(back) n=-n;
  float cd=length(uCam-W),near=1.-smoothstep(3.5,10.,cd); vec3 alb=pow(C.rgb,vec3(2.2)); float bR=.7; if(uBk>0){ alb=vec3(.02); if(uSkinOn>.5){ vec2 u=C.rg; alb=pow(texture(uSkin,vec3(u,float(uBk-1))).rgb,vec3(2.2)); if(m==9||m==0) alb*=uTint; else if(m==2) alb*=uTintM; else if(m==3) alb=uEye; else if(m==1) alb*=vec3(.52,.48,.46); vec3 t=texture(uSkin,vec3(u,float(uBk))).rgb; bR=t.b; if(!back){ vec2 q=(t.rg*255.-128.)/127.; q*=m==9?.62:m==0?.6:1.; bR=m==9?mix(bR,.52,.45):bR; vec3 a=dFdx(W),b=dFdy(W); vec2 da=dFdx(u),db=dFdy(u); vec3 x=cross(b,n),y=cross(n,a); vec3 T=x*da.x+y*db.x,Bt=x*da.y+y*db.y; float k=inversesqrt(max(max(dot(T,T),dot(Bt,Bt)),1e-20)); n=normalize((T*q.x-Bt*q.y)*k*(uPass==1?0.:1.)+n*sqrt(max(.05,1.-dot(q,q)))); } } } if(M0==SKINFACE){vec4 p=vec4(O,1.); vec2 u=vec2(dot(uFu,p),dot(uFv,p)); alb=mix(alb,pow(texture(uFace,u).rgb,vec3(2.2)),clamp(Fw,0.,1.))*.80;} if(m==1) alb=mix(vec3(dot(alb,vec3(.3,.6,.1))),alb,.72); float R=.8,F0=.04,met=0.; vec3 em=vec3(0);
  if(uBurn>0.){float b=n3(O*vec3(16.,13.,16.)); if(b<uBurn) discard; em+=vec3(3.,.9,.2)*smoothstep(uBurn+.05,uBurn,b);}
  // surface detail: small bumps in model space, so they stick to moving bodies
  if(uBk==0&&uDyn==0&&near>.01&&!room&&m!=3&&m!=8){float s=m==0?95.:m==2?46.:m==10?120.:m==7?150.:m==1?170.:70.; vec3 q=O*s; if(m==10||m==7) q.y*=.22; float a=m==0?.20:m==2?.13:m==10?.75:m==7?.5:m==1?.055:.22; float b=n3(q); vec3 g=vec3(n3(q+vec3(.35,0,0))-b,n3(q+vec3(0,.35,0))-b,n3(q+vec3(0,0,.35))-b); n=normalize(n-(g-n*dot(g,n))*a*near*3.); alb*=1.+(b-.5)*(m==10?1.5:m==7?.9:m==2?.5:.4)*near; }
  if(m==0){R=.92; if(back) alb=K==1?uLin:alb*.25; }
  if(m==1){R=.52;} if(m==2){met=1.;R=.36+.30*n3(O*23.);} if(m==9)R=.55; if(m==10)R=1.; if(m==7)R=.62; if(m==4)R=.60; if(m==8){R=.08;F0=.10;alb=vec3(.004,.007,.007);} if(uBk>0){ R=clamp(bR,.16,1.); if(m==9) F0=.05; }
  if(uBk==3&&(m==9||m==0)&&O.z<0.&&abs(O.x)<.125&&!back){ // his mark, stitched across the shoulders: it gains strands with rank and warms with Momentum
    vec2 p=(O.xy-vec2(0.,1.405))/.078; float r=length(p); if(r<1.6||(abs(p.x)<.3&&p.y<0.&&p.y>-5.)){ float a=atan(p.y,p.x),aa=max(length(fwidth(p))*.8,.012),k=0.,w=.040;
      float s1=sin(8.*a),c1=cos(8.*a),q1=sqrt(1.+pow(.10*8.*c1/max(r,.1),2.)),d1=abs(r-1.12-.10*s1)/q1,d2=abs(r-1.12+.10*s1)/q1; k=max(smoothstep(w+aa,w-aa*.3,d1),smoothstep(w+aa,w-aa*.3,d2)); k=max(k,smoothstep(.022+aa,.01,abs(r-1.36)));
      float f=.50+.34*cos(4.*a),g=1.36*sin(4.*a),e=abs(r-f)/sqrt(1.+pow(g/max(r,.12),2.)); k=max(k,smoothstep(w+aa,w-aa*.3,e)); if(uMark.y>1.5){ float f2=.50-.34*cos(4.*a),e2=abs(r-f2)/sqrt(1.+pow(g/max(r,.12),2.)); k=max(k,smoothstep(w+aa,w-aa*.3,e2)); }
      if(uMark.y>3.5&&p.y<-1.4){ float t=-p.y-1.4,u=fract(t/.42)-.5; float b=min(abs(p.x),max(abs(abs(p.x)-(.5-abs(u))*.34),abs(p.x)-.2)); k=max(k,smoothstep(.03+aa,.012,b)*step(t,3.2)); }
      k*=smoothstep(-.02,-.06,O.z); alb=mix(alb,vec3(.17,.105,.040),k*.85); met=max(met,k*.6); R=mix(R,.46,k*.8); em+=mix(vec3(1.,.50,.13),vec3(1.5,.32,.06),uMark.z)*k*uMark.x*.42; } }
  if(!room){vec3 dx=dFdx(n),dy=dFdy(n); R=min(1.,sqrt(sqrt(R*R*R*R+min(.35,2.*(dot(dx,dx)+dot(dy,dy))))));}
  float nv=clamp(dot(n,v),.001,1.),nl=dot(n,uSun),sh=uPass==1?1.:shadow(n);
  bool tx=uTexOn>.5&&K>=2;
  if(m==6||m==12||(m==2&&tx)){ vec3 q=W,gn=n,an=abs(n); if(K==3){q=O; an=abs(cross(dFdx(O),dFdy(O))); an/=max(max(an.x,an.y),max(an.z,1e-6));}
    float id=h21(floor(C.rg*255.+.5)*.137+floor(C.b*255.+.5)*.0123); // every block is cut from its own part of the stone
    if(m==6){ vec2 t=an.y>.6?q.xz:(an.x>an.z?q.zy:q.xy); float big=vn(t*.45)*.6+vn(t*1.7)*.4; if(tx){ vec2 d=mat3x(0.,q+vec3(id*7.3,id*3.1,id*5.7),n,an,.46,2.6); alb*=(.16+1.34*d.x)*(.62+.52*big); alb*=mix(.62,1.12,smoothstep(.15,.65,d.y)); R=.93-.22*d.y; } else alb*=.55+.75*big; alb*=mix(vec3(1.06,1.,.92),vec3(.90,.97,1.06),vn(t*.31+9.)); float moss=smoothstep(.58,.85,vn(t*.42+3.)+.25*vn(t*5.))*smoothstep(.1,.8,gn.y); alb=mix(alb,vec3(.028,.040,.018)*(.6+.8*big),moss*.6); alb*=1.-.45*smoothstep(1.3,.0,W.y)*vn(t*.9+20.)*step(-.5,W.y); }
    else if(m==12){ if(tx){ vec2 d=mat3x(2.,q+vec3(id*3.7,floor(id*5.)*.2/.95,id*2.3),n,an,.95,1.7); alb*=.10+1.75*d.x; R=.80-.18*d.y; } else alb*=.8+.4*vn(q.xy*vec2(3.,40.)); }
    else { vec2 d=mat3x(3.,q+id*4.,n,an,1.25,.9); alb*=.35+1.25*d.x; R=clamp(.30+.75*(1.-d.x)+.1*d.y,.22,.9); }
    nl=dot(n,uSun); nv=clamp(dot(n,v),.001,1.); }
  float kn=0.;
  if(m==5){ vec2 p=W.xz,cell=p/2.5+vec2(.5*mod(floor(p.y/2.5),2.),0.),fr=abs(fract(cell)-.5); float hh=h21(floor(cell)); vec2 q2=fract(cell)*2.5; float wob=(vn(p*3.)-.5)*.02; float fw=length(fwidth(p))*.4,mx=max(fr.x,fr.y)+wob*.6*near; float seam=smoothstep(.486-fw*1.2,.492+fw*.4,mx)*clamp(.012/(fw+.004),.0,1.); vec2 fd=vec2(.5); if(uTexOn>.5){ float ro=floor(hh*4.); vec2 pr=ro<1.?p:ro<2.?vec2(-p.y,p.x):ro<3.?-p:vec2(p.y,-p.x); vec3 tq=vec3(pr+hh*17.,1.); tq.xy*=.40; vec4 t4=texture(uTex,tq); fd=t4.xw; vec2 gg=t4.yz-.5; gg=ro<1.?gg:ro<2.?vec2(gg.y,-gg.x):ro<3.?-gg:vec2(-gg.y,gg.x); n=normalize(n-vec3(gg.x,0.,gg.y)*2.2-vec3(sign(fract(cell.x)-.5)*step(fr.y,fr.x),0.,sign(fract(cell.y)-.5)*step(fr.x,fr.y))*-.35*smoothstep(.455,.486,mx)*near); } float big=vn(p*.35)*.55+vn(p*1.7)*.45,fine=vn(p*7.)*.6+vn(p*23.)*.4; alb=mix(vec3(.040,.043,.043),vec3(.090,.090,.083),hh*.55+big*.45)*(.75+.5*fine)*(uTexOn>.5?.12+1.55*fd.x:1.); float crk=0.; alb*=(1.-.72*seam)*(1.-.55*crk); alb=mix(alb,vec3(.026,.036,.018),smoothstep(.60,.85,vn(p*.23+5.))*(.25+.75*seam)*.8);
    float r=length(p),a=atan(p.y,p.x); for(int q=0;q<2;q++){ float R0=q==0?7.2:17.5,A=q==0?.66:.52,F=q==0?9.:22.,w=q==0?.19:.15; if(abs(r-R0)>A+w+.7) continue; float s=sin(F*a),cs=cos(F*a),sl=sqrt(1.+pow(A*F*cs/max(r,.1),2.)),d1=abs(r-R0-A*s)/sl,d2=abs(r-R0+A*s)/sl,aa=.012+cd*.0012; float e1=smoothstep(aa*2.,0.,abs(d1-w)-.018),e2=smoothstep(aa*2.,0.,abs(d2-w)-.018); if(cs>0.) e2*=smoothstep(w-.02,w+.03,d1); else e1*=smoothstep(w-.02,w+.03,d2); kn=max(kn,max(e1,e2)); kn=max(kn,smoothstep(aa*2.,0.,abs(abs(r-R0)-A-.55)-.02)); } kn*=(1.-seam)*smoothstep(.25,.6,vn(p*1.1+20.)+.25); alb=mix(alb,vec3(.42,.27,.10),kn*.85); met=kn*.8; R=mix(.52+.4*fine,.34,kn); float wet=smoothstep(.52,.75,vn(p*.16+11.)); R=mix(R,.12,wet*(1.-seam)); F0=mix(.04,.05,wet); alb*=1.-.45*wet; n=normalize(n+vec3(vn(p*11.)-.5,0.,vn(p*11.+5.)-.5)*.10*(1.-wet)*near); nl=dot(n,uSun); nv=clamp(dot(n,v),.001,1.); }
  float wrap=m==1?.22:m==10||m==7?.30:m==0?.08:0.; float dl=clamp((nl+wrap)/(1.+wrap),0.,1.)*sh; vec3 sun=uKey;
  vec3 amb=uAmb*mix(.30,1.05,n.y*.5+.5); bool baked=false;
  if(uLmOn>.5){ vec3 fl=texture(uLm,W.xz/vec2(120.,150.)+.5).rgb; fl*=fl*2.; baked=uDyn==0&&K==2; if(baked){ vec3 g0=normalize(N); amb=(m==5?fl:LM*LM*2.)*clamp(1.+.55*(n.y-g0.y)+.45*(nl-dot(g0,uSun)),.35,1.8); } else amb=mix(amb,fl*mix(.45,1.05,n.y*.5+.5),.60*exp(-max(W.y-2.,0.)*.12)); }
  if(uEnvOn>.5&&!baked&&uPass!=1) amb=mix(amb,envAt(n,5.)*1.15,.55);
  amb=max(amb,uAmb*.27); vec3 dif=amb+sun*dl; vec3 spc=vec3(0); vec3 f0=mix(vec3(F0),alb,met); float a2=R*R*R*R;
  { vec3 h=normalize(uSun+v); float nh=max(dot(n,h),0.),d=nh*nh*(a2-1.)+1.; spc+=sun*sh*max(nl,0.)*min(a2/(3.14*d*d),6.)*.25; }
  for(int i=0;i<8;i++){ if(uL[i].w<=.002) continue; vec3 d=uL[i].xyz-W; float r2=dot(d,d); vec3 l=d*inversesqrt(r2+1e-4); float at=uL[i].w/(1.+r2*.42),k=clamp((dot(n,l)+.25+wrap)/(1.25+wrap),0.,1.); dif+=uLC[i]*at*k*(baked&&i>3?.22:1.); vec3 h=normalize(l+v); float nh=max(dot(n,h),0.),q=nh*nh*(a2-1.)+1.; spc+=uLC[i]*at*max(dot(n,l),0.)*min(a2/(3.14*q*q),5.)*.25; }
  vec3 r=reflect(-v,n); vec3 env=mix(uFog*1.6,uAmb*2.1,smoothstep(-.2,.7,r.y))+vec3(.35,.24,.12)*smoothstep(.12,.0,abs(r.y-.10))*.5; float fre=room?pow(1.-nv,5.):.22*pow(1.-nv,5.);
  if(room) spc=min(spc,vec3(m==5?.35:.8));
  vec3 c=alb*dif*(1.-met)+spc*mix(f0,vec3(1),fre*.5)*(met>.5?2.2:1.);
  if(uEnvOn>.5&&uPass!=1){ vec4 q=R*vec4(-1.,-.0275,-.572,.022)+vec4(1.,.0425,1.04,-.04); float g=min(q.x*q.x,exp2(-9.28*nv))*q.x+q.y; vec2 ab=vec2(-1.04,1.04)*g+q.zw; float oc=baked?clamp(dot(amb,vec3(.3,.6,.1))/(dot(uAmb,vec3(.3,.6,.1))+.02)*1.1,.12,1.):.95; if(m==5&&uReflOn>.5) oc*=.45; if(!room||R<.6||met>.1||(uLite<.5&&cd<16.)) c+=envAt(r,R*5.)*(f0*ab.x+ab.y)*oc*(met>.5?1.35:1.)*(room&&R>=.6&&met<.1?smoothstep(16.,11.,cd):1.); }
  else c+=env*(f0+(max(vec3(1.-R),f0)-f0)*fre)*(met>.0?mix(.35,1.1,1.-R):1.-R)*(room?.35:1.);
  if(m==1){ c+=alb*vec3(.30,.06,.02)*smoothstep(-.3,.1,nl)*(1.-smoothstep(.1,.5,nl))*sh; }
  if(m==0||m==10){ c+=alb*uAmb*pow(1.-nv,3.)*(m==10?1.6:.45); }
  if(m==7){ vec3 t=normalize(vec3(0,-.25,-1)); float th=dot(t,normalize(uSun+v)); c+=alb*sun*sh*pow(max(1.-th*th,0.),24.)*.55; }
  if(m==4&&uBk==0){ float k=n3(O*vec3(9.,7.,9.)); c*=mix(.62,1.08,smoothstep(.3,.62,k)); }
  if(m==3) em+=alb*2.6*uGlow;
  if(m==5){ vec2 uv=gl_FragCoord.xy/uRes; float wet=smoothstep(.52,.75,vn(W.xz*.16+11.)); if(uReflOn>.5){ vec2 q=uv+(vec2(vn(W.xz*6.),vn(W.xz*6.+9.))-.5)*mix(.030,.006,wet); float b=mix(.006,.0012,wet); vec3 rf=(texture(uRefl,q).rgb*2.+texture(uRefl,q+vec2(b,b)).rgb+texture(uRefl,q-vec2(b,b)).rgb+texture(uRefl,q+vec2(b,-b)).rgb+texture(uRefl,q+vec2(-b,b)).rgb)/6.; c+=rf*mix(.035,.30,wet)*(.35+.65*pow(1.-nv,3.))+rf*kn*.12; }
    vec2 p=W.xz; float dw=length(p-uWave.xy)-uWave.z; spc=min(spc,vec3(.9)); em+=vec3(.55,.75,.62)*uWave.w*exp(-dw*dw*4.)*.55; float bf=smoothstep(.09,0.,abs(uAsm-1.4-length(p)*.045)); em+=vec3(.55,.36,.15)*bf*bf*(.25+kn)*step(uAsm,6.); }
  if(m==7) c=min(c,alb*3.2+.012); if(m==8) c=mix(vec3(.004,.009,.008),vec3(.020,.034,.031),smoothstep(1.700,1.790,O.y)); if(!room){ if(back&&M!=3) c=min(c*.35,vec3(.014,.015,.017)); else { c+=uRim*pow(1.-nv,3.)*(m==8?0.:m==7?.05:m==0?.10:.20); float bk=clamp(dot(n,uSun)*.6+.45,0.,1.)*clamp(.35-dot(v,uSun)*.9,0.,1.); if(K<2||uDyn==1) c+=uKey*pow(1.-nv,3.5)*bk*(m==8?0.:m==0?.16:m==7?.12:.30)*mix(.45,1.,sh); } float pk=max(c.r,max(c.g,c.b)),lim=m==2?.95:m==1?.80:m==8?.10:.55; if(pk>lim) c*=(lim+(pk-lim)/(1.+(pk-lim)*6.))/pk; } c+=em; // no highlight on a body can blow out to white
  float ht=clamp(W.y/40.,0.,1.),sg=max(dot(-v,uSun),0.); vec3 fog=uFog*mix(1.,1.9,ht)+uKey*(.045*pow(sg,5.)+.012*sg); float den=1.-exp(-pow(cd*.0074,1.6)); den=max(den,1.-exp(-smoothstep(9.,70.,cd)*.55*exp(-max(W.y,0.)*.45))); den=max(den,smoothstep(-1.5,-13.,W.y)*.97); c=mix(c,W.y<-1.5?uFog*.35:fog,den*.94);
  if(any(isnan(c))||any(isinf(c))) c=uFog; // an invalid pixel must never reach the bloom
  o=vec4(clamp(c,0.,24.),1);
})";
// ---- sky: stars and aurora ----
static const char* VS_FULL = HDR "out vec2 U; void main(){vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2);U=p;gl_Position=vec4(p*2.-1.,.99999,1);}";
static const char* FS_SKY = HDR R"(
in vec2 U; out vec4 o; uniform vec3 uX,uY,uZ,uFog,uAu,uAv,uSun,uKey,uZen; uniform float uT,uMir,uSkyOn,uCov,uLite; uniform sampler2D uPan,uCl;
float h21(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
float vn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h21(i),h21(i+vec2(1,0)),f.x),mix(h21(i+vec2(0,1)),h21(i+vec2(1,1)),f.x),f.y);}
void main(){
  vec2 q=U*2.-1.; vec3 d=normalize(uZ+uX*q.x+uY*q.y); d.y*=uMir; float y=d.y,sg=max(dot(d,uSun),0.); vec3 kn=uKey/max(max(uKey.r,uKey.g),uKey.b);
  vec3 c=mix(uFog*1.5+kn*.05*pow(sg,3.),uZen,1.-exp(-max(y,0.)*3.6));
  if(y>.02){
    vec2 s=d.xz/(y+.6)*210.; float st=h21(floor(s)); c+=vec3(.8,.9,1.)*smoothstep(.988,1.,st)*smoothstep(.34,.0,length(fract(s)-.5))*(.6+.4*sin(uT*2.+st*900.))*.75*smoothstep(.1,.5,y);
    vec2 p=d.xz/(y+.22);
    if(uLite<.5) for(int i=0;i<3;i++){ float f=float(i),w=vn(p*1.1+vec2(uT*.03+f*4.,f*7.))*2.4; float b=abs(p.x*.7+w-1.7-f*1.1+p.y*.25);
      float ray=.55+.45*vn(vec2(p.y*9.+w*5.,uT*.25+f)); float k=exp(-b*5.)*ray*smoothstep(.02,.3,y);
      c+=mix(uAu,uAv,clamp(f*.35+y*.4-.15,0.,1.))*k*.22; } }
  float cv=0.; if(uSkyOn>.5&&y>0.){ vec2 p=d.xz/(y+.13)*.105,g=vec2(uT*.0011,uT*.0007); float lod=clamp(1.5-y*4.,0.,2.); vec4 a=textureLod(uCl,p+g,lod),b=textureLod(uCl,p.yx*.47-g*.6+.37,lod);
    float ka=a.r*uCov,kb=b.r*uCov*.8; vec3 lit=uKey*(.10+.42*pow(sg,6.)+.10*sg)+uZen*.8,sh=uZen*.55+uFog*.8; vec3 ca=sh+lit*a.g,cb=sh+lit*b.g*.8; float h=smoothstep(.0,.16,y); c=mix(c,cb,kb*h); c=mix(c,ca,ka*h); cv=max(ka,kb)*h; }
  c+=uKey*(smoothstep(.99955,.99972,dot(d,uSun))*5.5*(.8+.2*vn(d.xz*180.))+pow(sg,900.)*1.4+pow(sg,60.)*.14)*(1.-cv*.85); // the moon and its glow
  if(uSkyOn>.5){ float la=asin(clamp(y,-1.,1.))*57.2958/1.5,v=1.-(la+4.)/35.; if(v>.002&&v<1.){ vec2 u=vec2(.5+atan(d.x,-d.z)/6.28318,v); vec3 t=textureLod(uPan,u,0.).rgb; float a=1.-smoothstep(.93,.99,t.b),D=t.b*t.b; vec3 mt=uKey*t.r*.23+(uZen*1.3+uFog*.8)*t.g*.62; float f=1.-exp(-D*2.3-.16); mt=mix(mt,uFog*1.7+kn*.05*pow(sg,3.),f); mt=mix(mt,uFog*1.7,.75*smoothstep(9.,-2.,la)); c=mix(c,mt,a); } }
  if(any(isnan(c))||any(isinf(c))) c=uFog; // an invalid pixel must never reach the bloom
  o=vec4(clamp(c,0.,24.),1);
})";
// ---- blurs the captured surroundings, wider for rougher surfaces ----
static const char* FS_ENV = HDR R"(in vec2 U;out vec4 o;uniform mediump samplerCube uE;uniform vec3 uX,uY,uZ;uniform float uR;
void main(){vec3 n=normalize(uZ+uX*(U.x*2.-1.)+uY*(U.y*2.-1.));if(uR<.01){o=textureLod(uE,n,0.);return;}
  vec3 t=normalize(cross(abs(n.y)<.9?vec3(0,1,0):vec3(1,0,0),n)),b=cross(n,t),c=vec3(0);float w=0.,a=uR*uR;for(int i=0;i<48;i++){float e=(float(i)+.5)/48.,p=float(i)*2.39996;vec3 l;float k;
    if(uR>.95){float r=sqrt(e);l=vec3(cos(p)*r,sin(p)*r,sqrt(1.-e));k=1.;}else{float ct=sqrt((1.-e)/(1.+(a*a-1.)*e)),sn=sqrt(1.-ct*ct);vec3 h=vec3(cos(p)*sn,sin(p)*sn,ct);l=2.*h.z*h-vec3(0,0,1);k=l.z;}
    if(k<=0.)continue;c+=min(textureLod(uE,t*l.x+b*l.y+n*l.z,uR>.95?4.:1.+uR*4.).rgb,vec3(6))*k;w+=k;}o=vec4(c/max(w,1e-3),1);})";
// ---- effects: sparks, trails, rings, beams, bars ----
static const char* VS_FX = HDR "layout(location=0) in vec3 aP;layout(location=1) in vec3 aU;layout(location=2) in vec4 aC;uniform mat4 uVP;out vec3 U;out vec4 C;void main(){U=aU;C=aC;gl_Position=uVP*vec4(aP,1);}";
static const char* FS_FX = HDR R"(in vec3 U;in vec4 C;out vec4 o;uniform float uT;
float h2(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
float n2(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h2(i),h2(i+vec2(1,0)),f.x),mix(h2(i+vec2(0,1)),h2(i+vec2(1,1)),f.x),f.y);}
void main(){vec2 p=clamp(U.xy,-1.,1.);float k=1.;int t=U.z>7.9?int(U.z):int(U.z+.5);
  if(t==7){ // blade arc: x is age along the sweep, y runs from grip to edge. Fine streaks, a bright cutting edge, a soft tail
    float y=p.y*.5+.5,a=clamp(p.x,0.,1.),f=pow(1.-a,1.7); float st=n2(vec2(y*26.,a*2.5+3.))*.65+n2(vec2(y*61.,a*4.))*.35; float body=pow(y,3.2)*(.20+.75*st)*.55,edge=exp(-pow((y-.955)/.030,2.))*(1.3-.6*a); float head=exp(-a*a*90.)*pow(y,1.5)*.5; o=vec4(C.rgb*(body+edge+head)*f*smoothstep(1.,.985,y),0.); return; }
  if(t==6){ // flame: noise climbing through a tapering body, white-gold at the root and red at the tips
    float sd=fract(U.z)*97.,y=p.y*.5+.5,T=uT*2.1+sd; float n=n2(vec2(p.x*1.7+sd,y*2.3-T*1.25))*.62+n2(vec2(p.x*4.1-sd,y*4.8-T*2.1))*.30+n2(vec2(p.x*9.,y*9.-T*3.4))*.12; float x=p.x+(n-.5)*1.05*y+sin(T*1.7+y*3.)*.10*y;
    float w=mix(.46,.05,pow(y,.85))*smoothstep(-.02,.13,y); float b=smoothstep(w,w*.12,abs(x))*smoothstep(1.,.35,y+(n-.45)*.95); float hot=smoothstep(.25,.95,b)*(1.-y*.85); vec3 c=mix(vec3(.95,.13,.015),vec3(1.,.46,.09),smoothstep(.05,.6,b)); c=mix(c,vec3(1.,.84,.46),hot); o=vec4(c*b*(1.0+.75*hot),b*.55)*C.a; return; }
  if(t==8){ // impact: white core, four long blades and fine spikes, gone in a tenth of a second
    float r=length(p),a=atan(p.y,p.x),sd=fract(U.z)*97.; float sp=pow(n2(vec2(a*5.+sd,sd)),3.)*1.6; float k8=exp(-r*r*46.)*2.6+exp(-abs(p.y)*46.)*pow(max(1.-abs(p.x),0.),3.)*1.1+exp(-abs(p.x)*60.)*pow(max(1.-abs(p.y),0.),4.)*.6+sp*pow(max(1.-r,0.),2.5)*smoothstep(.05,.3,r); vec3 c=mix(C.rgb,vec3(1.),clamp(exp(-r*r*30.),0.,1.)*.8); o=vec4(c*k8*C.a*smoothstep(1.,.7,r),0.); return; }
  if(t==9){ // smoke and dust: soft, torn by noise, drifting apart with age (alpha)
    float r=length(p),sd=fract(U.z)*97.; float n=n2(p*1.9+sd)*.55+n2(p*4.3-sd)*.30+n2(p*9.1+sd*2.)*.15; float b=smoothstep(1.,.15,r+(n-.5)*1.1)*(.35+.9*n); b*=C.a; o=vec4(C.rgb*b*(.75+.6*(p.y*.5+.5)),b*.9); return; }
  if(t==0){float d=1.-min(length(p),1.);k=d*d*(1.+2.*d*d);}
  else if(t==1){float d=1.-abs(p.y);k=smoothstep(0.,.7,d)*(1.-abs(p.x)*abs(p.x));}
  else if(t==2){float r=length(p);k=smoothstep(.12,0.,abs(r-.86))+smoothstep(.55,.86,r)*step(r,.86)*.35;}
  else if(t==3){k=pow(1.-abs(p.x),2.)*(p.y*.5+.5);}
  else if(t==5){k=smoothstep(0.,.25,1.-abs(p.y))*.55+pow(max(p.y,0.),6.)*1.2;}
  o=C*k;})";
static const char* FS_DOWN = HDR R"(in vec2 U;out vec4 o;uniform sampler2D uA;uniform vec2 uPx;uniform float uFirst;
void main(){vec3 c=texture(uA,U).rgb*4.;c+=texture(uA,U+uPx).rgb+texture(uA,U-uPx).rgb+texture(uA,U+vec2(uPx.x,-uPx.y)).rgb+texture(uA,U-vec2(uPx.x,-uPx.y)).rgb;c/=8.;
if(uFirst>.5){c=min(c,vec3(12));float b=max(c.r,max(c.g,c.b));c*=smoothstep(1.0,2.4,b);}o=vec4(c,1);})";
static const char* FS_UP = HDR R"(in vec2 U;out vec4 o;uniform sampler2D uA;uniform vec2 uPx;
void main(){vec3 c=vec3(0);for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++)c+=texture(uA,U+vec2(x,y)*uPx).rgb*float((2-abs(x))*(2-abs(y)));o=vec4(c/16.,1);})";
// half-resolution pass: r = contact shadow, g = light scattered through the air towards the camera
static const char* FS_AO = HDR R"(in vec2 U;out vec4 o;uniform highp sampler2D uD;uniform sampler2DShadow uShadow;uniform vec2 uPx,uTn;uniform int uNA,uNS;uniform vec3 uEye,uX,uY,uZ,uSun;uniform mat4 uSVP;uniform float uT;
float lz(float d){return 51.2/(320.08-(2.*d-1.)*319.92);}
vec3 P(vec2 u){float z=lz(texture(uD,u).r);return vec3((u*2.-1.)*uTn*z,-z);}
float h(vec2 p){return fract(52.9829189*fract(dot(p,vec2(.06711056,.00583715))));}
void main(){vec3 p=P(U);float ao=0.,rot=h(gl_FragCoord.xy)*6.283;
  if(p.z>-70.){vec3 a=P(U+vec2(uPx.x,0))-p,b=p-P(U-vec2(uPx.x,0)),c=P(U+vec2(0,uPx.y))-p,d=p-P(U-vec2(0,uPx.y));vec3 n=normalize(cross(abs(a.z)<abs(b.z)?a:b,abs(c.z)<abs(d.z)?c:d));
    for(int i=0;i<14;i++){if(i>=uNA)break;float t=(float(i)+.5)/float(uNA),R=mix(.10,1.25,t*t),q=rot+float(i)*2.4;vec2 s=vec2(cos(q),sin(q))*R/(-p.z*uTn)*.5;vec3 v=P(U+s)-p;float l=length(v);ao+=max(0.,dot(n,v)/(l+.02)-.10)*smoothstep(1.7*R+.25,0.,l-R*.3);}
    ao=clamp(1.-ao/float(uNA)*2.5,0.,1.);ao=mix(ao,1.,smoothstep(40.,70.,-p.z));}else ao=1.;
  vec3 r=normalize(uX*(U.x*2.-1.)*uTn.x+uY*(U.y*2.-1.)*uTn.y+uZ);float L=min(-p.z/max(dot(r,uZ),.1),34.),f=0.,dt=L/float(uNS),j=h(gl_FragCoord.xy+7.);
  for(int i=0;i<18;i++){if(i>=uNS)break;vec3 w=uEye+r*(float(i)+j)*dt;vec4 s=uSVP*vec4(w,1);vec3 q=s.xyz*.5+.5;float e=smoothstep(.5,.40,max(abs(q.x-.5),abs(q.y-.5)))*step(q.z,1.);f+=(e>0.?texture(uShadow,vec3(q.xy,q.z-.002)):0.)*e*exp(-max(w.y,0.)*.07)*dt;}
  float g=dot(r,uSun);float sh=f/max(L,1.);o=vec4(ao,clamp(pow(clamp(sh*1.15,0.,1.),1.7)*min(L/26.,1.)*(.16+.75*pow(max(g*.5+.5,0.),5.)),0.,1.),0,1);})";
static const char* FS_AOB = HDR R"(in vec2 U;out vec4 o;uniform sampler2D uA;uniform highp sampler2D uD;uniform vec2 uPx;
float lz(float d){return 51.2/(320.08-(2.*d-1.)*319.92);}
void main(){float z=lz(texture(uD,U).r),w=0.;vec2 c=texture(uA,U).rg*.02;w=.02;for(int y=-2;y<=1;y++)for(int x=-2;x<=1;x++){vec2 u=U+(vec2(x,y)+.5)*uPx;float k=exp(-abs(lz(texture(uD,u).r)-z)*(6./(1.+z*.15)));c+=texture(uA,u).rg*k;w+=k;}o=vec4(c/w,0,1);})";
static const char* FS_POST = HDR R"(in vec2 U;out vec4 o;uniform sampler2D uA,uBl,uAO;uniform vec2 uSp;uniform float uSharp,uExp;uniform float uAOn;uniform vec3 uShaft;uniform float uT,uHurt,uSlow,uPunch,uFade;uniform vec3 uGA,uGB;
float h(vec2 p){return fract(sin(dot(p,vec2(12.98,78.23)))*43758.5);}
void main(){vec2 d=U-.5;float r=dot(d,d);vec2 ca=d*(r*.004+uPunch*.010*r*4.+uSlow*.006*r*4.);
  vec3 c=vec3(texture(uA,U-ca).r,texture(uA,U).g,texture(uA,U+ca).b);if(uSharp>.01){ // crispen the upscaled image without halos
    vec3 a=texture(uA,U+vec2(uSp.x,0)).rgb,b=texture(uA,U-vec2(uSp.x,0)).rgb,e=texture(uA,U+vec2(0,uSp.y)).rgb,f=texture(uA,U-vec2(0,uSp.y)).rgb; vec3 lo=min(min(a,b),min(e,f)),hi=max(max(a,b),max(e,f)); lo=min(lo,c); hi=max(hi,c); vec3 d=c*4.-a-b-e-f; c=clamp(c+d*uSharp*.5,lo*.88,hi*1.10+.004); }
  if(uAOn>.5){vec2 q=texture(uAO,U).rg;float lm=dot(c,vec3(.3,.6,.1));c*=mix(vec3(q.r),vec3(1),clamp(lm*.35,0.,.6));c+=uShaft*q.g;} c+=texture(uBl,U).rgb*.26;
  c*=uExp; float l=dot(c,vec3(.3,.6,.1)); c=mix(c,mix(vec3(l)*vec3(.62,.80,.80),c,.50)*.92,uSlow);
  float pk=max(c.r,max(c.g,c.b)); c=mix(c,vec3(pk),smoothstep(1.2,9.,pk)*.55); // very bright colours burn towards white, as on film
  c=(c*(2.51*c+.03))/(c*(2.43*c+.59)+.14); c=pow(clamp(c,0.,1.),vec3(1./2.2)); float lm=dot(c,vec3(.3,.6,.1)); c=mix(vec3(lm),c,.98);
  c+=uGA*(1.-smoothstep(0.,.55,lm))*smoothstep(0.,.08,lm)+uGB*smoothstep(.35,1.,lm); c=clamp(c,0.,1.); c=mix(c,c*c*(3.-2.*c),.42);
  c*=1.-r*(.75+uSlow*.5); c=mix(c,vec3(.75,.05,.03),clamp(uHurt*smoothstep(.12,.55,r),0.,.8));
  c+=(h(U*917.+fract(uT))-.5)*.022; o=vec4(c*uFade,1);})";
