// Deterministic hemispherical visibility on indexed mesh vertices.
// Rasterise a depth image along each point on a Fibonacci sphere.
#include <cmath>
#include <vector>
#include <algorithm>
using namespace std;
struct P {
 double x,y,z;
 double dot(P q)const{return x*q.x+y*q.y+z*q.z;}
 P operator-(P q)const{return {x-q.x,y-q.y,z-q.z};}
};
extern "C" void bake(int n, int faces, P* xyz, P* normal, int* idx, double* result){
 constexpr int size=1024, count=48;
 vector<double> zbuf(size*size), weights(n);
 vector<P> q(n);
 for(int k=0;k<count;k++){
  double a=k*2.399963229728653, z=(k+.5)*2/count-1,r=sqrt(1-z*z);
  P d={cos(a)*r,sin(a)*r,z},u={-sin(a),cos(a),0},v={-cos(a)*z,-sin(a)*z,r};
  double x0=1e10,x1=-x0,y0=x0,y1=x1;
  for(int i=0;i<n;i++){
   q[i]={u.dot(xyz[i]),v.dot(xyz[i]),d.dot(xyz[i])};
   x0=min(x0,q[i].x);x1=max(x1,q[i].x);y0=min(y0,q[i].y);y1=max(y1,q[i].y);
  }
  for(auto& p:q){p.x=(p.x-x0)*(size-4)/(x1-x0)+1;p.y=(p.y-y0)*(size-4)/(y1-y0)+1;}
  fill(zbuf.begin(),zbuf.end(),-1e9);
  for(int j=0;j<faces;j++){
   P A=q[idx[j*3]],B=q[idx[j*3+1]],C=q[idx[j*3+2]],l=B-A,h=C-A;
   const double det=l.x*h.y-h.x*l.y;
   if(abs(det)<1.e-7)continue;
   int xMin=ceil(min({A.x,B.x,C.x})),xMax=floor(max({A.x,B.x,C.x})),yMin=ceil(min({A.y,B.y,C.y})),yMax=floor(max({A.y,B.y,C.y}));
   for(int y=yMin;y<=yMax;y++)for(int x=xMin;x<=xMax;x++){
    double t=((x-A.x)*h.y-(y-A.y)*h.x)/det,s=((y-A.y)*l.x-(x-A.x)*l.y)/det;
    if(t>=0 && s>=0 && t+s<=1){double& val=zbuf[x+size*y];val=max(val,A.z+t*l.z+s*h.z);}
   }
  }
  for(int i=0;i<n;i++){
   double w=d.dot(normal[i]);if(w<=0)continue;
   weights[i]+=w;
   double dz=zbuf[int(q[i].x+.5)+size*int(q[i].y+.5)]-q[i].z;
   if(dz>.009/w)result[i]+=w*(.69+.31*exp(-dz*4));
  }
 }
 for(int i=0;i<n;i++)result[i]=max(.27,1-.76*result[i]/max(.01,weights[i]));
}
