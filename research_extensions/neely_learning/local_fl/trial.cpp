#include <algorithm>
#include <array>
#include <cmath>
#include <fstream>
#include <random>
using namespace std;
struct Mean {double sum=0; int n=0;};
using Table=array<array<Mean,2>,2>;
int main(){
 ofstream out("counts.csv");
 out<<"seed,period,shared,window,state,message,action,count\n";
 for(int seed=0;seed<48;++seed) for(int period:{100,500,2000}) for(int shared:{0,1}){
  double u[2][4][2],cost[2]={2,2.5};
  for(int s=0;s<2;s++) for(int a=0;a<4;a++){
   int total=a/2+a%2;
   double benefit=s?(total==2?7.:2.*total):5.*min(1,total);
   for(int i=0;i<2;i++)u[s][a][i]=3+benefit-cost[i]*(i?a%2:a/2);
  }
  double z[2]={},q[2][2]={},cached[2][4]={};
  int resp[2][4][4]={},counts[3][2][4][4]={};
  Table local[2]{},received[2]{};
  // Cost is estimated privately from own export measurements in both arms.
  Mean expense[2]{};
  mt19937 gen(seed+1001);uniform_real_distribution<double> uni(0.,1.);
  for(int t=0;t<100000;t++){
   double r[10];for(double &v:r)v=uni(gen);
   int s=r[0]<.5;
   if(t%period==0){
    // Snapshot the complete state-to-recommendation scoring rule, not just its response model.
    for(int state=0;state<2;state++){
     double score[4]={};
     for(int a=0;a<4;a++) for(int i=0;i<2;i++){
      score[a]+=z[i]*u[state][a][i];
      for(int k=0;k<2;k++){
       int alt=i?a/2*2+k:k*2+a%2;
       score[a]+=q[i][k]*(u[state][a][i]-u[state][alt][i]);
      }
     }
     for(int m=0;m<4;m++){
      double v=score[m],n=1;
      for(int a=0;a<4;a++){v+=resp[state][m][a]*score[a];n+=resp[state][m][a];}
      cached[state][m]=v/n;
     }
    }
    for(int i=0;i<2;i++){local[i]={}; received[i]={};}
   }
   // Every ten slots aggregate only the current policy version's benefit model.
   // Weighted averaging of fitted cell means equals pooling cell sums/counts.
   if(shared && t%10==0)for(int i=0;i<2;i++)received[i]=local[1-i];
   double eps=min(.2,2./sqrt(1.+t/10.));
   int msg=0;double best=-1e30;
   for(int j=0;j<4;j++){
    int m=(j+int(4*r[1]))%4;
    if(cached[s][m]>best+1e-10){best=cached[s][m];msg=m;}
   }
   if(r[2]<eps)msg=int(4*r[3]);
   int act=0;
   for(int i=0;i<2;i++){
    int m=i?msg%2:msg/2,choice=0;
    double bestv=-1e30;
    for(int j=0;j<2;j++){
     int k=(j+int(2*r[4+i]))%2;
     auto own=local[i][m][k],peer=received[i][m][k];
     int n=own.n+peer.n;
     double est=n?(own.sum+peer.sum)/n:9.;
     if(n && k && expense[i].n)est-=expense[i].sum/expense[i].n;
     if(est>bestv){bestv=est;choice=k;}
    }
    if(r[6+i]<eps)choice=int(2*r[8+i]);
    act+=i?choice:2*choice;
   }
   resp[s][msg][act]++;
   for(int i=0;i<2;i++){
    int m=i?msg%2:msg/2,k=i?act%2:act/2;
    double paid=k*cost[i],reward=u[s][act][i];
    local[i][m][k].sum+=reward-3+paid;local[i][m][k].n++;
    if(k){expense[i].sum+=paid;expense[i].n++;}
    double gamma=z[i]<=0?8.:clamp(1000./z[i]-1.,0.,8.);
    z[i]+=gamma-reward;
    for(int b=0;b<2;b++){
     int alt=i?act/2*2+b:b*2+act%2;
     q[i][b]=max(0.,q[i][b]+u[s][alt][i]-reward);
    }
   }
   counts[t<10000?0:t<80000?1:2][s][msg][act]++;
  }
  for(int w=0;w<3;w++)for(int s=0;s<2;s++)for(int m=0;m<4;m++)for(int a=0;a<4;a++)
   if(counts[w][s][m][a])out<<seed<<','<<period<<','<<shared<<','<<w<<','<<s<<','<<m<<','<<a<<','<<counts[w][s][m][a]<<'\n';
 }
}
