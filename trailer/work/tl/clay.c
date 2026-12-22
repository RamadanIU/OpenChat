// Пластилин: трассировка полей расстояний (SDF). Собственный рендер трейлера.
// gcc -O3 -march=native -ffast-math -shared -fPIC -o clay.so clay.c -lm
#include <math.h>
#include <stdlib.h>
#include <string.h>
typedef struct {float x,y,z;} V;
static inline V v(float x,float y,float z){V r={x,y,z};return r;}
static inline V add(V a,V b){return v(a.x+b.x,a.y+b.y,a.z+b.z);}
static inline V sub(V a,V b){return v(a.x-b.x,a.y-b.y,a.z-b.z);}
static inline V mul(V a,float k){return v(a.x*k,a.y*k,a.z*k);}
static inline V mulv(V a,V b){return v(a.x*b.x,a.y*b.y,a.z*b.z);}
static inline float dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
static inline float len(V a){return sqrtf(dot(a,a));}
static inline V norm(V a){return mul(a,1.f/(len(a)+1e-9f));}
static inline V cross(V a,V b){return v(a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x);}
static inline float mx(float a,float b){return a>b?a:b;}
static inline float mn(float a,float b){return a<b?a:b;}
static inline float cl(float x,float a,float b){return x<a?a:x>b?b:x;}
static inline float mixf(float a,float b,float k){return a+(b-a)*k;}
static inline float sst(float a,float b,float x){x=cl((x-a)/(b-a),0,1);return x*x*(3-2*x);}
// prim: 48 float
// 0 type,1 group,2 k,3 op(0 add,1 carve),4..6 color,7 rough,8 spec,9 bump,10.. p[16], 26..34 R(3x3, world->local rows), 35..37 bound c, 38 bound r, 39 glow
#define NP 48
typedef struct {const float*P;int n;const float*tex;int tw,th;float seed;int*st,*cnt,*lst;float*cd;} S;
#define GX 42
#define GY 20
#define GZ 40
#define CS .4f
#define OX -8.4f
#define OY -1.2f
#define OZ -9.2f

static inline unsigned hs(int x,int y,int z){unsigned h=(unsigned)x*374761393u+(unsigned)y*668265263u+(unsigned)z*2147483647u;h=(h^(h>>13))*1274126177u;return h^(h>>16);}
static inline float hf(int x,int y,int z){return (hs(x,y,z)&0xffff)/65535.f;}
static float noise(V p){int i=(int)floorf(p.x),j=(int)floorf(p.y),k=(int)floorf(p.z);float x=p.x-i,y=p.y-j,z=p.z-k;x=x*x*(3-2*x);y=y*y*(3-2*y);z=z*z*(3-2*z);
 float a=mixf(mixf(hf(i,j,k),hf(i+1,j,k),x),mixf(hf(i,j+1,k),hf(i+1,j+1,k),x),y),b=mixf(mixf(hf(i,j,k+1),hf(i+1,j,k+1),x),mixf(hf(i,j+1,k+1),hf(i+1,j+1,k+1),x),y);return mixf(a,b,z);}

static inline V loc(const float*q,V p){const float*c=q+10,*R=q+26;V d=v(p.x-c[0],p.y-c[1],p.z-c[2]);return v(R[0]*d.x+R[1]*d.y+R[2]*d.z,R[3]*d.x+R[4]*d.y+R[5]*d.z,R[6]*d.x+R[7]*d.y+R[8]*d.z);}
static float prim(const S*s,const float*q,V p){
 const float*a=q+10;
 switch((int)q[0]){
 case 0:return len(sub(p,v(a[0],a[1],a[2])))-a[3];
 case 1:{V l=loc(q,p);V r=v(a[3],a[4],a[5]);float k0=len(v(l.x/r.x,l.y/r.y,l.z/r.z)),k1=len(v(l.x/(r.x*r.x),l.y/(r.y*r.y),l.z/(r.z*r.z)));return k0*(k0-1.f)/(k1+1e-6f);}
 case 2:{V A=v(a[0],a[1],a[2]),B=v(a[3],a[4],a[5]);V pa=sub(p,A),ba=sub(B,A);float h=cl(dot(pa,ba)/(dot(ba,ba)+1e-9f),0,1);return len(sub(pa,mul(ba,h)))-mixf(a[6],a[7],h);}
 case 3:{V l=loc(q,p);float qx=sqrtf(l.x*l.x+l.y*l.y)-a[3];return sqrtf(qx*qx+l.z*l.z)-a[4];}
 case 4:{V l=loc(q,p);float r=a[6];V d=v(fabsf(l.x)-a[3]+r,fabsf(l.y)-a[4]+r,fabsf(l.z)-a[5]+r);return len(v(mx(d.x,0),mx(d.y,0),mx(d.z,0)))+mn(mx(d.x,mx(d.y,d.z)),0)-r;}
 case 5:{V A=v(a[0],a[1],a[2]),B=v(a[3],a[4],a[5]),C=v(a[6],a[7],a[8]);V ba=sub(B,A),pa=sub(p,A),cb=sub(C,B),pb=sub(p,B),ac=sub(A,C),pc=sub(p,C);V n=cross(ba,ac);
   float sg=(dot(cross(ba,n),pa)>0?1:-1)+(dot(cross(cb,n),pb)>0?1:-1)+(dot(cross(ac,n),pc)>0?1:-1);float d;
   if(sg<2){V e1=sub(mul(ba,cl(dot(ba,pa)/dot(ba,ba),0,1)),pa),e2=sub(mul(cb,cl(dot(cb,pb)/dot(cb,cb),0,1)),pb),e3=sub(mul(ac,cl(dot(ac,pc)/dot(ac,ac),0,1)),pc);d=mn(dot(e1,e1),mn(dot(e2,e2),dot(e3,e3)));}
   else{float t=dot(n,pa);d=t*t/dot(n,n);}return sqrtf(d)-a[9];}
 case 6:return dot(p,v(a[0],a[1],a[2]))-a[3];
 case 7:{V l=loc(q,p);// выдавленная буква: a3 масштаб(мир/пиксель), a4,a5 центр в атласе, a6,a7 полуразмеры в пикселях, a8 полутолщина, a9 скругление
   float sc=a[3];float u=l.x/sc,w=-l.y/sc;float ox=mx(fabsf(u)-a[6],0),oy=mx(fabsf(w)-a[7],0);float cu=cl(u,-a[6],a[6])+a[4],cv=cl(w,-a[7],a[7])+a[5];
   int i=(int)cu,j=(int)cv;i=i<0?0:i>s->tw-2?s->tw-2:i;j=j<0?0:j>s->th-2?s->th-2:j;float fx=cu-i,fy=cv-j;const float*t=s->tex+j*s->tw+i;
   float d2=(mixf(mixf(t[0],t[1],fx),mixf(t[s->tw],t[s->tw+1],fx),fy)+sqrtf(ox*ox+oy*oy))*sc;float r=a[9];float dx=d2+r,dz=fabsf(l.z)-a[8]+r;return mn(mx(dx,dz),0)+sqrtf(mx(dx,0)*mx(dx,0)+mx(dz,0)*mx(dz,0))-r;}
 }return 1e9f;}

static float map0(const S*s,const int*L,int nl,V p,int*id){
 float best=1e9f;int bi=-1;int g=-1;float d=1e9f;int di=-1;
 for(int ii=0;ii<=nl;ii++){
  const float*q=ii<nl?s->P+L[ii]*NP:0;
  if(ii==nl||(int)q[1]!=g){if(d<best){best=d;bi=di;}d=1e9f;di=-1;if(ii==nl)break;g=(int)q[1];}
  if(q[38]>0){float b=len(sub(p,v(q[35],q[36],q[37])))-q[38];if(q[3]<.5f?(b>best+q[2]&&b>d+q[2]):(b>q[2]+.02f))continue;if(b>.6f&&q[3]<.5f){if(b<d){d=b;di=L[ii];}continue;}}
  float e=prim(s,q,p),k=q[2];
  if(q[3]>.5f){float h=mx(k-fabsf(-e-d),0)/(k+1e-6f);if(-e>d-1e-4f)di=L[ii];d=mx(d,-e)+h*h*k*.25f;}
  else{if(e<d)di=L[ii];if(k>0&&d<1e8f){float h=mx(k-fabsf(e-d),0)/k;d=mn(d,e)-h*h*k*.25f;}else d=mn(d,e);}
 }
 if(id)*id=bi;return best;}
static void build(S*s){int N=GX*GY*GZ;s->st=malloc(sizeof(int)*N);s->cnt=malloc(sizeof(int)*N);s->cd=malloc(sizeof(float)*N);int cap=N*24,m=0;s->lst=malloc(sizeof(int)*cap);float hd=CS*.8661f;
 for(int k=0;k<GZ;k++)for(int j=0;j<GY;j++)for(int i=0;i<GX;i++){int c=(k*GY+j)*GX+i;V o=v(OX+(i+.5f)*CS,OY+(j+.5f)*CS,OZ+(k+.5f)*CS);s->st[c]=m;float far=1e9f;
  for(int q=0;q<s->n;q++){const float*P=s->P+q*NP;if(P[38]<=0){if(m<cap-1)s->lst[m++]=q;else{cap*=2;s->lst=realloc(s->lst,sizeof(int)*cap);s->lst[m++]=q;}continue;}
   float d=len(sub(v(P[35],P[36],P[37]),o))-P[38]-hd;if(d<.30f+P[2]*.5f){if(m>=cap-1){cap*=2;s->lst=realloc(s->lst,sizeof(int)*cap);}s->lst[m++]=q;}else if(P[3]<.5f)far=mn(far,d);}
  s->cnt[c]=m-s->st[c];s->cd[c]=far;}}
static float map(const S*s,const int*L,int nl,V p,int*id){
 float x=(p.x-OX)/CS,y=(p.y-OY)/CS,z=(p.z-OZ)/CS;int i=(int)x,j=(int)y,k=(int)z;
 if(x<0||y<0||z<0||i>=GX||j>=GY||k>=GZ){float dx=mx(mx(OX-p.x,p.x-(OX+GX*CS)),0),dy=mx(mx(OY-p.y,p.y-(OY+GY*CS)),0),dz=mx(mx(OZ-p.z,p.z-(OZ+GZ*CS)),0);if(id)*id=-1;return sqrtf(dx*dx+dy*dy+dz*dz)+.05f;}
 int c=(k*GY+j)*GX+i;float d=map0(s,s->lst+s->st[c],s->cnt[c],p,id);return mn(d,s->cd[c]);}
static float dent(const S*s,V p){return (noise(add(mul(p,3.1f),v(s->seed,0,0)))-.5f)*.030f+(noise(add(mul(p,9.f),v(0,s->seed*1.7f,3)))-.5f)*.008f;}
static float mapd(const S*s,const int*L,int nl,V p,int*id){return map(s,L,nl,p,id)+dent(s,p);}
// отпечатки пальцев: только нормаль
static float fprint(V p,float seed){
 V c=mul(p,1.9f);int i=(int)floorf(c.x),j=(int)floorf(c.y),k=(int)floorf(c.z);float h=hf(i,j,k+(int)seed*0);if(h<.45f)return 0;
 V o=v(i+.5f+(hf(i,j+7,k)-.5f)*.5f,j+.5f+(hf(i+3,j,k)-.5f)*.5f,k+.5f);V d=sub(c,o);float el=1.35f;float r=sqrtf(d.x*d.x*el+d.y*d.y+d.z*d.z*.9f)+noise(mul(p,6.f))*.07f;
 float w=sst(.46f,.22f,r);return w*sinf(r*105.f)*.5f;}
static float smear(V p){return noise(v(p.x*2.2f,p.y*16.f,p.z*2.f))*.6f+noise(v(p.x*7.f,p.y*42.f,p.z*4.f))*.4f;}

static int hit(const S*s,const int*L,int nl,V ro,V rd,float t0,float t1,float*T,int*id){float t=t0;for(int i=0;i<150;i++){V p=add(ro,mul(rd,t));float d=map(s,L,nl,p,id);if(d<.07f)d+=dent(s,p);else d-=.012f;if(d<.0009f*t){*T=t;return 1;}t+=d*.82f;if(t>t1)break;}return 0;}
static float shadow(const S*s,const int*L,int nl,V ro,V rd,float k,float tm,float bias){float r=1,t=.03f;for(int i=0;i<40;i++){V p=add(ro,mul(rd,t));if(p.y>OY+GY*CS-.02f||p.x<OX+.02f||p.x>OX+GX*CS-.02f||p.z<OZ+.02f||p.z>OZ+GZ*CS-.02f)break;float d=map(s,L,nl,p,0)+bias;if(d<.0006f)return 0;r=mn(r,k*d/t);t+=cl(d,.02f,.5f);if(t>tm)break;}r=cl(r,0,1);return r*r*(3-2*r);}
typedef struct {V ro,f,r,u;float fl;V ld,lc,sky,gnd,bg0,bg1;float tmax,spill;} C;

static V shade(const S*s,const int*A,int na,const int*L,int nl,const C*c,V ro,V rd,float*alpha,float*depth,int*pid){
 float t;int id=-1;if(!hit(s,L,nl,ro,rd,.3f,c->tmax,&t,&id)||id<0){*alpha=0;*depth=c->tmax;*pid=-1;float k=cl(rd.y*1.6f+.35f,0,1);return v(mixf(c->bg0.x,c->bg1.x,k),mixf(c->bg0.y,c->bg1.y,k),mixf(c->bg0.z,c->bg1.z,k));}
 *alpha=1;*depth=t;*pid=id;V p=add(ro,mul(rd,t));const float*q=s->P+id*NP;V col=v(q[4],q[5],q[6]);
 float e=.004f;V n;{float d1=mapd(s,L,nl,v(p.x+e,p.y-e,p.z-e),0),d2=mapd(s,L,nl,v(p.x-e,p.y-e,p.z+e),0),d3=mapd(s,L,nl,v(p.x-e,p.y+e,p.z-e),0),d4=mapd(s,L,nl,v(p.x+e,p.y+e,p.z+e),0);n=norm(v(d1-d2-d3+d4,-d1-d2+d3+d4,-d1+d2-d3+d4));}
 float bm=q[9];V m=n;
 if(bm>0){float b=.006f;float s0=s->seed;
  #define BF(P) (fprint(P,s0)*.0011f+smear(P)*.0050f+noise(mul(P,55.f))*.0011f)
  float b0=BF(p);V gr=v((BF(v(p.x+b,p.y,p.z))-b0)/b,(BF(v(p.x,p.y+b,p.z))-b0)/b,(BF(v(p.x,p.y,p.z+b))-b0)/b);gr=sub(gr,mul(n,dot(gr,n)));m=norm(sub(n,mul(gr,bm)));}
 float mott=noise(mul(p,4.5f))*.6f+noise(mul(p,13.f))*.4f;col=mul(col,.93f+.14f*mott);
 float bias=-map(s,L,nl,p,0)+.004f;V o=add(p,mul(n,.012f));float nl0=dot(n,c->ld),sh=nl0>-.05f?shadow(s,A,na,o,c->ld,7.5f,9.f,bias)*sst(-.05f,.12f,nl0):0;
 float ao=0,w=1;for(int i=1;i<=5;i++){float h=.05f*i*i*.55f+.02f;ao+=mx(h-map(s,A,na,add(p,mul(n,h)),0)-bias,0)*w;w*=.68f;}ao=cl(1-1.55f*ao,0,1);
 float df=cl(dot(m,c->ld)*.82f+.18f,0,1)*sh;float wr=cl((nl0+.45f)/1.45f,0,1);
 V sat=v(powf(col.x,1.35f),powf(col.y,1.35f),powf(col.z,1.35f));// тёплая «плоть» пластилина в тени
 float hem=.5f+.5f*m.y;V amb=add(mul(c->sky,hem),mul(c->gnd,1-hem));
 V hv=norm(sub(c->ld,rd));float nh=cl(dot(m,hv),0,1),rg=q[7];float a2=rg*rg*rg*rg;float dn=nh*nh*(a2-1)+1;float D=a2/(3.1416f*dn*dn);float fr=powf(1-cl(dot(m,mul(rd,-1)),0,1),4.f);
 float sp=D*.22f*q[8]*sh*cl(dot(m,c->ld)*4,0,1);
 V r=v(0,0,0);r=add(r,mulv(mul(col,df*1.0f),c->lc));r=add(r,mulv(mul(sat,.20f*wr*(1-df)*(.35f+.65f*ao)),c->lc));r=add(r,mulv(mul(col,ao),amb));
 r=add(r,mul(c->lc,sp));r=add(r,mul(c->sky,fr*.38f*ao*q[8]));if(q[39]>0)r=add(r,mul(col,q[39]));
 return r;}
static inline float tm(float x){x=mx(x,0);x=x<.55f?x:.55f+.45f*(1-expf(-(x-.55f)/.45f));return powf(cl(x,0,1),1/2.2f);}
void render(const float*P,int n,const float*tex,int tw,int th,const float*cam,float seed,int W,int H,int x0,int y0,int x1,int y1,int aa,float*out){
 // cam: ro3, target3, fl, roll, ld3, lc3, sky3, gnd3, bg0 3, bg1 3, tmax ; out: W*H*5 (rgb, alpha, depth)
 S s={P,n,tex,tw,th,seed};build(&s);C c;c.ro=v(cam[0],cam[1],cam[2]);V tg=v(cam[3],cam[4],cam[5]);c.f=norm(sub(tg,c.ro));V up=v(sinf(cam[7]),cosf(cam[7]),0);c.r=norm(cross(c.f,up));c.u=cross(c.r,c.f);c.fl=cam[6];
 c.ld=norm(v(cam[8],cam[9],cam[10]));c.lc=v(cam[11],cam[12],cam[13]);c.sky=v(cam[14],cam[15],cam[16]);c.gnd=v(cam[17],cam[18],cam[19]);c.bg0=v(cam[20],cam[21],cam[22]);c.bg1=v(cam[23],cam[24],cam[25]);c.tmax=cam[26];
 int*A=malloc(sizeof(int)*n),*L=malloc(sizeof(int)*n);for(int i=0;i<n;i++)A[i]=i;
 float*ids=malloc(sizeof(float)*W*H);const int B=16;
 #define RAY(px,py) norm(add(add(mul(c.f,c.fl),mul(c.r,((px)-W*.5f)/H)),mul(c.u,-((py)-H*.5f)/H)))
 for(int by=y0;by<y1;by+=B)for(int bx=x0;bx<x1;bx+=B){
  V d0=RAY(bx+B*.5f,by+B*.5f);V dc=RAY(bx-1.f,by-1.f);float ca=dot(d0,dc),sa=sqrtf(mx(1-ca*ca,0));int nl=0;
  for(int i=0;i<n;i++){const float*q=P+i*NP;if(q[38]<=0){L[nl++]=i;continue;}V w=sub(v(q[35],q[36],q[37]),c.ro);float t=dot(w,d0);V pr=sub(w,mul(d0,t));float d=len(pr);if(d*ca-mx(t,0)*sa<q[38]+.06f+q[2]&&t>-q[38])L[nl++]=i;}
  for(int y=by;y<by+B&&y<y1;y++)for(int x=bx;x<bx+B&&x<x1;x++){V rd=RAY(x+.5f,y+.5f);float a,dp;int id;V k=shade(&s,A,n,L,nl,&c,c.ro,rd,&a,&dp,&id);float*o=out+(y*W+x)*5;o[0]=tm(k.x);o[1]=tm(k.y);o[2]=tm(k.z);o[3]=a;o[4]=dp;ids[y*W+x]=id;}
 }
 if(aa){char*ed=calloc(W*H,1);for(int y=y0;y<y1;y++)for(int x=x0;x<x1;x++){int i=y*W+x;float*o=out+i*5;for(int k=0;k<4;k++){int X=x+(k==0)-(k==1),Y=y+(k==2)-(k==3);if(X<x0||Y<y0||X>=x1||Y>=y1)continue;int j=Y*W+X;float*q=out+j*5;if(ids[i]!=ids[j]||fabsf(o[4]-q[4])>.03f*o[4]*.5f||fabsf(o[0]-q[0])+fabsf(o[1]-q[1])+fabsf(o[2]-q[2])>.16f)ed[i]=1;}}
  static const float ox[4]={-.375f,.125f,.375f,-.125f},oy[4]={-.125f,-.375f,.125f,.375f};
  for(int by=y0;by<y1;by+=B)for(int bx=x0;bx<x1;bx+=B){int any=0;for(int y=by;y<by+B&&y<y1&&!any;y++)for(int x=bx;x<bx+B&&x<x1;x++)if(ed[y*W+x]){any=1;break;}if(!any)continue;
   V d0=RAY(bx+B*.5f,by+B*.5f);V dc=RAY(bx-1.f,by-1.f);float ca=dot(d0,dc),sa=sqrtf(mx(1-ca*ca,0));int nl=0;
   for(int i=0;i<n;i++){const float*q=P+i*NP;if(q[38]<=0){L[nl++]=i;continue;}V w=sub(v(q[35],q[36],q[37]),c.ro);float t=dot(w,d0);V pr=sub(w,mul(d0,t));float d=len(pr);if(d*ca-mx(t,0)*sa<q[38]+.06f+q[2]&&t>-q[38])L[nl++]=i;}
   for(int y=by;y<by+B&&y<y1;y++)for(int x=bx;x<bx+B&&x<x1;x++)if(ed[y*W+x]){float ac[4]={0,0,0,0};for(int k=0;k<4;k++){V rd=RAY(x+.5f+ox[k],y+.5f+oy[k]);float a,dp;int id;V q=shade(&s,A,n,L,nl,&c,c.ro,rd,&a,&dp,&id);ac[0]+=tm(q.x)*(aa>1?a:1);ac[1]+=tm(q.y)*(aa>1?a:1);ac[2]+=tm(q.z)*(aa>1?a:1);ac[3]+=a;}
     float*o=out+(y*W+x)*5;float dv=aa>1?mx(ac[3],1e-3f):4;o[0]=ac[0]/dv;o[1]=ac[1]/dv;o[2]=ac[2]/dv;o[3]=ac[3]/4;}}
  free(ed);}
 free(A);free(L);free(ids);free(s.st);free(s.cnt);free(s.lst);free(s.cd);}
