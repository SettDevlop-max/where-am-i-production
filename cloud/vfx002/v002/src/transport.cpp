// Review-only single scattering on v001 density. Keep the original plate filters.
#include "../base/src/pass.cpp"
struct P{
 float x,y,z;
 P operator+(P b)const{return {x+b.x,y+b.y,z+b.z};}
 P operator-(P b)const{return {x-b.x,y-b.y,z-b.z};}
 P operator*(float a)const{return {a*x,a*y,a*z};}
 float dot(P b)const{return x*b.x+y*b.y+z*b.z;}
 P unit()const{return *this*(1.f/sqrtf(dot(*this)));}
 P cross(P b)const{return {y*b.z-z*b.y,z*b.x-x*b.z,x*b.y-y*b.x};}
};
struct Ray {P lamp,n,rgb;float flux,cone;};
static vector<Ray> emitters(int factor){
 vector<Ray> rays;
 auto area=[&](P source,P target,float watts,P rgb,float w,float h,int nu,int nv){
    P n=(target-source).unit(),u=(n.cross({0,0,1})).unit(),v=u.cross(n);
    nu*=factor;nv*=factor;
    for(int j=0;j<nv;++j)for(int i=0;i<nu;++i){
       P t=source+u*(w*((i+.5f)/nu-.5f))+v*(h*((j+.5f)/nv-.5f));
       rays.push_back({t,n,rgb,watts/(3.14159265f*nu*nv),.5f*sqrtf(w*h/(nu*nv))});
    }
 };
 // Same emitter frames, watts and colours as set.py. Both rear wall lights are included.
 area({-3.77,-1.6,3.15},{0,0,1.23},405,{.78,.89,1},2.5,2.3,3,2);
 area({0,.393,2.773},{0,0,.407},143,{.77,.897,1},5.17,.16,18,1);
 area({3.902,-1.05,2.374},{0,0,1.35},256,{1,.811,.636},1.2,2.15,2,3);
 area({1.75,2.3,2.575},{1.63,2.8,1.01},38,{1,.71,.5},1.52,.225,2,1);
 area({-2.46,1.92,2.63},{-3,3.03,1.642},64,{.71,.856,1},2.4,.41,2,1);
 area({-1.12,1.42,2.6},{0,0,1.38},198,{.75,.892,1},1.45,1,3,3);
 area({0,-4.5,1.983},{0,0,1.363},77,{.87,.91,1},3.1,1.37,2,1);
 return rays;
}
inline float visibility(P pos,P dir,float dist,float cone,P centre,const float* grid,float sigma) {
 P b=centre-pos;
 float t=clamp(b.dot(dir),0.f,dist);
 P d=b-dir*t;
 float pen=.012f+cone*t/dist;
 float vis=smooth(.5f+(sqrtf(d.dot(d))-.44f)*(.5f/pen));
 if(vis<.001f)return 0;
 // Integrate the actual field along the source ray. The grid is zero at the domain boundary.
 float tau=0;
 constexpr float step=.072f;
 P g={pos.x*25+63.5f,pos.y*25+23.5f,pos.z*25-10.5f};
 P dg=dir*(25*step);g=g+dg*.5f;
 for(float l=step*.5f;l<dist;l+=step,g=g+dg){
   if(g.x<0||g.x>=127||g.y<0||g.y>=47||g.z>=59)break;
   if(g.z<0)continue;
   tau+=sample(grid,g.x,g.y,g.z);
   if(tau>14)break;
 }
 return vis*expf(-tau*sigma*step);
}
constexpr int SX=177,SY=51;
extern "C" void refine(float* rgb,const float* rho,const float* M,float ball,float factor,float fill,float indirect){
 constexpr int N=XY*Z;
 constexpr float sigma=7.6f*.948f;
 P eye={M[3],M[7],M[11]}, centre={ball,0,1.36f};
 vector<float> grid(N),light(3*N),shade(SX*SY);
 auto rays=emitters(1);
 for(int k=0;k<Z;k++){
   float z=k*.04f+.42f;
   for(int id=k*XY;id<(k+1)*XY;id++)grid[id]=rho[id]*sat((2.77f-z)*4.f);
 }
 #pragma omp parallel for schedule(dynamic,1)
 for(int k=0;k<59;k++)for(int j=0;j<Y;j++)for(int i=0;i<X;i++){
    int id=k*XY+j*X+i;float r=grid[id];if(r<.00001f)continue;
    P pos={i*.04f-2.54f,j*.04f-.94f,k*.04f+.42f};
    P view=(pos-eye).unit(),L={0,0,0};
    for(auto &a:rays){
       P v=a.lamp-pos;float d2=v.dot(v),dist=sqrtf(d2);P u=v*(1.f/dist);
       float incidence=-a.n.dot(u);if(incidence<=0)continue;
       float cosTheta=view.dot(u);
       constexpr float g=.29f;
       float m=1+g*g-2*g*cosTheta;
       float hg=(1-g*g)/((4*3.14159265f)*m*sqrtf(m));
       float w=a.flux*incidence*hg/(d2+.4f*a.cone*a.cone);
       L=L+a.rgb*(w*visibility(pos,u,dist,a.cone,centre,grid.data(),sigma));
    }
    // Bounded diffuse floor and upper fill approximate the additional diffuse bounce.
    float sky=fill+indirect*sat((pos.z-.42f)*.45f);
    light[id]=r*(sky+factor*.96f*L.x);
    light[N+id]=r*(sky+factor*L.y);
    light[N*2+id]=r*(sky+factor*1.034f*L.z);
 }
 // A ratio rather than a second direct-light layer over a lit Cycles bench.
 // The plate already includes static rail, slot and fixture occlusion.
 auto surface=emitters(2);
 #pragma omp parallel for schedule(dynamic,1)
 for(int j=0;j<SY;j++)for(int i=0;i<SX;i++){
    P pos={(i-88)*.032f,(j-25)*.032f,.4175f};
    float Lv=0,Lo=0;
    for(auto &a:surface){
       P v=a.lamp-pos;float d2=v.dot(v),dist=sqrtf(d2);P u=v*(1.f/dist);
       float w=a.flux*u.z*(-a.n.dot(u))/d2;if(w<=0)continue;
       Lo+=w;Lv+=w*visibility(pos,u,dist,a.cone,centre,grid.data(),sigma);
    }
    shade[j*SX+i]=Lv/Lo;
 }
 #pragma omp parallel for schedule(dynamic,4)
 for(int j=0;j<H;j++){
    float b=(.5f*H-j-.5f)*.9f/W;
    for(int i=0;i<W;i++){
      float a=(i+.5f-.5f*W)*.9f/W;
      float dx=M[0]*a+M[1]*b-M[2],dy=M[4]*a+M[5]*b-M[6],dz=M[8]*a+M[9]*b-M[10];
      float *p=rgb+4*(j*W+i);
      float sx=dx/dy,sz=dz/dy;
      float x0=eye.x-sx*eye.y,z0=eye.z-sz*eye.y;
      if(dz<0){
          float yt=(.4175f-z0)/sz,xt=x0+sx*yt;
          if(fabsf(yt)<.76f&&fabsf(xt)<2.81f){
             float u=xt/.032f+88,v=yt/.032f+25;
             int l=int(u),m=int(v);u-=l;v-=m;float *s=&shade[m*SX+l];
             float ratio=mix(mix(s[0],s[1],u),mix(s[SX],s[SX+1],u),v);
             float amt=.77f*smooth((.76f-fabsf(yt))/.065f)*smooth((2.81f-fabsf(xt))/.235f);
             for(int c=0;c<3;c++)p[c]*=mix(1.f,ratio,amt);
          }
      }
      if(fabsf(x0)>2.95f||z0<.205f||z0>2.99f)continue;
      float aa=sx*sx+sz*sz+1.f,end=.94f;
      float rx=x0-ball,rz=z0-1.36f;
      float bb=rx*sx+rz*sz,cc=rx*rx+rz*rz-.44f*.44f;
      float disc=bb*bb-aa*cc;
      if(disc>0)end=min(end,(-bb-sqrtf(disc))/aa);
      if(z0>1.74f){
          float ra=sx*sx+1.f;float dd=ra*.052f*.052f-rx*rx;
          if(dd>0)end=min(end,(-rx*sx-sqrtf(dd))/ra);
      }
      float alpha=1.f,sum[3]={};
      constexpr float h=.02f;
      float ds=sqrtf(aa)*sigma;
      for(float y=-.94f;y<end;y+=h){
          float step=min(h,end-y),q=y+step*.5f;
          float gx=(x0+sx*q)*25.f+63.5f,gy=q*25.f+23.5f,gz=(z0+sz*q)*25.f-10.5f;
          if(gz<0||gz>=59.f||gx<=0||gx>=127||gy<0||gy>=47)continue;
          float den=sample(grid.data(),gx,gy,gz);if(den<.00001f)continue;
          float trans=expf(-ds*step*den),weight=alpha*(1.f-trans)/den;
          for(int c=0;c<3;c++)sum[c]+=weight*sample(light.data()+N*c,gx,gy,gz);
          alpha*=trans;
          if(alpha<.001f)break;
      }
      for(int c=0;c<3;c++)p[c]=p[c]*alpha+sum[c];
    }
 }
}
