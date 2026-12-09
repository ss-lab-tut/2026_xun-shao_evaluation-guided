// Two-player recommendation games, Neely section V plus a response-model ablation.
#include <algorithm>
#include <array>
#include <cmath>
#include <fstream>
#include <random>
#include <string>
using namespace std;
constexpr int K=6, T=100000, SAMPLES=288;
struct Cell {double sum=0; int count=0;};
int main(int argc,char **argv){
 const double V=argc>1?stod(argv[1]):1000.;
 const bool negative=argc>2 && string(argv[2])=="negative";
 bool release=argc>3; bool default_only=release && string(argv[3])=="default";
 ofstream out(default_only?(negative?"default_negative.csv":"default.csv"):release?(negative?"release_negative.csv":"release.csv"):(negative?"negative.csv":"counts.csv"));
 out<<"game,seed,operator_learns,homes_learn,window,state,message,action,count\n";
 for(int game=1;game<2;++game) for(int seed=0;seed<(negative?48:SAMPLES);++seed)
 for(int B=3;B<4;++B) for(int H=default_only?5:release?4:1;H<=(default_only?5:release?4:3);++H){
  const int n0=game?2:3, n=n0*2;
  double u[2][K][2]={}, maxu[2]={}, weight[2]={game?1.:10.,1.};
  int coord[K][2]={};
  for(int a=0;a<n;++a){
   int x=a/2,y=a%2;coord[a][0]=x;coord[a][1]=y;
   double p[6]={2,5,4,2,3,5},q[6]={50,1,2,4,3,0};
   for(int s=0;s<(game?2:1);++s){
    double benefit=s?(x+y==2?7.:2.*(x+y)):5.*min(1,x+y);
    u[s][a][0]=game?3.+benefit-2.*x:p[a];
    u[s][a][1]=game?(negative?10.:3.)+benefit-(negative?9.:2.5)*y:q[a];
    for(int i=0;i<2;++i)maxu[i]=max(maxu[i],u[s][a][i]);
   }
  }
  auto dev=[](int a,int i,int k){return i?a/2*2+k:k*2+a%2;};
  double Z[2]={},Q[2][3]={};Cell rewards[2][3][3]={};
  Cell fitted[2][K][2]={};
  int resp[2][K][K]={}, totals[2][K]={},counts[3][2][K][K]={};
  mt19937 gen(seed+1001);uniform_real_distribution<double> unif(0.,1.);
  for(int t=0;t<T;++t){
   // Exogenous state, tie breaks and exploration use paired draws in every arm.
   double r[10];for(double &v:r)v=unif(gen);
   int s=game && r[0]<.5; double score[K]={};
   auto estimate=[&](int a,int i){
    if(B!=3)return u[s][a][i];
    Cell v=fitted[s][a][i];
    return v.count?v.sum/v.count:8.;
   };
   for(int a=0;a<n;++a)for(int i=0;i<2;++i){
    score[a]+=Z[i]*estimate(a,i);
    for(int k=0;k<(i?2:n0);++k)score[a]+=Q[i][k]*(estimate(a,i)-estimate(dev(a,i,k),i));
   }
   int msg=0;double best=-1e30;
   for(int j=0;j<n;++j){
    int m=(j+int(n*r[1]))%n;double v=score[m];
    if(B==1){
     double sum=score[m]; // one pseudo-observation of compliance
     for(int a=0;a<n;++a)sum+=resp[s][m][a]*score[a];
     v=sum/(1.+totals[s][m]);
    }
    if(v>best+1e-10){msg=m;best=v;}
   }
   double eps=min(.2,2./sqrt(1.+t/10.));
   if(B && r[2]<eps)msg=int(n*r[3]);
   // Negative control always asks both; home 2 loses even on a pivotal export.
   if(negative)msg=3;
   int action=0;
   for(int i=0;i<2;++i){
    int m=coord[msg][i],num=i?2:n0,k=m;
    if(H){
     k=int(num*r[4+i]);double vmax=-1e30;
     for(int j=0;j<num;++j){
      int b=(j+(H==2?m:int(num*r[4+i])))%num;auto v=rewards[i][m][b];
      double avg=v.count?v.sum/v.count:maxu[i]+1;
      if(avg>vmax){vmax=avg;k=b;}
     }
     if(H==3 || (H==4 && t<10000)){
      // Use the recommended action as a reference. Deviate on exploitation
      // only when the local empirical advantage exceeds an uncertainty buffer.
      const auto &obey=rewards[i][m][m], &other=rewards[i][m][1-m];
      k=m;
      if(obey.count && other.count){
       double advantage=other.sum/other.count-obey.sum/obey.count;
       double scale=negative && i==1?16.:10.;
       double buffer=scale*sqrt(.5*log(2.+t)*(1./obey.count+1./other.count));
       if(advantage>buffer)k=1-m;
      }
     }
     if(H==5 && t<10000)k=m;
     if(r[6+i]<eps)k=int(num*r[8+i]);
    }
    action+=i?k:2*k;
   }
   resp[s][msg][action]++;totals[s][msg]++;
   for(int i=0;i<2;++i){
    auto &obs=fitted[s][action][i];obs.sum+=u[s][action][i];obs.count++;
    double gamma=Z[i]<=0?maxu[i]:clamp(V*weight[i]/Z[i]-1.,0.,maxu[i]);
    Z[i]+=gamma-u[s][action][i];
    for(int k=0;k<(i?2:n0);++k)Q[i][k]=max(0.,Q[i][k]+estimate(dev(action,i,k),i)-u[s][action][i]);
    auto &v=rewards[i][coord[msg][i]][coord[action][i]];v.sum+=u[s][action][i];v.count++;
   }
   counts[t<10000?0:t<80000?1:2][s][msg][action]++;
  }
  for(int w=0;w<3;++w)for(int s=0;s<(game?2:1);++s)for(int m=0;m<n;++m)for(int a=0;a<n;++a)
  if(counts[w][s][m][a])out<<game<<','<<seed<<','<<B<<','<<H<<','<<w<<','<<s<<','<<m<<','<<a<<','<<counts[w][s][m][a]<<'\n';
 }
}
