#include <vector>
#include <algorithm>
#include <limits>
using namespace std;
// Exact DP for independent replies. q_i = probability of first-attempt positive,
// c_i = expected cost (including request) of contacting i. Transmission units.
extern "C" double solve(const double* prob,const double* c,int n,int k,int waves,double h,int* out){
 vector<double> S(n+1,1.),W(n+1),p(k,0.);
 p[0]=1;
 for(int i=0;i<n;++i){
    double z=prob[i],s=0;
    for(int j=k-1;j>=0;--j){
      p[j]=(1-z)*p[j]+(j ? z*p[j-1]:0.);
      s+=p[j];
    }
    S[i+1]=min(1.,s);
    W[i+1]=W[i]+c[i];
 }
 const double inf=numeric_limits<double>::infinity();
 vector<double> dp(n+1,inf),row(n+1,inf);
 vector<int> path((n+1)*(waves+1),0);
 dp[0]=0;double best=inf;int count=0;
 for(int r=1;r<=min(waves,n);++r){
    fill(row.begin(),row.end(),inf);
    auto fillset=[&](auto&& rec,int a,int b,int lo,int hi)->void{
      if(a>b)return;
      int j=(a+b)/2,i0=lo;
      for(int i=lo;i<=min(j-1,hi);++i){
          double v=dp[i]+S[i]*(W[j]-W[i]+h);
          if(v<row[j]){row[j]=v;i0=i;}
      }
      path[r*(n+1)+j]=i0;
      rec(rec,a,j-1,lo,i0);
      rec(rec,j+1,b,i0,hi);
    };
    fillset(fillset,r,n,r-1,n-1);
    dp.swap(row);
    if(dp[n]<best-1e-10){best=dp[n];count=r;}
 }
 int l=n;
 for(int r=count;r>=1;--r){out[r-1]=l;l=path[r*(n+1)+l];}
 return best;
}
