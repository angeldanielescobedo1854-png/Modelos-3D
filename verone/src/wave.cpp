// Perfume spot — golden wave. APIC liquid solver: MAC grid, variational solid boundaries (Batty),
// ghost-fluid free surface, Jacobi-PCG projection, Zhu-Bridson surfacing.
// wave <out_dir> <cells_x> <frames> <time_scale> <surface_scale>
#include <cstdio>
#include <cstdlib>
#include <cmath>
#include <vector>
#include <string>
#include <algorithm>
#include <random>
#include <omp.h>
using namespace std; typedef float F; typedef vector<F> VF;
struct V{F x,y,z;};
static const V LO{-10,2.2f,-0.4f}; static const F LX=20,LY=8.0f,LZ=11.6f;
int nx,ny,nz; F h;
static F noise1(F x){return sinf(x)*.5f+sinf(2.17f*x+1.3f)*.3f+sinf(4.31f*x+.4f)*.2f;}
// solid: floor and far side walls only -- the wave is thrown by two colliding surges, no visible mould
F solid(F x,F y,F z){ return min(z,min(min(y-2.35f,10.05f-y),min(x+9.8f,9.8f-x))); }
static const F YC=6.2f;
// two ridges; the gap between them opens from left to right so the impact line -- and the crest -- travels
bool body(F x,F y,F z,V&ve){
  F gap=.15f+.10f*(x+10)+.10f*noise1(x*1.1f); 
  for(int s=-1;s<=1;s+=2){ F c=YC+s*(gap+1.25f)+.25f*noise1(x*.7f+s); F H=2.25f+.35f*noise1(x*.8f+2*s)+(s>0?.55f:-.25f); F a=(y-c)/1.25f;
    F prof=1-a*a; if(prof<=0) continue; if(z<H*sqrtf(prof)){ F e=1+.055f*noise1(x*1.9f+s*1.7f+z)+.035f*noise1(x*5.3f+3*s);
      F K=1.20f-.028f*(x+10); ve={5.2f+.9f*noise1(z*1.3f+x*.4f),-s*(s>0?18.0f:15.2f)*e*K,1.2f*z/H}; return true; } }
  return false; }
struct P{V x,v; V cu,cv,cw;}; vector<P> ps;
#define I(i,j,k) ((size_t)(i)+(size_t)(nx+1)*((j)+(size_t)(ny+1)*(k)))
size_t N; VF u,v,w,wu,wv,ww,phi,sd,p; vector<unsigned char> vu,vv,vw;
static inline F lerp3(const VF&g,F x,F y,F z,V*grad=nullptr){
  x=min(max(x,0.f),nx-1.001f);y=min(max(y,0.f),ny-1.001f);z=min(max(z,0.f),nz-1.001f);
  int i=x,j=y,k=z; F a=x-i,b=y-j,c=z-k; size_t q=I(i,j,k),dx=1,dy=nx+1,dz=(size_t)(nx+1)*(ny+1);
  F g0=g[q],g1=g[q+dx],g2=g[q+dy],g3=g[q+dx+dy],g4=g[q+dz],g5=g[q+dz+dx],g6=g[q+dz+dy],g7=g[q+dz+dx+dy];
  if(grad){grad->x=((g1-g0)*(1-b)+(g3-g2)*b)*(1-c)+((g5-g4)*(1-b)+(g7-g6)*b)*c;
   grad->y=((g2-g0)*(1-a)+(g3-g1)*a)*(1-c)+((g6-g4)*(1-a)+(g7-g5)*a)*c;
   grad->z=((g4-g0)*(1-a)+(g5-g1)*a)*(1-b)+((g6-g2)*(1-a)+(g7-g3)*a)*b;}
  return ((g0*(1-a)+g1*a)*(1-b)+(g2*(1-a)+g3*a)*b)*(1-c)+((g4*(1-a)+g5*a)*(1-b)+(g6*(1-a)+g7*a)*b)*c;}
static V vel(V q){F x=(q.x-LO.x)/h,y=(q.y-LO.y)/h,z=(q.z-LO.z)/h;
  return {lerp3(u,x,y-.5f,z-.5f),lerp3(v,x-.5f,y,z-.5f),lerp3(w,x-.5f,y-.5f,z)};}
static F frac_in(F a,F b){ if(a<0&&b<0)return 1; if(a<0)return a/(a-b); if(b<0)return b/(b-a); return 0;}
static F openfrac(F a,F b,F c,F d){ // open area fraction from 4 nodal solid sdfs
  F s=0; F q[4]={a,b,d,c}; int n=0; for(F t:q)n+=t<0; if(n==0)return 1; if(n==4)return 0;
  F e=(frac_in(a,b)+frac_in(c,d)+frac_in(a,c)+frac_in(b,d))*.25f; s=1-e; return s<.02f?0:s;}
void p2g(){
  int T=omp_get_max_threads(); static vector<VF> A[6]; if(A[0].empty()) for(auto&a:A){a.resize(T);for(auto&b:a)b.assign(N,0);}
  static vector<VF> D; if(D.empty()){D.resize(T);for(auto&b:D)b.assign(N,0);}
  #pragma omp parallel
  { int t=omp_get_thread_num(); for(auto&a:A) fill(a[t].begin(),a[t].end(),0.f); fill(D[t].begin(),D[t].end(),3*h);
    #pragma omp for schedule(static)
    for(size_t n=0;n<ps.size();n++){ P&q=ps[n]; F X=(q.x.x-LO.x)/h,Y=(q.x.y-LO.y)/h,Z=(q.x.z-LO.z)/h;
      for(int c=0;c<3;c++){ F x=X-(c!=0)*.5f,y=Y-(c!=1)*.5f,z=Z-(c!=2)*.5f; int i=floorf(x),j=floorf(y),k=floorf(z);
        F vv0=c==0?q.v.x:c==1?q.v.y:q.v.z; V&C=c==0?q.cu:c==1?q.cv:q.cw;
        for(int e=0;e<8;e++){int a=i+(e&1),b=j+((e>>1)&1),d=k+(e>>2); if(a<0||b<0||d<0||a>nx||b>ny||d>nz)continue;
          F fx=a-x,fy=b-y,fz=d-z; F W=(1-fabsf(fx))*(1-fabsf(fy))*(1-fabsf(fz)); size_t id=I(a,b,d);
          A[c][t][id]+=W*(vv0+C.x*fx+C.y*fy+C.z*fz); A[c+3][t][id]+=W;}}
      int i=X,j=Y,k=Z; for(int c=max(k-1,0);c<=min(k+1,nz-1);c++)for(int b=max(j-1,0);b<=min(j+1,ny-1);b++)for(int a=max(i-1,0);a<=min(i+1,nx-1);a++){
        F dx=(a+.5f-X),dy=(b+.5f-Y),dz=(c+.5f-Z); F dd=h*(sqrtf(dx*dx+dy*dy+dz*dz)-.88f); F&r=D[t][I(a,b,c)]; if(dd<r)r=dd;} }
    #pragma omp for schedule(static)
    for(size_t n=0;n<N;n++){ F s[6]={0}; for(int q=0;q<T;q++)for(int c=0;c<6;c++)s[c]+=A[c][q][n];
      u[n]=s[3]>1e-6f?s[0]/s[3]:0; vu[n]=s[3]>1e-6f; v[n]=s[4]>1e-6f?s[1]/s[4]:0; vv[n]=s[4]>1e-6f; w[n]=s[5]>1e-6f?s[2]/s[5]:0; vw[n]=s[5]>1e-6f;
      F m=3*h; for(int q=0;q<T;q++)m=min(m,D[q][n]); phi[n]=m; }
  }}
void project(F dt){
  static vector<double> b,r,s,q,z; static VF diag,ax,ay,az; b.assign(N,0);r=b;s=b;q=b;z=b;diag.assign(N,0);ax=diag;ay=diag;az=diag;
  size_t dx=1,dy=nx+1,dz=(size_t)(nx+1)*(ny+1); F sc=dt/(h*h);
  #pragma omp parallel for
  for(int k=1;k<nz-1;k++)for(int j=1;j<ny-1;j++)for(int i=1;i<nx-1;i++){ size_t c=I(i,j,k); if(phi[c]>=0)continue;
    F W[6]={wu[c],wu[c+dx],wv[c],wv[c+dy],ww[c],ww[c+dz]}; size_t nb[6]={c-dx,c+dx,c-dy,c+dy,c-dz,c+dz}; F d=0;
    for(int e=0;e<6;e++){ if(phi[nb[e]]<0)d+=W[e]*sc; else {F th=max(phi[c]/(phi[c]-phi[nb[e]]),.02f); d+=W[e]*sc/th;} }
    diag[c]=d; if(phi[c+dx]<0)ax[c]=W[1]*sc; if(phi[c+dy]<0)ay[c]=W[3]*sc; if(phi[c+dz]<0)az[c]=W[5]*sc;
    b[c]=-(W[1]*u[c+dx]-W[0]*u[c]+W[3]*v[c+dy]-W[2]*v[c]+W[5]*w[c+dz]-W[4]*w[c])/h; }
  auto dot=[&](vector<double>&a,vector<double>&c){double t=0;
    #pragma omp parallel for reduction(+:t)
    for(size_t n=0;n<N;n++)t+=a[n]*c[n]; return t;};
  static vector<double> pr; pr.assign(N,0); r=b; double mx=0; for(double t:b)mx=max(mx,fabs(t)); if(mx<1e-9)return;
  #pragma omp parallel for
  for(size_t n=0;n<N;n++)z[n]=diag[n]>1e-9f?r[n]/diag[n]:0; s=z; double rz=dot(r,z); int it; double e=0;
  for(it=0;it<400;it++){
    #pragma omp parallel for
    for(size_t c=dz;c<N-dz;c++){ if(diag[c]<=0){q[c]=0;continue;}
      q[c]=diag[c]*s[c]-ax[c]*s[c+dx]-ax[c-dx]*s[c-dx]-ay[c]*s[c+dy]-ay[c-dy]*s[c-dy]-az[c]*s[c+dz]-az[c-dz]*s[c-dz];}
    double a=rz/(dot(s,q)+1e-30); e=0;
    #pragma omp parallel for reduction(max:e)
    for(size_t c=0;c<N;c++){pr[c]+=a*s[c]; r[c]-=a*q[c]; e=max(e,fabs(r[c])); z[c]=diag[c]>1e-9f?r[c]/diag[c]:0;}
    if(e<2e-3*mx)break; double rn=dot(r,z),be=rn/rz; rz=rn;
    #pragma omp parallel for
    for(size_t c=0;c<N;c++)s[c]=z[c]+be*s[c]; }
  auto upd=[&](VF&g,VF&W,vector<unsigned char>&val,size_t d){
    #pragma omp parallel for
    for(int k=1;k<nz;k++)for(int j=1;j<ny;j++)for(int i=1;i<nx;i++){ size_t c=I(i,j,k); F a=phi[c],b2=phi[c-d];
      if(W[c]>0&&(a<0||b2<0)){ F th=1; if(a>=0||b2>=0){F m=min(a,b2),M=max(a,b2); th=max(m/(m-M),.02f);} g[c]-=dt*(F)(pr[c]-pr[c-d])/h/th; val[c]=1; } else {g[c]=0;val[c]=0;} }};
  upd(u,wu,vu,dx);upd(v,wv,vv,dy);upd(w,ww,vw,dz); }
void extrap(VF&g,vector<unsigned char>&val){ size_t o[6]={1,(size_t)nx+1,(size_t)(nx+1)*(ny+1)}; vector<unsigned char> nv; VF ng;
  for(int L=0;L<5;L++){ nv=val;ng=g;
    #pragma omp parallel for
    for(int k=1;k<nz;k++)for(int j=1;j<ny;j++)for(int i=1;i<nx;i++){size_t c=I(i,j,k); if(val[c])continue; F s=0;int n=0;
      for(int e=0;e<3;e++){if(val[c+o[e]]){s+=g[c+o[e]];n++;} if(val[c-o[e]]){s+=g[c-o[e]];n++;}} if(n){ng[c]=s/n;nv[c]=1;}}
    g.swap(ng);val.swap(nv);} }
void surface(const string&fn,int sc){ // Zhu-Bridson on a finer grid, then light smoothing
  int X=nx*sc,Y=ny*sc,Z=nz*sc; F g=h/sc; F R=h*1.35f; size_t M=(size_t)X*Y*Z; int T=omp_get_max_threads();
  static VF W,sx,sy,sz; W.assign(M,0);sx=W;sy=W;sz=W; vector<vector<unsigned>> bin(Z); int rr=ceilf(R/g);
  for(size_t n=0;n<ps.size();n++){int k=(ps[n].x.z-LO.z)/g; if(k>=0&&k<Z)bin[k].push_back(n);}
  for(int col=0;col<2*rr+1;col++)
  #pragma omp parallel for schedule(dynamic)
  for(int s=col;s<Z;s+=2*rr+1)for(unsigned n:bin[s]){ V q=ps[n].x; F x=(q.x-LO.x)/g-.5f,y=(q.y-LO.y)/g-.5f,z=(q.z-LO.z)/g-.5f;
    for(int k=max(0,(int)ceilf(z-R/g));k<=min(Z-1,(int)(z+R/g));k++)for(int j=max(0,(int)ceilf(y-R/g));j<=min(Y-1,(int)(y+R/g));j++)for(int i=max(0,(int)ceilf(x-R/g));i<=min(X-1,(int)(x+R/g));i++){
      F dd=((i-x)*(i-x)+(j-y)*(j-y)+(k-z)*(k-z))*g*g/(R*R); if(dd>=1)continue; F ww=(1-dd);ww=ww*ww*ww; size_t c=i+(size_t)X*(j+(size_t)Y*k); W[c]+=ww;sx[c]+=ww*q.x;sy[c]+=ww*q.y;sz[c]+=ww*q.z;}}
  VF ph(M);
  #pragma omp parallel for
  for(int k=0;k<Z;k++)for(int j=0;j<Y;j++)for(int i=0;i<X;i++){size_t c=i+(size_t)X*(j+(size_t)Y*k); if(W[c]<1e-5f){ph[c]=h*.8f;continue;}
    F dx=LO.x+(i+.5f)*g-sx[c]/W[c],dy=LO.y+(j+.5f)*g-sy[c]/W[c],dz=LO.z+(k+.5f)*g-sz[c]/W[c]; ph[c]=min(sqrtf(dx*dx+dy*dy+dz*dz)-.50f*h,h*.8f);}
  size_t o[3]={1,(size_t)X,(size_t)X*Y}; VF t(M); for(int it=0;it<2;it++)for(int e=0;e<3;e++){
    #pragma omp parallel for
    for(size_t c=o[2];c<M-o[2];c++)t[c]=.25f*ph[c-o[e]]+.5f*ph[c]+.25f*ph[c+o[e]]; swap(ph,t);}
  FILE*f=fopen(fn.c_str(),"wb"); int hd[3]={X,Y,Z}; fwrite(hd,4,3,f); F o2[4]={LO.x+.5f*g,LO.y+.5f*g,LO.z+.5f*g,g}; fwrite(o2,4,4,f);
  vector<signed char> q8(M);
  #pragma omp parallel for
  for(size_t c=0;c<M;c++)q8[c]=(signed char)lrintf(max(-1.f,min(1.f,ph[c]/(h*.8f)))*127); fwrite(q8.data(),1,M,f); fclose(f);(void)T; }
int main(int c,char**a){ string out=a[1]; nx=atoi(a[2]); int nf=atoi(a[3]); F ts=atof(a[4]); int sc=atoi(a[5]); int pre=c>6?atoi(a[6]):0;
  h=LX/nx; ny=lrintf(LY/h); nz=lrintf(LZ/h); N=(size_t)(nx+1)*(ny+1)*(nz+1);
  for(VF*g:{&u,&v,&w,&wu,&wv,&ww,&phi,&sd,&p})g->assign(N,0); vu.assign(N,0);vv=vu;vw=vu;
  #pragma omp parallel for
  for(int k=0;k<=nz;k++)for(int j=0;j<=ny;j++)for(int i=0;i<=nx;i++)sd[I(i,j,k)]=solid(LO.x+i*h,LO.y+j*h,LO.z+k*h);
  for(int k=0;k<nz;k++)for(int j=0;j<ny;j++)for(int i=0;i<nx;i++){
    wu[I(i,j,k)]=openfrac(sd[I(i,j,k)],sd[I(i,j+1,k)],sd[I(i,j,k+1)],sd[I(i,j+1,k+1)]);
    wv[I(i,j,k)]=openfrac(sd[I(i,j,k)],sd[I(i+1,j,k)],sd[I(i,j,k+1)],sd[I(i+1,j,k+1)]);
    ww[I(i,j,k)]=openfrac(sd[I(i,j,k)],sd[I(i+1,j,k)],sd[I(i,j+1,k)],sd[I(i+1,j+1,k)]);}
  mt19937 rg(7); uniform_real_distribution<F> U(0,1); size_t cells=0;
  for(int k=0;k<nz;k++)for(int j=0;j<ny;j++)for(int i=0;i<nx;i++)for(int e=0;e<8;e++){
    V q{LO.x+h*(i+((e&1)+U(rg))*.5f),LO.y+h*(j+(((e>>1)&1)+U(rg))*.5f),LO.z+h*(k+((e>>2)+U(rg))*.5f)};
    if(solid(q.x,q.y,q.z)<.25f*h)continue; V ve; if(!body(q.x,q.y,q.z,ve))continue; ps.push_back({q,ve,{0,0,0},{0,0,0},{0,0,0}}); cells++; }
  printf("grid %dx%dx%d particles %zu\n",nx,ny,nz,ps.size()); fflush(stdout);
  for(int f=-pre;f<nf;f++){ char b[64]; sprintf(b,"/s%04d.bin",f+1); if(f>=0)surface(out+b,sc); double t0=omp_get_wtime();
    if((f+pre)%5==0){ vector<unsigned> cnt(N+1,0),id(ps.size()); // cache-coherent particle order
      for(size_t n=0;n<ps.size();n++){id[n]=I((int)((ps[n].x.x-LO.x)/h),(int)((ps[n].x.y-LO.y)/h),(int)((ps[n].x.z-LO.z)/h)); cnt[id[n]+1]++;}
      for(size_t n=0;n<N;n++)cnt[n+1]+=cnt[n]; vector<P> o(ps.size()); for(size_t n=0;n<ps.size();n++)o[cnt[id[n]]++]=ps[n]; ps.swap(o);}
    F T=ts/24,t=0; int sub=0; while(t<T-1e-7f){ F vm=1; for(auto&q:ps)vm=max(vm,max(fabsf(q.v.x),max(fabsf(q.v.y),fabsf(q.v.z)))); F dt=min(T-t,3.5f*h/vm); if(T-t<1.6f*dt&&T-t>dt)dt=(T-t)*.5f; t+=dt; sub++;
      p2g(); for(size_t n=0;n<N;n++)if(vw[n])w[n]-=13.f*dt; project(dt); extrap(u,vu);extrap(v,vv);extrap(w,vw);
      #pragma omp parallel for
      for(size_t n=0;n<ps.size();n++){P&q=ps[n]; F X=(q.x.x-LO.x)/h,Y=(q.x.y-LO.y)/h,Z=(q.x.z-LO.z)/h; F dn=.985f;
        F vx=lerp3(u,X,Y-.5f,Z-.5f,&q.cu),vy=lerp3(v,X-.5f,Y,Z-.5f,&q.cv),vz=lerp3(w,X-.5f,Y-.5f,Z,&q.cw);
        for(V*C:{&q.cu,&q.cv,&q.cw}){C->x*=dn;C->y*=dn;C->z*=dn;}
        q.v={vx,vy,vz}; F ph=lerp3(phi,X-.5f,Y-.5f,Z-.5f); (void)ph;
        V m{q.x.x+.5f*dt*vx,q.x.y+.5f*dt*vy,q.x.z+.5f*dt*vz}; V k=vel(m); q.x.x+=dt*k.x;q.x.y+=dt*k.y;q.x.z+=dt*k.z;
        F s=lerp3(sd,(q.x.x-LO.x)/h,(q.x.y-LO.y)/h,(q.x.z-LO.z)/h); if(s<.05f*h){V g; lerp3(sd,(q.x.x-LO.x)/h,(q.x.y-LO.y)/h,(q.x.z-LO.z)/h,&g); F l=sqrtf(g.x*g.x+g.y*g.y+g.z*g.z)+1e-9f; F d=.05f*h-s; q.x.x+=d*g.x/l;q.x.y+=d*g.y/l;q.x.z+=d*g.z/l;}}
      ps.erase(remove_if(ps.begin(),ps.end(),[&](const P&q){return !(q.x.x>LO.x+h&&q.x.x<LO.x+LX-2*h&&q.x.y>LO.y+h&&q.x.y<LO.y+LY-h&&q.x.z>LO.z&&q.x.z<LO.z+LZ-2*h);}),ps.end());
    } printf("f %d sub %d n %zu %.2fs\n",f+1,sub,ps.size(),omp_get_wtime()-t0); fflush(stdout);} }
