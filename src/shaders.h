#pragma once
#define HDR "#version 300 es\nprecision highp float;precision highp int;precision highp sampler2DShadow;\n"
// ---- shared by every mesh: skinned characters, the hall, shards ----
static const char* VS_MESH = HDR R"(
layout(location=0) in vec3 aP; layout(location=1) in vec3 aN; layout(location=2) in vec4 aC; layout(location=3) in vec4 aB;
uniform vec4 uB[51]; uniform mat4 uVP; uniform float uOut; uniform int uMode; uniform float uAsm; uniform vec3 uCam;
out vec3 W,N,O; out vec4 C; flat out int M;
void main(){
  vec3 p=aP,n=aN; O=aP; C=aC; M=int(aB.w+.5);
  if(uMode==0){
    int a=int(aB.x)*3,b=int(aB.y)*3; float w=aB.z/255.;
    vec4 r0=mix(uB[a],uB[b],w),r1=mix(uB[a+1],uB[b+1],w),r2=mix(uB[a+2],uB[b+2],w);
    vec4 q=vec4(aP,1); p=vec3(dot(r0,q),dot(r1,q),dot(r2,q));
    n=normalize(vec3(dot(r0.xyz,aN),dot(r1.xyz,aN),dot(r2.xyz,aN)));
  }else if(uMode==1){
    float k=clamp((uAsm-aB.z/255.*2.6)/1.1,0.,1.); float e=1.-pow(1.-k,4.);
    p.y+=(1.-e)*(aB.y>0.5?26.:-16.); if(k<=0.) p=vec3(0,-9999,0);
  }
  if(uOut>0.) p+=n*uOut*clamp(length(uCam-p)*.18,.26,3.);
  W=p; N=n; gl_Position=uVP*vec4(p,1);
})";
static const char* FS_DEPTH = HDR "void main(){}";
static const char* FS_INK = HDR "out vec4 o; void main(){o=vec4(.004,.012,.012,1);}";
static const char* FS_MESH = HDR R"(
in vec3 W,N,O; in vec4 C; flat in int M; layout(location=0) out vec4 o;
uniform vec3 uCam,uSun,uRim,uGlow,uFog,uAmb; uniform mat4 uSVP; uniform sampler2DShadow uShadow; uniform sampler2D uRefl;
uniform vec2 uRes; uniform float uT,uFlash,uReflOn,uAsm,uSlow; uniform int uPass; uniform vec4 uL[4]; uniform vec3 uLC[4]; uniform vec4 uWave;
float h21(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
float vn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h21(i),h21(i+vec2(1,0)),f.x),mix(h21(i+vec2(0,1)),h21(i+vec2(1,1)),f.x),f.y);}
float shadow(vec3 n){
  vec4 s=uSVP*vec4(W+n*.03,1); vec3 q=s.xyz*.5+.5; if(any(greaterThan(abs(q-.5),vec3(.495)))) return 1.;
  float k=0.; for(int i=0;i<4;i++) k+=texture(uShadow,vec3(q.xy+(vec2(i&1,i>>1)-.5)*.0011,q.z-.0009)); return k*.25;
}
float crack(vec2 p){ // cell borders, used for the porcelain masks
  vec2 i=floor(p); float a=9.,b=9.;
  for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++){vec2 g=i+vec2(x,y);vec2 c=g+vec2(h21(g),h21(g+7.));float d=length(p-c);if(d<a){b=a;a=d;}else b=min(b,d);}
  return smoothstep(.055,.012,b-a);
}
void main(){
  if(uPass==1 && W.y<0.02) discard;
  vec3 n=normalize(N),v=normalize(uCam-W); float nv=max(dot(n,v),0.),nl=dot(n,uSun);
  vec3 alb=pow(C.rgb,vec3(2.2)),gold=vec3(1.,.62,.16),jade=vec3(.05,.75,.5);
  float sh=uPass==1?1.:shadow(n); bool room=M==5||M==6;
  float cl=smoothstep(-.12,.16,nl)*.55+smoothstep(.3,.55,nl)*.45; float dl=room?max(nl,0.)*sh:smoothstep(-.02,.06,nl)*sh*(.62+.38*smoothstep(.35,.45,nl));
  vec3 amb=uAmb*mix(.34,1.,n.y*.5+.5);
  vec3 lit=amb+vec3(1.22,1.05,.82)*dl;
  // braziers repeat every 9 m down both sides, so one lookup covers them all
  float bz=clamp(round(W.z/9.),-3.,3.)*9.; vec3 bp=vec3(sign(W.x)*18.6,1.6,bz)-W; float bd=dot(bp,bp);
  float fl=.85+.15*sin(uT*9.+bz*3.)*sin(uT*5.3+bz); lit+=gold*2.3*fl*max(dot(n,normalize(bp))*.6+.4,0.)/(1.+bd*.32);
  for(int i=0;i<4;i++){vec3 d=uL[i].xyz-W;float r=dot(d,d);lit+=uLC[i]*.62*max(dot(n,normalize(d))*.6+.4,0.)*uL[i].w/(1.+r*.7);}
  vec3 h=normalize(uSun+v); float sp=max(dot(n,h),0.); vec3 c=alb*lit,em=vec3(0);
  if(M==0) c+=pow(sp,18.)*.022*dl;
  if(M==1){float w=smoothstep(-.25,.10,nl)*(1.-smoothstep(.10,.45,nl));c=alb*(min(lit,vec3(1.75))*vec3(1.,.95,.91)+.04)+alb*vec3(.34,.07,.02)*w*sh;c+=(pow(sp,26.)*.05+smoothstep(.965,.98,sp)*.04)*dl;}
  if(M==9){float s=smoothstep(.93,.97,sp)*.12*sh+smoothstep(.55,.75,reflect(-v,n).y)*.05;c+=s*vec3(.8,1.,.95);}
  if(M==2){vec3 r=reflect(-v,n);float s=smoothstep(-.1,.7,r.y)*.75+smoothstep(.96,.98,sp)*2.*sh+smoothstep(.25,.3,abs(r.x+r.y*.4))*.18;c=alb*(min(lit,vec3(1.8))*.4+s*.95);}
  if(M==3) em=alb*3.2*uGlow;
  if(M==7) c+=alb*pow(max(1.-abs(dot(n,normalize(vec3(0,1,.35)))-.55)*3.5,0.),3.)*1.5;
  if(M==8){vec3 r=reflect(-v,n);float g=smoothstep(1.782,1.826,O.y),q=O.x*.9+O.y+r.x*.05;c=vec3(.003,.012,.011);em=jade*(.005+.030*pow(1.-g,2.))+gold*.010*g+pow(1.-nv,4.)*vec3(.05,.12,.10)+vec3(.55,.8,.7)*.12*(smoothstep(.0045,.0035,abs(q-1.842))+smoothstep(.002,.0012,abs(q-1.8515)));}
  if(M==4){float k=crack(O.xy*vec2(13.,11.)+3.);c=alb*(min(lit,vec3(1.6))*.55+.07)+smoothstep(.95,.98,sp)*.25*dl;em=uGlow*vec3(1.,.30,.14)*k*1.1;c*=1.-k;}
  if(M==6){
    float g=vn(W.xz*1.7+W.y*1.3)*.5+vn(W.zy*vec2(6.,.9)+W.x)*.5; c*=.55+.8*g;
    c+=alb*pow(1.-nv,4.)*vec3(.3,.9,.75)*.8;
  }
  if(M==5){
    vec2 p=W.xz,cell=p/2.5,g=abs(fract(cell)-.5); float hh=h21(floor(cell)); float seam=smoothstep(.482,.496,max(g.x,g.y));
    float rough=vn(p*2.3)*.6+vn(p*9.)*.4; vec3 base=mix(vec3(.007,.014,.016),vec3(.015,.028,.029),hh*.6+rough*.4);
    float r=length(p),a=atan(p.y,p.x),kn=0.,fill=0.;
    for(int q=0;q<2;q++){ // interlaced ring inlay
      float R=q==0?6.2:15.2,A=q==0?.62:.5,F=q==0?9.:22.,w=q==0?.20:.15; float s=sin(F*a),cs=cos(F*a),sl=sqrt(1.+pow(A*F*cs/max(r,.1),2.));
      float d1=abs(r-R-A*s)/sl,d2=abs(r-R+A*s)/sl,aa=.012+length(uCam-W)*.0012;
      float e1=smoothstep(aa*2.,0.,abs(d1-w)-.012),e2=smoothstep(aa*2.,0.,abs(d2-w)-.012);
      if(cs>0.) e2*=smoothstep(w-.02,w+.03,d1); else e1*=smoothstep(w-.02,w+.03,d2);
      float bandOn=step(abs(r-R),A+w+.7); e1*=bandOn; e2*=bandOn; kn+=max(e1,e2); fill+=bandOn*smoothstep(w,w-.03,min(d1,d2)); kn+=smoothstep(aa*2.,0.,abs(abs(r-R)-A-.55)-.015)*.8;
    }
    kn*=step(.001,1.-seam)*(1.-.55*smoothstep(12.,34.,length(uCam-W))); c=base*lit*(1.-seam*.7)+fill*vec3(.020,.012,.003)*lit;
    vec2 uv=gl_FragCoord.xy/uRes; vec2 jt=(vec2(vn(p*5.),vn(p*5.+9.))-.5)*.012;
    float fr=.10+.75*pow(1.-nv,3.); vec3 rf=vec3(.012,.035,.034);
    if(uReflOn>.5){vec2 q=vec2(uv.x,uv.y)+jt; float bl=.0018+.004*rough; rf=(texture(uRefl,q).rgb*2.+texture(uRefl,q+vec2(bl,bl)).rgb+texture(uRefl,q-vec2(bl,bl)).rgb+texture(uRefl,q+vec2(bl,-bl)).rgb+texture(uRefl,q+vec2(-bl,bl)).rgb)/6.;}
    c+=rf*fr*(1.-seam)*(1.-rough*.35); em+=gold*kn*(.32+.25*sin(uT*.7+a*2.))*1.3; c+=gold*kn*.08*dl;
    float rim=smoothstep(.06,.0,min(abs(abs(p.x)-18.),0.+1e3)); em+=jade*rim*.35;
    float dw=length(p-uWave.xy)-uWave.z; em+=mix(jade,gold,.35)*uWave.w*(exp(-dw*dw*5.)*2.2+exp(-abs(dw)*1.6)*step(dw,0.)*(.3+seam*3.));
    float bf=smoothstep(1.1,0.,abs(uAsm-1.6-r*.07)); em+=jade*bf*(seam*2.+.12)*step(uAsm,5.);
  }
  if(!room){float rm=smoothstep(.62,.86,pow(1.-nv,1.15))*smoothstep(-.35,.55,n.y*.7+abs(n.x)*.45);c+=uRim*rm*(M==8?.1:M==1?.35:M==2?.4:M==7?.10:.62);}
  c+=em; c=mix(c,vec3(1.25,.95,.7),uFlash*.6);
  float dist=length(uCam-W); vec3 fog=uFog*mix(1.,1.7,clamp(W.y/24.,0.,1.));
  c=mix(c,fog,(1.-exp(-pow(dist*.0145,1.7)))*.92);
  o=vec4(c,1);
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
      c+=mix(uAu,uAv,clamp(f*.35+y*.4-.15,0.,1.))*k*.55; }
    vec2 s=d.xz/(y+.6)*70.; float st=h21(floor(s)); c+=smoothstep(.988,1.,st)*smoothstep(.5,.0,length(fract(s)-.5))*.7*y; }
  o=vec4(c,1);
})";
// ---- effects: sparks, trails, rings, beams, bars ----
static const char* VS_FX = HDR "layout(location=0) in vec3 aP;layout(location=1) in vec3 aU;layout(location=2) in vec4 aC;uniform mat4 uVP;out vec3 U;out vec4 C;void main(){U=aU;C=aC;gl_Position=uVP*vec4(aP,1);}";
static const char* FS_FX = HDR R"(in vec3 U;in vec4 C;out vec4 o;void main(){vec2 p=U.xy;float k=1.;int t=int(U.z+.5);
  if(t==0){float d=1.-min(length(p),1.);k=d*d*(1.+2.*d*d);}
  else if(t==1){float d=1.-abs(p.y);k=smoothstep(0.,.7,d)*(1.-abs(p.x)*abs(p.x));}
  else if(t==2){float r=length(p);k=smoothstep(.12,0.,abs(r-.86))+smoothstep(.55,.86,r)*step(r,.86)*.35;}
  else if(t==3){k=pow(1.-abs(p.x),2.)*(p.y*.5+.5);}
  else if(t==5){k=smoothstep(0.,.25,1.-abs(p.y))*.55+pow(max(p.y,0.),6.)*1.2;}
  o=C*k;})";
static const char* FS_DOWN = HDR R"(in vec2 U;out vec4 o;uniform sampler2D uA;uniform vec2 uPx;uniform float uFirst;
void main(){vec3 c=texture(uA,U).rgb*4.;c+=texture(uA,U+uPx).rgb+texture(uA,U-uPx).rgb+texture(uA,U+vec2(uPx.x,-uPx.y)).rgb+texture(uA,U-vec2(uPx.x,-uPx.y)).rgb;c/=8.;
if(uFirst>.5){c=min(c,vec3(12));float b=max(c.r,max(c.g,c.b));c*=smoothstep(.75,1.5,b);}o=vec4(c,1);})";
static const char* FS_UP = HDR R"(in vec2 U;out vec4 o;uniform sampler2D uA;uniform vec2 uPx;
void main(){vec3 c=vec3(0);for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++)c+=texture(uA,U+vec2(x,y)*uPx).rgb*float((2-abs(x))*(2-abs(y)));o=vec4(c/16.,1);})";
static const char* FS_POST = HDR R"(in vec2 U;out vec4 o;uniform sampler2D uA,uBl;uniform float uT,uHurt,uSlow,uPunch,uFade;
float h(vec2 p){return fract(sin(dot(p,vec2(12.98,78.23)))*43758.5);}
void main(){vec2 d=U-.5;float r=dot(d,d);vec2 ca=d*(r*.010+uPunch*.018*r*4.+uSlow*.012*r*4.);
  vec3 c=vec3(texture(uA,U-ca).r,texture(uA,U).g,texture(uA,U+ca).b);c+=texture(uBl,U).rgb*.40;
  c*=1.12; float l=dot(c,vec3(.3,.6,.1)); c=mix(c,mix(vec3(l)*vec3(.55,1.05,.95),c,.45),uSlow);
  c=(c*(2.51*c+.03))/(c*(2.43*c+.59)+.14); c=pow(clamp(c,0.,1.),vec3(1./2.2));
  c*=1.-r*(.75+uSlow*.5); c=mix(c,vec3(.75,.05,.03),clamp(uHurt*smoothstep(.12,.55,r),0.,.8));
  c+=(h(U*917.+fract(uT))-.5)*.022; o=vec4(c*uFade,1);})";
