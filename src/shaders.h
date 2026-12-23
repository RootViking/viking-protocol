#pragma once
#define HDR "#version 300 es\nprecision highp float;precision highp int;precision highp sampler2DShadow;\n"
// ---- shared by every mesh: skinned characters, the hall, shards ----
static const char* VS_MESH = HDR R"(
layout(location=0) in vec3 aP; layout(location=1) in vec3 aN; layout(location=2) in vec4 aC; layout(location=3) in vec4 aB; layout(location=4) in vec4 aW;
uniform vec4 uB[123]; uniform mat4 uVP; uniform float uOut; uniform int uMode; uniform float uAsm,uT,uCheer; uniform vec3 uCam;
out vec3 W,N,O; out vec4 C; out float Fw; flat out int M,K;
void main(){
  vec3 p=aP,n=aN; O=aP; C=aC; M=int(aC.a*255.+.5); K=max(aB.x,aB.y)>16.5?1:0; Fw=aB.w/40.;
  if(uMode==0){
    ivec4 b=ivec4(aB+.5)*3; vec4 r0=uB[b.x]*aW.x+uB[b.y]*aW.y+uB[b.z]*aW.z+uB[b.w]*aW.w,r1=uB[b.x+1]*aW.x+uB[b.y+1]*aW.y+uB[b.z+1]*aW.z+uB[b.w+1]*aW.w,r2=uB[b.x+2]*aW.x+uB[b.y+2]*aW.y+uB[b.z+2]*aW.z+uB[b.w+2]*aW.w;
    vec4 q=vec4(aP,1); p=vec3(dot(r0,q),dot(r1,q),dot(r2,q)); n=normalize(vec3(dot(r0.xyz,aN),dot(r1.xyz,aN),dot(r2.xyz,aN)));
  }else if(uMode==1){
    float k=clamp((uAsm-aW.y*2.6)/1.1,0.,1.); float e=1.-pow(1.-k,4.);
    if(aB.z>.5){float ph=aB.w*.0246*6.28; p.y+=abs(sin(uT*(4.2+aB.w*.012)+ph))*(.03+.42*uCheer)*aW.z; p.x+=sin(uT*1.3+ph)*.06*aW.z; }
    p.y+=(1.-e)*(aB.y>0.5?34.:-22.); if(k<=0.) p=vec3(0,-9999,0);
  }
  W=p; N=n; gl_Position=uVP*vec4(p,1);
})";
static const char* FS_DEPTH = HDR "void main(){}";
static const char* FS_MESH = HDR R"(
in vec3 W,N,O; in vec4 C; in float Fw; flat in int M,K; layout(location=0) out vec4 o;
uniform vec3 uCam,uSun,uRim,uGlow,uFog,uAmb,uLin; uniform mat4 uSVP; uniform sampler2DShadow uShadow; uniform sampler2D uRefl,uFace; uniform vec4 uFu,uFv;
uniform vec2 uRes; uniform float uT,uReflOn,uAsm,uSlow,uBurn; uniform int uPass,uDyn; uniform vec4 uL[8]; uniform vec3 uLC[8]; uniform vec4 uWave;
float h21(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
float vn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h21(i),h21(i+vec2(1,0)),f.x),mix(h21(i+vec2(0,1)),h21(i+vec2(1,1)),f.x),f.y);}
float n3(vec3 p){return (vn(p.xy+p.z*.37)+vn(p.yz+p.x*.41)+vn(p.zx+p.y*.43))/3.;}
float shadow(vec3 n){
  vec4 s=uSVP*vec4(W+n*.035,1); vec3 q=s.xyz*.5+.5; if(any(greaterThan(abs(q-.5),vec3(.495)))) return 1.;
  float k=0.,a=h21(gl_FragCoord.xy)*6.28; mat2 r=mat2(cos(a),sin(a),-sin(a),cos(a)); for(int i=0;i<6;i++){float t=float(i)*2.4; k+=texture(uShadow,vec3(q.xy+r*vec2(cos(t),sin(t))*(.0003+.00026*float(i)),q.z-.0011));} return k/6.;
}
#define SKINFACE 11
void main(){
  if(uPass==1&&W.y<0.02) discard; int M0=M,m=M==SKINFACE?1:M;
  vec3 v=normalize(uCam-W),n=dot(N,N)>1e-8?normalize(N):vec3(0,1,0); bool room=m==5||m==6; bool back=!room&&(gl_FrontFacing==(uPass==1)); if(back) n=-n;
  float cd=length(uCam-W),near=1.-smoothstep(3.5,10.,cd); vec3 alb=pow(C.rgb,vec3(2.2)); if(M0==SKINFACE){vec4 p=vec4(O,1.); vec2 u=vec2(dot(uFu,p),dot(uFv,p)); alb=mix(alb,pow(texture(uFace,u).rgb,vec3(2.2)),clamp(Fw,0.,1.))*.80;} float R=.8,F0=.04,met=0.; vec3 em=vec3(0);
  if(uBurn>0.){float b=n3(O*vec3(16.,13.,16.)); if(b<uBurn) discard; em+=vec3(3.,.9,.2)*smoothstep(uBurn+.05,uBurn,b);}
  // surface detail: small bumps in model space, so they stick to moving bodies
  if(uDyn==0&&near>.01&&!room&&m!=3&&m!=8){float s=m==0?95.:m==2?46.:m==10?120.:m==7?150.:m==1?170.:70.; vec3 q=O*s; if(m==10||m==7) q.y*=.22; float a=m==0?.20:m==2?.13:m==10?.75:m==7?.5:m==1?.055:.22; float b=n3(q); vec3 g=vec3(n3(q+vec3(.35,0,0))-b,n3(q+vec3(0,.35,0))-b,n3(q+vec3(0,0,.35))-b); n=normalize(n-(g-n*dot(g,n))*a*near*3.); alb*=1.+(b-.5)*(m==10?1.5:m==7?.9:m==2?.5:.4)*near; }
  if(m==0){R=.92; if(back) alb=K==1?uLin:alb*.25; }
  if(m==1){R=.52;} if(m==2){met=1.;R=.36+.30*n3(O*23.);} if(m==9)R=.55; if(m==10)R=1.; if(m==7)R=.62; if(m==4)R=.60; if(m==8){R=.08;F0=.10;alb=vec3(.004,.007,.007);}
  if(!room){vec3 dx=dFdx(n),dy=dFdy(n); R=min(1.,sqrt(sqrt(R*R*R*R+min(.35,2.*(dot(dx,dx)+dot(dy,dy))))));}
  float nv=clamp(dot(n,v),.001,1.),nl=dot(n,uSun),sh=uPass==1?1.:shadow(n);
  if(m==6){ vec3 q=W; vec3 an=abs(n); vec2 t=an.y>.6?q.xz:(an.x>an.z?q.zy:q.xy); float big=vn(t*.55)*.6+vn(t*2.3)*.4,fine=vn(t*9.)*.6+vn(t*27.)*.4; float e=.02; vec2 g=vec2(vn((t+vec2(e,0))*9.)-vn(t*9.),vn((t+vec2(0,e))*9.)-vn(t*9.))/e*.014*near; vec3 tx=an.y>.6?vec3(1,0,0):(an.x>an.z?vec3(0,0,1):vec3(1,0,0)),ty=an.y>.6?vec3(0,0,1):vec3(0,1,0); n=normalize(n-tx*g.x-ty*g.y); alb*=.52+.62*big+.34*(fine-.5); vec2 tw=t+(vec2(vn(t*5.),vn(t*5.+9.))-.5)*.5; float cr=smoothstep(.022,.0,abs(vn(tw*vec2(1.7,.55)+7.)-.5))*smoothstep(.62,.80,vn(t*.5+2.)); alb*=1.-.6*cr; alb=mix(alb,vec3(.030,.042,.022),smoothstep(.55,.85,vn(t*.42+3.))*smoothstep(.1,.8,n.y)*.55); R=.86; nl=dot(n,uSun); }
  float kn=0.;
  if(m==5){ vec2 p=W.xz,cell=p/2.5+vec2(.5*mod(floor(p.y/2.5),2.),0.),fr=abs(fract(cell)-.5); float hh=h21(floor(cell)); vec2 q2=fract(cell)*2.5; float wob=(vn(p*3.)-.5)*.02; float seam=smoothstep(.480,.494,max(fr.x,fr.y)+wob*.6); float big=vn(p*.35)*.55+vn(p*1.7)*.45,fine=vn(p*7.)*.6+vn(p*23.)*.4; alb=mix(vec3(.040,.043,.043),vec3(.090,.090,.083),hh*.55+big*.45)*(.75+.5*fine); float crk=0.; alb*=(1.-.72*seam)*(1.-.55*crk); alb=mix(alb,vec3(.026,.036,.018),smoothstep(.60,.85,vn(p*.23+5.))*(.25+.75*seam)*.8);
    float r=length(p),a=atan(p.y,p.x); for(int q=0;q<2;q++){ float R0=q==0?7.2:17.5,A=q==0?.66:.52,F=q==0?9.:22.,w=q==0?.19:.15; if(abs(r-R0)>A+w+.7) continue; float s=sin(F*a),cs=cos(F*a),sl=sqrt(1.+pow(A*F*cs/max(r,.1),2.)),d1=abs(r-R0-A*s)/sl,d2=abs(r-R0+A*s)/sl,aa=.012+cd*.0012; float e1=smoothstep(aa*2.,0.,abs(d1-w)-.018),e2=smoothstep(aa*2.,0.,abs(d2-w)-.018); if(cs>0.) e2*=smoothstep(w-.02,w+.03,d1); else e1*=smoothstep(w-.02,w+.03,d2); kn=max(kn,max(e1,e2)); kn=max(kn,smoothstep(aa*2.,0.,abs(abs(r-R0)-A-.55)-.02)); } kn*=(1.-seam)*smoothstep(.25,.6,vn(p*1.1+20.)+.25); alb=mix(alb,vec3(.42,.27,.10),kn*.85); met=kn*.8; R=mix(.52+.4*fine,.34,kn); float wet=smoothstep(.52,.75,vn(p*.16+11.)); R=mix(R,.12,wet*(1.-seam)); F0=mix(.04,.05,wet); alb*=1.-.45*wet; n=normalize(n+vec3(vn(p*11.)-.5,0.,vn(p*11.+5.)-.5)*.10*(1.-wet)*near); nl=dot(n,uSun); nv=clamp(dot(n,v),.001,1.); }
  float wrap=m==1?.22:m==10||m==7?.30:m==0?.08:0.; float dl=clamp((nl+wrap)/(1.+wrap),0.,1.)*sh; vec3 sun=vec3(1.75,1.42,1.05);
  vec3 amb=uAmb*mix(.30,1.05,n.y*.5+.5); vec3 dif=amb+sun*dl; vec3 spc=vec3(0); vec3 f0=mix(vec3(F0),alb,met); float a2=R*R*R*R;
  { vec3 h=normalize(uSun+v); float nh=max(dot(n,h),0.),d=nh*nh*(a2-1.)+1.; spc+=sun*sh*max(nl,0.)*min(a2/(3.14*d*d),6.)*.25; }
  for(int i=0;i<8;i++){ if(uL[i].w<=.002) continue; vec3 d=uL[i].xyz-W; float r2=dot(d,d); vec3 l=d*inversesqrt(r2+1e-4); float at=uL[i].w/(1.+r2*.42),k=clamp((dot(n,l)+.25+wrap)/(1.25+wrap),0.,1.); dif+=uLC[i]*at*k; vec3 h=normalize(l+v); float nh=max(dot(n,h),0.),q=nh*nh*(a2-1.)+1.; spc+=uLC[i]*at*max(dot(n,l),0.)*min(a2/(3.14*q*q),5.)*.25; }
  vec3 r=reflect(-v,n); vec3 env=mix(uFog*1.6,uAmb*2.1,smoothstep(-.2,.7,r.y))+vec3(.35,.24,.12)*smoothstep(.12,.0,abs(r.y-.10))*.5; float fre=room?pow(1.-nv,5.):.22*pow(1.-nv,5.);
  vec3 c=alb*dif*(1.-met)+spc*mix(f0,vec3(1),fre*.5)*(met>.5?2.2:1.); c+=env*(f0+(max(vec3(1.-R),f0)-f0)*fre)*(met>.0?mix(.35,1.1,1.-R):1.-R)*(room?.35:1.);
  if(m==1){ c+=alb*vec3(.30,.06,.02)*smoothstep(-.3,.1,nl)*(1.-smoothstep(.1,.5,nl))*sh; }
  if(m==0||m==10){ c+=alb*uAmb*pow(1.-nv,3.)*(m==10?1.6:.45); }
  if(m==7){ vec3 t=normalize(vec3(0,-.25,-1)); float th=dot(t,normalize(uSun+v)); c+=alb*sun*sh*pow(max(1.-th*th,0.),24.)*.55; }
  if(m==4){ float k=n3(O*vec3(9.,7.,9.)); c*=mix(.62,1.08,smoothstep(.3,.62,k)); }
  if(m==3) em+=alb*2.6*uGlow;
  if(m==5){ vec2 uv=gl_FragCoord.xy/uRes; float wet=smoothstep(.52,.75,vn(W.xz*.16+11.)); if(uReflOn>.5){ vec2 q=uv+(vec2(vn(W.xz*6.),vn(W.xz*6.+9.))-.5)*mix(.030,.006,wet); float b=mix(.006,.0012,wet); vec3 rf=(texture(uRefl,q).rgb*2.+texture(uRefl,q+vec2(b,b)).rgb+texture(uRefl,q-vec2(b,b)).rgb+texture(uRefl,q+vec2(b,-b)).rgb+texture(uRefl,q+vec2(-b,b)).rgb)/6.; c+=rf*mix(.035,.30,wet)*(.35+.65*pow(1.-nv,3.))+rf*kn*.12; }
    vec2 p=W.xz; float dw=length(p-uWave.xy)-uWave.z; em+=vec3(.55,.75,.62)*uWave.w*exp(-dw*dw*4.)*.55; float bf=smoothstep(1.4,0.,abs(uAsm-1.6-length(p)*.045)); em+=vec3(.55,.38,.16)*bf*.5*step(uAsm,6.); }
  if(m==7) c=min(c,alb*3.2+.012); if(m==8) c=mix(vec3(.004,.009,.008),vec3(.020,.034,.031),smoothstep(1.700,1.790,O.y)); if(!room){ if(back&&M!=3) c=min(c*.35,vec3(.014,.015,.017)); else c+=uRim*pow(1.-nv,3.)*(m==8?0.:m==7?.03:m==0?.07:.14); float pk=max(c.r,max(c.g,c.b)),lim=m==2?.95:m==1?.80:m==8?.10:.55; if(pk>lim) c*=(lim+(pk-lim)/(1.+(pk-lim)*6.))/pk; } c+=em; // no highlight on a body can blow out to white
  float ht=clamp(W.y/40.,0.,1.); vec3 fog=uFog*mix(1.,1.9,ht); float den=1.-exp(-pow(cd*.0098,1.6)); den=max(den,smoothstep(-1.5,-13.,W.y)*.97); c=mix(c,W.y<-1.5?uFog*.35:fog,den*.94);
  if(any(isnan(c))||any(isinf(c))) c=uFog; // an invalid pixel must never reach the bloom
  o=vec4(clamp(c,0.,24.),1);
})";
// ---- sky: stars and aurora ----
static const char* VS_FULL = HDR "out vec2 U; void main(){vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2);U=p;gl_Position=vec4(p*2.-1.,.99999,1);}";
static const char* FS_SKY = HDR R"(
in vec2 U; out vec4 o; uniform vec3 uX,uY,uZ,uFog,uAu,uAv; uniform float uT,uMir;
float h21(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
float vn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h21(i),h21(i+vec2(1,0)),f.x),mix(h21(i+vec2(0,1)),h21(i+vec2(1,1)),f.x),f.y);}
void main(){
  vec2 q=U*2.-1.; vec3 d=normalize(uZ+uX*q.x+uY*q.y); d.y*=uMir; float y=d.y;
  vec3 c=mix(uFog,uFog*vec3(.3,.26,.45),smoothstep(-.05,.6,y));
  if(y>.02){ vec2 p=d.xz/(y+.22);
    for(int i=0;i<3;i++){ float f=float(i),w=vn(p*1.1+vec2(uT*.03+f*4.,f*7.))*2.4; float b=abs(p.x*.7+w-1.7-f*1.1+p.y*.25);
      float ray=.55+.45*vn(vec2(p.y*9.+w*5.,uT*.25+f)); float k=exp(-b*5.)*ray*smoothstep(.02,.3,y);
      c+=mix(uAu,uAv,clamp(f*.35+y*.4-.15,0.,1.))*k*.26; }
    vec2 s=d.xz/(y+.6)*70.; float st=h21(floor(s)); c+=smoothstep(.988,1.,st)*smoothstep(.5,.0,length(fract(s)-.5))*.7*y; }
  if(any(isnan(c))||any(isinf(c))) c=uFog; // an invalid pixel must never reach the bloom
  o=vec4(clamp(c,0.,24.),1);
})";
// ---- effects: sparks, trails, rings, beams, bars ----
static const char* VS_FX = HDR "layout(location=0) in vec3 aP;layout(location=1) in vec3 aU;layout(location=2) in vec4 aC;uniform mat4 uVP;out vec3 U;out vec4 C;void main(){U=aU;C=aC;gl_Position=uVP*vec4(aP,1);}";
static const char* FS_FX = HDR R"(in vec3 U;in vec4 C;out vec4 o;void main(){vec2 p=clamp(U.xy,-1.,1.);float k=1.;int t=int(U.z+.5);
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
static const char* FS_POST = HDR R"(in vec2 U;out vec4 o;uniform sampler2D uA,uBl;uniform float uT,uHurt,uSlow,uPunch,uFade;
float h(vec2 p){return fract(sin(dot(p,vec2(12.98,78.23)))*43758.5);}
void main(){vec2 d=U-.5;float r=dot(d,d);vec2 ca=d*(r*.004+uPunch*.010*r*4.+uSlow*.006*r*4.);
  vec3 c=vec3(texture(uA,U-ca).r,texture(uA,U).g,texture(uA,U+ca).b);c+=texture(uBl,U).rgb*.26;
  c*=1.22; float l=dot(c,vec3(.3,.6,.1)); c=mix(c,mix(vec3(l)*vec3(.62,.80,.80),c,.50)*.92,uSlow);
  c=(c*(2.51*c+.03))/(c*(2.43*c+.59)+.14); c=pow(clamp(c,0.,1.),vec3(1./2.2)); float lm=dot(c,vec3(.3,.6,.1)); c=mix(vec3(lm),c,.86); c=mix(c,c*c*(3.-2.*c),.22);
  c*=1.-r*(.75+uSlow*.5); c=mix(c,vec3(.75,.05,.03),clamp(uHurt*smoothstep(.12,.55,r),0.,.8));
  c+=(h(U*917.+fract(uT))-.5)*.022; o=vec4(c*uFade,1);})";
