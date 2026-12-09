#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <random>
using namespace std;
constexpr int E=3125,K=32;
const double lrH=.6, lrB=.6;
int bit(int a,int i){return i?a%2:a/2;}
int replaceBit(int a,int i,int k){return i?2*(a/2)+k:2*k+a%2;}
double sigmoid(double x){return 1/(1+exp(-x));}
struct Model{
 double b[2][4]{},h[2][2]{},u[2][4][2]{},dual[2][2]{};
 Model(){for(int s=0;s<2;s++)for(int a=0;a<4;a++){
  int k=a/2+a%2;double v=s?(k==2?7.:2.*k):5.*min(1,k);
  for(int i=0;i<2;i++)u[s][a][i]=3+v-bit(a,i)*(2+.5*i);
 }}
 void prob(double P[2][4])const{for(int s=0;s<2;s++){
  double z=*max_element(b[s],b[s]+4),n=0;for(int m=0;m<4;m++)n+=(P[s][m]=exp(b[s][m]-z));for(int m=0;m<4;m++)P[s][m]/=n;
 }}
 double joint(int m,int a,const double p[2][2])const{
  double v=1;for(int i=0;i<2;i++){double x=p[i][bit(m,i)];v*=bit(a,i)?x:1-x;}return v;
 }
 // op=0 immediate, 1 stop-gradient lookahead, 2 differentiated lookahead (LOLA-type).
 double grad(int op,double out[2][4],double dev[2][2])const{
  double P[2][4],p[2][2],next[2][2],D[2][4][2]{},g[2][2]{};
  prob(P);for(int i=0;i<2;i++)for(int k=0;k<2;k++)p[i][k]=sigmoid(h[i][k]);
  for(int s=0;s<2;s++)for(int m=0;m<4;m++)for(int a=0;a<4;a++)for(int i=0;i<2;i++){
    int k=bit(m,i);D[s][m][i]+=joint(m,a,p)*(bit(a,i)-p[i][k])*u[s][a][i];
  }
  for(int s=0;s<2;s++)for(int m=0;m<4;m++)for(int i=0;i<2;i++)g[i][bit(m,i)]+=.5*P[s][m]*D[s][m][i];
  for(int i=0;i<2;i++)for(int k=0;k<2;k++)next[i][k]=sigmoid(h[i][k]+(op?lrH*g[i][k]:0));
  double mean[2]{},hg[2][2]{},score[2][4]{},obj=0;
  for(int s=0;s<2;s++)for(int m=0;m<4;m++)for(int a=0;a<4;a++){
   double w=.5*P[s][m]*joint(m,a,next);
   for(int i=0;i<2;i++){
    mean[i]+=w*u[s][a][i];for(int k=0;k<2;k++)dev[i][k]+=w*(u[s][replaceBit(a,i,k)][i]-u[s][a][i]);
   }
  }
  for(int i=0;i<2;i++){obj+=log1p(mean[i]);for(int k=0;k<2;k++)obj-=dual[i][k]*dev[i][k];}
  for(int s=0;s<2;s++)for(int m=0;m<4;m++)for(int a=0;a<4;a++){
   double v=0;for(int i=0;i<2;i++){v+=u[s][a][i]/(1+mean[i]);for(int k=0;k<2;k++)v+=dual[i][k]*(u[s][a][i]-u[s][replaceBit(a,i,k)][i]);}
   double w=joint(m,a,next);score[s][m]+=w*v;
   for(int i=0;i<2;i++){int k=bit(m,i);hg[i][k]+=.5*P[s][m]*w*v*(bit(a,i)-next[i][k]);}
  }
  for(int s=0;s<2;s++){
   double avg=0;for(int m=0;m<4;m++){if(op==2)for(int i=0;i<2;i++)score[s][m]+=lrH*D[s][m][i]*hg[i][bit(m,i)];avg+=P[s][m]*score[s][m];}
   for(int m=0;m<4;m++)out[s][m]=.5*P[s][m]*(score[s][m]-avg);
  }
  return obj;
 }
};
int main(int argc,char**argv){
 int seed=atoi(argv[1]),op=atoi(argv[2]);Model M;mt19937 rng(1001+seed);uniform_real_distribution<double> U(0,1);
 if(op==9){for(int i=0;i<2;i++){for(int k=0;k<2;k++){M.h[i][k]=2*U(rng)-1;M.dual[i][k]=U(rng);}for(double &z:M.b[i])z=2*U(rng)-1;}
 double d[2][4]{},dev[2][2]{};M.grad(2,d,dev);double err=0;for(int s=0;s<2;s++)for(int m=0;m<4;m++){
 double tmp[2][4]{},r1[2][2]{},r2[2][2]{},eps=1e-5;M.b[s][m]+=eps;double v=M.grad(2,tmp,r1);M.b[s][m]-=2*eps;double w=M.grad(2,tmp,r2);M.b[s][m]+=eps;err=max(err,abs(d[s][m]-(v-w)/(2*eps)));}printf("%.12g\n",err);return err>1e-7;}
 const bool learnPay=argc>3;Model env=M;int visits[2][4]{};
 if(learnPay)for(auto &state:M.u)for(auto &act:state)for(double &v:act)v=8.;
 double base[2][2]={{5,5},{5,5}},sum[2]{},reg[2][2]{},match=0,units=0,met=0;
 for(int e=0;e<E;e++){
  double P[2][4],d[2][4]{},dev[2][2]{},realgrad[2][2]{},newbase[2][2]{},pred[2][2]{};
  int nbase[2][2]{};M.prob(P);M.grad(op%3,d,dev);
  if(op>=3 && e<312){
   // Startup semantics only at B: score each recommendation as its named physical action.
   // Households still choose freely throughout and never receive a compliance bonus.
   double av[2]{},score[2][4]{};
   for(int s=0;s<2;s++)for(int m=0;m<4;m++)for(int i=0;i<2;i++)av[i]+=.5*P[s][m]*M.u[s][m][i];
   for(int s=0;s<2;s++){
    double avg=0;
    for(int m=0;m<4;m++){for(int i=0;i<2;i++)score[s][m]+=M.u[s][m][i]/(1+av[i]);avg+=P[s][m]*score[s][m];}
    for(int m=0;m<4;m++)d[s][m]=.5*P[s][m]*(score[s][m]-avg);
   }
  }
  for(int t=0;t<K;t++){
   int s=U(rng)<.5;double r=U(rng);int m=0;while(m<3 && (r-=P[s][m])>0)m++;
   int a=0;for(int i=0;i<2;i++){int k=bit(m,i);pred[i][k]=sigmoid(M.h[i][k]);int x=U(rng)<pred[i][k];a+=i?x:2*x;}
   for(int i=0;i<2;i++){
    int k=bit(m,i);double u=env.u[s][a][i];realgrad[i][k]+=(bit(a,i)-pred[i][k])*(u-base[i][k])/K;
    newbase[i][k]+=u;nbase[i][k]++;
    if(e>=2500){sum[i]+=u;match+=bit(a,i)==k;reg[i][k]+=env.u[s][replaceBit(a,i,1-k)][i]-env.u[s][replaceBit(a,i,k)][i];}
   }
   if(learnPay){int n=++visits[s][a]; for(int i=0;i<2;i++)M.u[s][a][i]+=(env.u[s][a][i]-M.u[s][a][i])/n;}
   if(e>=2500){int n=a/2+a%2;units+=n;met+=n>=1+s;}
  }
  for(int s=0;s<2;s++)for(int m=0;m<4;m++)M.b[s][m]+=lrB*d[s][m];
  for(int i=0;i<2;i++)for(int k=0;k<2;k++){
   M.h[i][k]+=lrH*realgrad[i][k];if(nbase[i][k])base[i][k]=.8*base[i][k]+.2*newbase[i][k]/nbase[i][k];
   M.dual[i][k]=max(0.,M.dual[i][k]+.005*dev[i][k]);
  }
 }
 double n=20000,gap=0;for(int i=0;i<2;i++)gap=max(gap,(max(0.,reg[i][0])+max(0.,reg[i][1]))/n);
 printf("%d,%d,%.8f,%.8f,%.8f,%.8f,%.8f\n",seed,op,log1p(sum[0]/n)+log1p(sum[1]/n),match/(2*n),gap,units/n,met/n);
}
