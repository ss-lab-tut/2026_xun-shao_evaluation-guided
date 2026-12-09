#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <random>
using namespace std;
constexpr int NMAX=8, AMAX=256, E=3125, K=32;
struct Mean{double sum=0;int n=0;void add(double x){sum+=x;n++;}double get(double init)const{return n?sum/n:init;}};
double value(int n,int s,int d){return s?4.*d/n+3.*(d==n):5.*min(d,n/2)/(n/2);}
double sigmoid(double x){return 1./(1.+exp(-x));}
int main(int argc,char**argv){
 int n=atoi(argv[1]),noise=atoi(argv[2]),mode=atoi(argv[3]),seed=atoi(argv[4]),A=1<<n;
 mt19937 rng(seed+9029);uniform_real_distribution<double> U(0,1);
 double b[2][AMAX]{},h[NMAX][2]{},dual[NMAX][2]{},avg[NMAX]{},base[NMAX][2]{},Bbase[2]{},qcost[NMAX]{};
 Mean obs[2][NMAX+1]{},cost[NMAX]{};
 int pop[AMAX]{};for(int a=0;a<A;a++)pop[a]=__builtin_popcount((unsigned)a);
 double known[2][NMAX+1]{},p=noise?.9:1.;
 for(int s=0;s<2;s++)for(int k=0;k<=n;k++){double ways=1.;for(int j=0;j<=k;j++){known[s][k]+=ways*pow(p,j)*pow(1-p,k-j)*value(n,s,j);ways*=double(k-j)/(j+1);}}
 double sum[NMAX]{},reg[NMAX][2]{},follow=0,met=0,highmet=0,highdays=0,provided=0,asked=0;
 for(int i=0;i<n;i++){avg[i]=base[i][0]=base[i][1]=5;qcost[i]=2+.5*i/(n-1);}
 for(int e=0;e<E;e++){
  double P[2][AMAX]{},cdf[2][AMAX]{},dh[NMAX][2]{},db[2][AMAX]{},dq[NMAX][2]{},av[NMAX]{},br[NMAX][2]{},bw[2]{},sumAdv[2]{};
  int nb[NMAX][2]{},ns[2]{};
  double response[NMAX][2]{};
  for(int i=0;i<n;i++)for(int m=0;m<2;m++)response[i][m]=sigmoid(h[i][m]+((mode==3||mode==4) && e<312 ? (m?4.:-4.)*(1.-e/312.):0.));
  for(int s=0;s<2;s++){
   double mx=*max_element(b[s],b[s]+A),z=0,c=0;
   for(int m=0;m<A;m++)z+=(P[s][m]=exp(b[s][m]-mx));
   for(int m=0;m<A;m++){P[s][m]/=z;cdf[s][m]=(c+=P[s][m]);}
  }
  for(int t=0;t<K;t++){
   int s=U(rng)<.5;double draw=U(rng);int m=min(A-1,(int)(lower_bound(cdf[s],cdf[s]+A,draw)-cdf[s]));
   int a=0,ok=0;double ci[NMAX]{};
   for(int i=0;i<n;i++){
    int mi=(m>>i)&1;double rr=U(rng),success=U(rng),price=U(rng);
    if((mode==2?mi!=0:rr<response[i][mi]))a|=1<<i;
    if(success<p)ok|=1<<i;
    ci[i]=qcost[i]+(noise?(price-.5):0.);
   }
   int k=pop[a],d=pop[a&ok],target=s?n:n/2;double g=value(n,s,d),score=0;
   bool startup=((mode==1||mode==3) && e<312)||mode==2;
   int scored=startup?m:a,sk=pop[scored];
   auto ben=[&](int count){return mode==2?known[s][count]:obs[s][count].get(7.);};
   for(int i=0;i<n;i++){
    int x=(a>>i)&1,mi=(m>>i)&1,y=(scored>>i)&1,del=(ok>>i)&1;
    double r=3+g-ci[i]*x,ec=mode==2?qcost[i]:cost[i].get(2.25);
    score+=(startup?3+ben(sk)-ec*y:r)/(1+avg[i]);
    int altK=sk+1-2*y;
    double delta=ben(altK)-ben(sk)-(1-2*y)*ec;
    if(!startup||mode==2)score-=dual[i][1-y]*delta;
    dq[i][1-x]+=(ben(k+1-2*x)-ben(k)-(1-2*x)*ec)/K;
    dh[i][mi]+=(x-response[i][mi])*(r-base[i][mi])/K;
    br[i][mi]+=r;nb[i][mi]++;av[i]+=r/K;
    if(e>=2500){
     sum[i]+=r;follow+=x==mi;int otherDelivered=d-x*del;
     reg[i][mi]+=value(n,s,otherDelivered+(1-mi)*del)-value(n,s,otherDelivered+mi*del)-(1-2*mi)*ci[i];
    }
   }
   double adv=(score-Bbase[s])/K;db[s][m]+=adv;sumAdv[s]+=adv;bw[s]+=score;ns[s]++;
   obs[s][k].add(g);
   for(int i=0;i<n;i++)if((a>>i)&1)cost[i].add(ci[i]);
   if(e>=2500){met+=d>=target;highdays+=s;highmet+=s && d>=target;provided+=d;asked+=pop[m];}
  }
  for(int s=0;s<2;s++){for(int m=0;m<A;m++)b[s][m]+=.6*(db[s][m]-P[s][m]*sumAdv[s]);if(ns[s])Bbase[s]=.8*Bbase[s]+.2*bw[s]/ns[s];}
  for(int i=0;i<n;i++){avg[i]=.95*avg[i]+.05*av[i];for(int m=0;m<2;m++){h[i][m]+=.6*dh[i][m];dual[i][m]=max(0.,dual[i][m]+.005*dq[i][m]);if(nb[i][m])base[i][m]=.8*base[i][m]+.2*br[i][m]/nb[i][m];}}
 }
 double w=0,gap=0;for(int i=0;i<n;i++){w+=log1p(sum[i]/20000);gap=max(gap,(max(0.,reg[i][0])+max(0.,reg[i][1]))/20000);}
 printf("%d,%d,%d,%d,%.8f,%.8f,%.8f,%.8f,%.8f,%.8f,%.8f\n",n,noise,mode,seed,w/n,follow/(n*20000),gap,met/20000,highmet/highdays,provided/20000,asked/20000);
}
