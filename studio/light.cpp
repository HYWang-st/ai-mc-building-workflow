// Orthographic block preview. Shapes use local block outlines, colours are illustrative.
#include <algorithm>
#include <cmath>
#include <iostream>
#include <vector>
#include <thread>
#include <atomic>
using namespace std;
struct V {
    double x,y,z;
    V operator+(V a)const{return {x+a.x,y+a.y,z+a.z};}
    V operator-(V a)const{return {x-a.x,y-a.y,z-a.z};}
    V operator*(double k)const{return {x*k,y*k,z*k};}
    double dot(V a)const{return x*a.x+y*a.y+z*a.z;}
    V unit()const{return *this*(1/sqrt(dot(*this)));}
};
V readv(){V v;cin>>v.x>>v.y>>v.z;return v;}
struct Box { V a,b; };
struct Mat { V c; int mode; vector<Box> boxes; };
vector<Mat> mats;
vector<int> cells;
vector<V> lamps;
int W,H,D,width,height,spp;
thread_local unsigned rng;
double rand1(){rng^=rng<<13;rng^=rng>>17;rng^=rng<<5;return rng*2.3283064365386963e-10;}
V jitter(){return {rand1()-.5,rand1()-.5,rand1()-.5};}
double noise(int i,int j,int k){
    unsigned x=unsigned(i)*68111u+unsigned(j)*99371u+unsigned(k)*79561u;
    x^=x>>16; x*=0x7feb352du;x^=x>>15;x*=0x846ca68bu;x^=x>>16;
    return x*2.3283064365386963e-10-.5;
}
struct Hit{ double t; int id; V n; };
Hit trace(V p,V d,double limit){
    V inv{1/d.x,1/d.y,1/d.z};
    double x0=-p.x*inv.x,x1=(W-p.x)*inv.x,y0=-p.y*inv.y,y1=(H-p.y)*inv.y,z0=-p.z*inv.z,z1=(D-p.z)*inv.z;
    double t=max({0.,min(x0,x1),min(y0,y1),min(z0,z1)});
    limit=min({limit,max(x0,x1),max(y0,y1),max(z0,z1)});
    if(t>=limit)return {};
    int sx=d.x>0?1:-1, sy=d.y>0?1:-1, sz=d.z>0?1:-1;
    V start=p+d*(t+1e-6);
    int x=floor(start.x),y=floor(start.y),z=floor(start.z);
    double tx=(x+(sx>0)-p.x)*inv.x,ty=(y+(sy>0)-p.y)*inv.y,tz=(z+(sz>0)-p.z)*inv.z;
    while(t<limit&&x>=0&&y>=0&&z>=0&&x<W&&y<H&&z<D){
        int id=cells[(y*D+z)*W+x];
        if(id){
            Hit h{limit,0,{}};
            V o{p.x-x,p.y-y,p.z-z};
            for(auto &b:mats[id].boxes){
                double a=(b.a.x-o.x)*inv.x,A=(b.b.x-o.x)*inv.x;
                double c=(b.a.y-o.y)*inv.y,C=(b.b.y-o.y)*inv.y;
                double e=(b.a.z-o.z)*inv.z,E=(b.b.z-o.z)*inv.z;
                double lo=max({min(a,A),min(c,C),min(e,E)}),hi=min({max(a,A),max(c,C),max(e,E)});
                if(lo<0||lo>=hi||lo>=h.t)continue;
                V n{};
                if(lo==min(c,C))n.y=-sy;else if(lo==min(a,A))n.x=-sx;else n.z=-sz;
                h={lo,id,n};
            }
            if(h.id)return h;
        }
        if(tx<=ty&&tx<=tz){t=tx;tx+=abs(inv.x);x+=sx;}
        else if(ty<=tz){t=ty;ty+=abs(inv.y);y+=sy;}
        else {t=tz;tz+=abs(inv.z);z+=sz;}
    }
    return {};
}
V sun=V{-.55,1,.48}.unit();
V shade(V origin,V dir,int row,int depth=0){
    auto h=trace(origin,dir,600);
    if(!h.id)return V{249,247,241}*(.975+.025*row/height);
    auto &m=mats[h.id];V pt=origin+dir*h.t, n=h.n, p=pt+n*.0001;
    V q=pt-n*.0001;
    int x=floor(q.x),y=floor(q.y),z=floor(q.z);
    int i=floor(q.x*12),j=floor(q.y*12),k=floor(q.z*12);
    double grain=noise(i,j,k),variation=noise(x,y,z);
    double albedo=1+.09*grain+.09*variation;
    if(m.mode==12)return m.c*(.97+.04*n.y+.06*grain);
    if((m.mode==10||m.mode==11)&&depth<7){
        double u=n.x==0?q.x-x:q.z-z,v=n.y==0?q.y-y:q.z-z;
        double edge=min({u,v,1-u,1-v});
        double alpha=(m.mode==10?.18:.47)+(edge<.024?.34:0);
        V pane=m.c*(.88+.12*n.y+.04*grain);
        return pane*alpha+shade(q,dir,row,depth+1)*(1-alpha);
    }
    if(m.mode==1)albedo+=.19*grain+.07*variation; // foliage
    if(m.mode==2)albedo+=.07*noise(i/6,j,k/6)-(j%6==0&&n.y==0?.095:0); // wood
    if(m.mode==3)albedo+=.10*noise(i/6,j,k/6); // water
    if(m.mode==4)return {255,203+20*grain,91};
    if(m.mode==5){
        albedo+=.12*noise(i/4,j/3,k/4);
        if(n.y==0){if(j%3==0 || ((i+k+((j/3)%2)*3)%6==0))albedo*=.93;}
        else if(k%4==0 || (i+3*(k/4))%6==0)albedo*=.93;
    }
    if(m.mode==6&&n.y==0)albedo*=j%12<9?.77:1;
    if(m.mode==7&&n.y==0) {
        int u=(n.x==0?i:k)%12;
        if(u==0||u==6||j%12==0||j%12==6)return {124,84,66};
    }
    if(m.mode==8&&n.y==0) {
        int u=(n.x==0?i:k)%12;
        if(j%12==1||j%12==10||u==1||u==10)albedo*=.53;
        if(u==6&&j%12==6)albedo*=1.6;
    }
    if(m.mode==9&&n.y==0&&(j%6==0||(n.x==0?i:k)%4==0))albedo*=.65;
    double diff=max(0.,n.dot(sun));
    if(diff>0 && trace(p,sun+jitter()*.25,40).id)diff*=.12;
    V ray=jitter().unit();ray=ray*(ray.dot(n)<0?-1:1);
    auto oc=trace(p,ray,3.8);
    double ao=oc.id?1-oc.t/3.8:0;
    double light=(.67+.10*n.y-.065*n.x+.31*diff)*(1-.32*ao);
    double warm=0;
    for(auto l:lamps){V v=l-p;double r=v.dot(v);if(r<11&&n.dot(v)>0)warm+=1/(1.3+r)-.08;}
    V c=m.c*(albedo*light)+V{64,33,8}*warm;
    return c+V{4,5,10}*(1-diff);
}
int main(){
    int M;cin>>W>>H>>D>>M;
    mats.resize(M);cells.resize(W*H*D);
    for(auto &m:mats){
        m.c=readv();int count;cin>>m.mode>>count;
        while(count--){V a=readv(),b=readv();m.boxes.push_back({a,b});}
    }
    for(int y=0;y<H;y++)for(int z=0;z<D;z++)for(int x=0;x<W;x++){
        int id;cin>>id;cells[(y*D+z)*W+x]=id;
        if(mats[id].mode==4)lamps.push_back({x+.5,y+.5,z+.5});
    }
    double az,el,span;cin>>width>>height>>spp>>az>>el>>span;
    V center=readv();
    if(!cin)return 2;
    double scale=span/width;
    V eye{sin(az)*cos(el),sin(el),cos(az)*cos(el)},right{cos(az),0,-sin(az)},up{-sin(az)*sin(el),cos(el),-cos(az)*sin(el)};
    V dir=(eye*(-1)+V{1e-9,1e-9,1e-9}).unit();
    vector<unsigned char> img(width*height*3);
    atomic<int> row=0;
    auto task=[&](){
        for(int y;(y=row++)<height;){
            rng=(y+1)*357227;
            for(int x=0;x<width;x++){
                V sum{};
                for(int s=0;s<spp;s++){
                    V p=center+eye*130+right*((x+rand1()-width*.5)*scale)+up*((height*.5-y-rand1())*scale);
                    sum=sum+shade(p,dir,y);
                }
                int j=(y*width+x)*3;
                for(double c:{sum.x,sum.y,sum.z})img[j++]=clamp(c/spp,0.,255.);
            }
        }
    };
    vector<thread> workers;
    for(int i=0;i<min(10u,max(1u,thread::hardware_concurrency()));i++)workers.emplace_back(task);
    for(auto &th:workers)th.join();
    cout.write((const char*)img.data(),img.size());
}
