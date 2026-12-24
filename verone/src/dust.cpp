// Bokeh particle renderer: thin-lens circle of confusion, energy-conserving discs with bright rims (spherical
// aberration), shutter streaks, depth occlusion against the Cycles Z pass.
// extern "C" splat(...) accumulates into an HDR float RGB buffer.
#include <cmath>
#include <algorithm>
#include <vector>
#include <omp.h>
extern "C" void splat(float*img,int W,int H,const float*depth,int n,const float*px,const float*py,const float*vx,const float*vy,
    const float*z,const float*coc,const float*size,const float*rgb){
  int T=omp_get_max_threads(); int bh=(H+T-1)/T;
  #pragma omp parallel for schedule(static,1)
  for(int t=0;t<T;t++){ int y0=t*bh,y1=std::min(H,y0+bh);
    for(int i=0;i<n;i++){ float r=std::sqrt(coc[i]*coc[i]+size[i]*size[i]); r=std::max(r,.75f); float sp=std::hypot(vx[i],vy[i]);
      if(py[i]+r+sp+2<y0||py[i]-r-sp-2>y1||px[i]+r+sp+2<0||px[i]-r-sp-2>W)continue;
      int S=std::max(1,std::min(64,(int)std::ceil(2*sp/std::max(r*.3f,.6f)))); float bok=std::min(1.f,std::max(0.f,(coc[i]-1.5f)/4.f));
      float e=1.f/(3.14159f*r*r*S);
      for(int s=0;s<S;s++){ float u=S>1?(s+.5f)/S-.5f:0, cx=px[i]+vx[i]*u*2, cy=py[i]+vy[i]*u*2;
        int Y0=std::max(y0,(int)std::floor(cy-r-1)),Y1=std::min(y1-1,(int)std::ceil(cy+r+1)),X0=std::max(0,(int)std::floor(cx-r-1)),X1=std::min(W-1,(int)std::ceil(cx+r+1));
        for(int y=Y0;y<=Y1;y++)for(int x=X0;x<=X1;x++){ float d=std::hypot(x+.5f-cx,y+.5f-cy); float cov=std::min(1.f,std::max(0.f,r+.5f-d)); if(cov<=0)continue;
          if(depth){float dz=depth[y*(size_t)W+x]; cov*=std::min(1.f,std::max(0.f,(dz-z[i])/(.05f*dz)+.5f)); if(cov<=0)continue;}
          float q=d/r; float soft=std::exp(-2.2f*q*q)*2.35f; float disc=.80f+.55f*std::pow(std::min(q,1.f),6.f)*std::max(0.f,1.f-2*sp/r); float k=e*cov*(soft*(1-bok)+disc*bok);
          float*p=img+3*(y*(size_t)W+x); p[0]+=k*rgb[3*i];p[1]+=k*rgb[3*i+1];p[2]+=k*rgb[3*i+2]; } } } } }
