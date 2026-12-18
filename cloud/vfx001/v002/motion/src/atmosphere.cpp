// View-dependent single-scatter cloud study. Inputs are the linear Cycles RGBA and Z.
// Units are 100 m. X right, Y forward, Z up. No path to baseline or simulation cache.
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cassert>
#include <vector>
#include <cstdint>
#include <ctime>
using namespace std;
struct V{
    float x,y,z;
    V operator+(V b)const{return {x+b.x,y+b.y,z+b.z};}
    V operator*(float b)const{return {x*b,y*b,z*b};}
    float dot(V b)const{return x*b.x+y*b.y+z*b.z;}
    V unit()const{return *this*(1/sqrtf(dot(*this)));}
};
static float noise[128*128*128];
static inline float lerp(float a,float b,float t){return (b-a)*t+a;}
static inline float sat(float a){return clamp(a,0.f,1.f);}
static inline float curve(float t){return t*t*(3-2*t);}
float n(float x,float y,float z){
    int i=int(floorf(x)),j=int(floorf(y)),k=int(floorf(z));
    x=curve(x-i); y=curve(y-j); z=curve(z-k);
    auto f=[&](int a,int b,int c){return noise[(a&127)+((b&127)<<7)+((c&127)<<14)];};
    return lerp(lerp(lerp(f(i,j,k),f(i+1,j,k),x),lerp(f(i,j+1,k),f(i+1,j+1,k),x),y),
                lerp(lerp(f(i,j,k+1),f(i+1,j,k+1),x),lerp(f(i,j+1,k+1),f(i+1,j+1,k+1),x),y),z);
}
float turbulence(V p,int oct){
    float a=.55f,b=0;
    for(int i=0;i<oct;++i){
        b+=a*n(p.x,p.y,p.z);a*=.52f;
        p=V{p.x*.8f+p.y*.6f,p.z*.8f+(.8f*p.y-.6f*p.x)*.6f,p.z*.6f-(.8f*p.y-.6f*p.x)*.8f}*2.061f+V{13,7,27};
    }
    return b;
}
float density(V p,int oct){
    if(p.z>5.35f)return 0;
    float u=2.28f-p.z+.94f*n(p.x*.071f+24,p.y*.079f,11.27f);
    if(u< -2.42f)return 0;
    V c={p.x*.39f+35,p.y*.43f+12,p.z*.54f+14};
    float v=n(c.x*.49f,c.y*.49f,c.z*.49f);
    u+=v*.74f;
    if(u< -1.95f)return 0;
    u+=2.05f*turbulence(c,oct)+.51f*turbulence(c*4.6f,oct-1);
    return sat(u*3.6f+.04f);
}
struct RGBA {V col;float alpha;};
const V sun=V{.863f,.45f,.243f}.unit();
V sky(V r){
    float h=max(.0001f,r.z+.068f),l=sat(.50f+1.11f*r.x);
    float glow=powf(l,2.45f),halo=expf(-h*15);
    V air=V{ .085f,.162f,.284f}*(1.05f-.55f*l)+V{1.1f,.6f,.24f}*(.38f*halo+glow*.20f);
    V dusk=V{1.13f,.82f,.57f}*(.56f+.52f*l)+V{1.7f,.98f,.35f}*glow;
    air=air*(1-halo)+dusk*halo;
    float cirrus=turbulence({r.x*.65f/h+12,.81f/h,3.22f},7);
    float veil=sat(.38f+cirrus*1.55f)*sat(h*9);
    return air*(1-veil*.52f)+V{1.28f,1.02f,.8f}*((.25f+.67f*glow+.48f*halo)*veil*.52f);
}
V trace(V r,float depth,RGBA rock,float jitter){
    float tmax=min(285.f,depth);
    if(rock.alpha<.001f)tmax=285.f;
    float side=sat(.46f+1.19f*r.x);
    V haze=V{.29f,.385f,.56f}+V{.76f,.37f,.11f}*(side*side);
    V L={0,0,0};float trans=1.f;
    float t=1.12f/max(.0001f,-r.z);
    V base={0,0,6.4f};
    while(t<tmax&&trans>.002f){
        V p=base+r*t;
        float step=.025f+.00115f*t; p=p+r*(step*jitter);
        float d=density(p,t<62?7:5);
        if(d>.00001f){
            float shadow=0.f,dist=.03f,ds=.095f;
            for(int j=0;j<7;++j){
                dist+=ds*.68f;
                shadow+=density(p+sun*dist,max(2,5-j/2))*ds;
                dist+=ds*.32f;ds*=1.88f;
            }
            float T=expf(-3.78f*shadow);
            float a=1-expf(-6.8f*d*min(step,tmax-t));
            float diffuse=.34f+.66f*expf(-shadow*.55f);
            float phase=.61f+1.41f*side*side;
            V scatter=V{.134f,.206f,.342f}*diffuse+
                 V{1.f,.68f,.39f}*((.94f*T+.245f*expf(-1.1f*shadow))*phase*(.75f+.38f*d));
            float atm=expf(-.00775f*t);
            if(t>100.f){
                float mix=curve(sat((t-100.f)/170.f));
                haze=V{.29f,.385f,.56f}+V{.76f,.37f,.11f}*(side*side);
                haze=haze*(1-mix)+sky(r)*mix;
                atm*=1-mix;
            }
            L=L+(scatter*atm+haze*(1-atm))*(trans*a);
            trans*=1-a;
        }
        t+=step*(d>.00001f?1.f:1.65f);
    }
    if(trans>.0001f){
        V background=sky(r);float f=expf(-max(0.f,tmax-7)*.0074f);
        V surface=rock.col*f+haze*((1-f)*rock.alpha)+background*(1-rock.alpha);
        L=L+surface*trans;
    }
    return L;
}
int main(){
    uint32_t x=28047;
    for(float &q:noise){x^=x<<13;x^=x>>17;x^=x<<5;q=float(x>>8)*(1.f/8388608.f)-1;}
    const int W=2304,H=1296,N=W*H;
    vector<RGBA> rock(N),out(N);vector<float> z(N);
    auto read=[](const char* name,auto& a){FILE *f=fopen(name,"rb");assert(f);size_t k=fread(a.data(),sizeof(a[0]),a.size(),f);assert(k==a.size());fclose(f);};
    read("build/rock.bin",rock);read("build/depth.bin",z);
    const float sn=sinf(.104f),cs=cosf(.104f);
    #pragma omp parallel for schedule(dynamic,2)
    for(int j=0;j<H;j++)for(int i=0;i<W;i++){
        int k=j*W+i;
        float a=(i+.5f-W*.5f)*.825f/W,b=(j+.5f-H*.5f)*.825f/W;
        V ray=V{a,cs+sn*b,-sn+cs*b}.unit();
        // Z is unfiltered at silhouettes. Recover foreground depth from adjacent samples.
        float depth=z[k];
        if(rock[k].alpha>.001f&&rock[k].alpha<.999f&&i>1&&i<W-2&&j>1&&j<H-2){
            for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++)depth=min(depth,z[k+y*W+x]);
        }
        float jtr=.5f+noise[(k*3121u)&2097151u]*.30f;
        float w=rock[k].alpha;
        if(w>.0001f&&w<.99999f){
            V bg=trace(ray,1e10f,{{0,0,0},0},jtr);
            V fg=trace(ray,depth,{rock[k].col*(1/w),1},jtr);
            out[k]={bg*(1-w)+fg*w,1};
        }else out[k]={trace(ray,depth,rock[k],jtr),1};
    }
    FILE *f=fopen("build/atmosphere.bin","wb");assert(f);
    auto count=fwrite(out.data(),sizeof(RGBA),N,f);assert(count==N);fclose(f);
    printf("Volume plate %d x %d, CPU seconds %.3f\n",W,H,clock()/double(CLOCKS_PER_SEC));
}
