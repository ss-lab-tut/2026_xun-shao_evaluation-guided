#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <random>
#include "learner.hpp"
using namespace std;
constexpr int Max=16,T=100000;
struct Mean{double sum=0;int count=0;void add(double x){sum+=x;count++;}double get(double fallback)const{return count?sum/count:fallback;}};
double benefit(int n,int high,int deliveries){
 int target=high?n:n/2;
 if(!high)return 5.*min(deliveries,target)/target;
 return 4.*deliveries/n+3.*(deliveries>=target);
}
int main(int argc,char **argv){
 int n=atoi(argv[1]),noise=atoi(argv[2]),seed=atoi(argv[3]),mode=atoi(argv[4]);
 mt19937 gen(seed+12021);uniform_real_distribution<double> U(0,1);
 Mean b[2][Max+1]{},c[Max]{},home[Max][2][2]{};
 double z[Max]{},q[Max][2]{},known[2][Max+1]{},p=noise?.9:1.;
 for(int k=0;k<=n;k++)for(int s=0;s<2;s++){
  double ways=1.;for(int j=0;j<=k;j++){
   known[s][k]+=ways*pow(p,j)*pow(1-p,k-j)*benefit(n,s,j);
   ways*=double(k-j)/(j+1);
  }
 }
 double util[Max]{},alt[Max][2]{},follow=0,delivered=0,met=0;
 std::mt19937 replayRng(seed+240031); LocalDQN learners[Max];
 for(int i=0;i<n;i++)learners[i].init(replayRng);
 for(int t=0;t<T;t++){
  unsigned ids[4]{};if(mode>=4 && t%8==0)for(auto &v:ids)v=replayRng();
  int s=U(gen)<.5;double re=U(gen);unsigned randomMask=gen()&((1u<<n)-1);
  int start=int(U(gen)*n);
  double eps=min(.2,2./sqrt(1.+t/10.)), B[Max+1],cost[Max],sumZ=0;
  for(int k=0;k<=n;k++)B[k]=mode==0?known[s][k]:b[s][k].get(7.);
  for(int i=0;i<n;i++){cost[i]=mode==0?2.+.5*i/(n-1):c[i].get(2.25);sumZ+=z[i];}
  static unsigned snapshot[2]{};
  unsigned msg=0;double maxScore=-1e100;
  for(int stateLoop=0;stateLoop<((mode==7 || mode==8)?(t%128==0?2:0):1);stateLoop++){
   int planState=(mode==7 || mode==8)?stateLoop:s;
   for(int k=0;k<=n;k++)B[k]=mode==0?known[planState][k]:b[planState][k].get(7.);
   msg=0;maxScore=-1e100;
   for(int k=0;k<=n;k++){
   double up=k<n?B[k+1]-B[k]:0.,down=k?B[k]-B[k-1]:0.;
   double val=sumZ*B[k];array<pair<double,int>,Max> order;
   for(int j=0;j<n;j++){int i=(start+j)%n;
    double idle=q[i][1]*(cost[i]-up);
    val+=idle;order[j]={-z[i]*cost[i]+q[i][0]*(down-cost[i])-idle,j};
   }
   sort(order.begin(),order.begin()+n,[](auto a,auto b){return a.first!=b.first?a.first>b.first:a.second<b.second;});
   unsigned mask=0;for(int j=0;j<k;j++){val+=order[j].first;mask|=1u<<((start+order[j].second)%n);}
   if(val>maxScore+1e-10){maxScore=val;msg=mask;}
  }
   snapshot[planState]=msg;
  }
  if(mode==7 || mode==8)msg=snapshot[s];
  // Same recommendation exploration in all arms, including the obeying reference.
  if(re<eps)msg=randomMask;
  unsigned action=0,success=0;double actualCost[Max];
  for(int i=0;i<n;i++){
   int m=(msg>>i)&1;double tie=U(gen),explore=U(gen),pick=U(gen),ok=U(gen),shock=U(gen);
   actualCost[i]=2.+.5*i/(n-1)+(noise?.5*(2*shock-1):0);
   int a=m;
   if(mode!=0){
    auto h0=home[i][m][0],h1=home[i][m][1];
    double v0=h0.get(11.),v1=h1.get(11.);
    a=v1==v0?tie<.5:v1>v0;
    if(t<10000 && (mode==2 || mode==3)){
     a=m;
     if(mode==2 && h0.count && h1.count){
      double buffer=10.*sqrt(.5*log(2.+t)*(1./h0.count+1./h1.count));
      if((m?v0-v1:v1-v0)>buffer)a=1-m;
     }
    }
    if(mode>=4){
     auto &L=learners[i]; L.observe(t,m,ids,mode==5?.2:1.,mode!=6 && mode!=8 && mode!=10);
     double diff=L.online.eval(m,1)-L.online.eval(m,0);
     a=diff==0?tie<.5:diff>0;
    }
    // Train DQN throughout; only its exploitation decision is scaffolded at startup.
    if((mode==9 || mode==10) && t<10000){
     auto own=home[i][m][m],other=home[i][m][1-m];
     a=m;
     if(own.count && other.count && other.get(0)-own.get(0)>10.*sqrt(.5*log(2.+t)*(1./own.count+1./other.count)))a=1-m;
    }
    if(explore<eps)a=pick<.5;
   }
   action|=unsigned(a)<<i;if(ok<p)success|=1u<<i;
  }
  int k=__builtin_popcount(action),d=__builtin_popcount(action&success);
  double common=benefit(n,s,d);b[s][k].add(common);
  if(t>=80000){delivered+=d;met+=d>=(s?n:n/2);}
  for(int i=0;i<n;i++){
   int a=(action>>i)&1,m=(msg>>i)&1,ok=(success>>i)&1;
   double r=3+common-a*actualCost[i];home[i][m][a].add(r);
   if(mode>=4){learners[i].prevM=m;learners[i].prevA=a;learners[i].prevR=r/10.;}if(a)c[i].add(actualCost[i]);
   double gamma=z[i]<=0?10.:clamp(1000./z[i]-1.,0.,10.);
   z[i]+=gamma-r;
   // Counterfactual differences use the same expected model on both sides.
   // The equal-action difference is identically zero even under noise.
   int other=1-a,k2=k+other-a;
   double ba=mode==0?known[s][k]:b[s][k].get(7.);
   double bb=mode==0?known[s][k2]:b[s][k2].get(7.);
   q[i][other]=max(0.,q[i][other]+bb-ba-(other-a)*(mode==0?cost[i]:c[i].get(2.25)));
   if(t>=80000){
    util[i]+=r;follow+=a==m;
    int others=d-a*ok;
    alt[i][m]+=benefit(n,s,others+(1-m)*ok)-benefit(n,s,others+m*ok)-(1-2*m)*actualCost[i];
   }
  }
 }
 double W=0,gap=0;for(int i=0;i<n;i++){W+=log1p(util[i]/20000);gap=max(gap,(max(0.,alt[i][0])+max(0.,alt[i][1]))/20000);}
 printf("%d,%d,%d,%d,%.9f,%.9f,%.9f,%.9f,%.9f\n",n,noise,seed,mode,W/n,follow/(n*20000),gap,delivered/20000,met/20000);
}
