// Block-feedback learner of a memoryless exactly-one recommendation rule.
// Local learners estimate immediate net payoff and public context frequencies.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdlib>
#include <iostream>
#include <fstream>
#include <random>
using namespace std;
double table[2][11][2][2][2][2][2][5];
struct Home{
 double reward[16][2]={},freq[2][4]={},p[2][2]={},v[2][2]={},quality[16][2]={};
 int count[16][2]={};
 void plan(){
    double P[2][2],f[2][4];
    for(int z=0;z<2;z++){
     for(int t=0;t<2;t++) P[z][t]=(1+p[z][t])/(2+p[z][0]+p[z][1]);
     double total=4; for(double a:freq[z])total+=a;
     for(int j=0;j<4;j++)f[z][j]=(1+freq[z][j])/total;
    }
    for(int it=0;it<35;it++){
     double next[2][2]={};
     for(int x=0;x<2;x++)for(int z=0;z<2;z++)for(int j=0;j<4;j++){
      int s=8*x+4*z+j;
      for(int a=0;a<2;a++){
       int nx=!a&&(x||j/2);
       quality[s][a]=(count[s][a]?reward[s][a]/count[s][a]:2.6)+.95*(P[z][0]*v[nx][0]+P[z][1]*v[nx][1]);
      }
      next[x][z]+=f[z][j]*max(quality[s][0],quality[s][1]);
     }
     copy(&next[0][0],&next[0][0]+4,&v[0][0]);
    }
 }
};
int main(int argc,char** argv){
 int variant=argc>1?atoi(argv[1]):0;
 ifstream fin("scores.bin",ios::binary);fin.read((char*)table,sizeof(table));if(!fin)return 2;
 cout<<"cap,seed,manager,home,arm,late_w,late_follow,policy0,policy1\n";
 constexpr int K=11, blocks=600,len=500;
 for(double cap:{.98,1.05})for(int seed=0;seed<24;seed++)for(int b=0;b<2;b++)for(int h=0;h<2;h++){
  // For .98 the reference feasible grid maximizer is .75 (grid spacing .05 verified separately).
  mt19937 gen(53000+seed);uniform_real_distribution<double> unif;
  double debt[2][4]={}, sumScore[K][5]={}; // pooled across exchangeable homes
  double observed[K][2][2][2][2][4]={}; // z, own y, message, home id, actual joint action
  int z=0,x[2]={1,1};Home homes[2];int visits[K]={};double means[K]={};
  double late=0,follow=0;int fixed=cap<1?0:10,arm=0;
  // Learning menu spans q=.5 to 1, step .05. Fixed q=.75 or 1.
  fixed=cap<1?5:10;
  // Score whole stationary recommendation policies using the learned conditional response model.
  auto pick=[&](bool explore,int block){
   int chosen=0;double best=-1e99;
   for(int j=0;j<K;j++){
    if((variant&1)&&cap<1&&j>5)continue;
    if((variant&4)&&cap<1&&j>1)continue;
    double q=.5+.05*j,score=0;
    for(int i=0;i<2;i++)for(int zz=0;zz<2;zz++)for(int yy=0;yy<2;yy++)for(int m=0;m<2;m++){
      double pm=zz*(.25+.5*(yy?1-q:q));
      double weight=(zz?4./11:7./11)*.5*(m?pm:1-pm);
      if(!weight)continue;
      auto &cell=observed[j][zz][yy][m][i];
      int compliant=2*m+zz-m;double total=1;
      for(double n:cell)total+=n;
      for(int ab=0;ab<4;ab++){
       double prob=(cell[ab]+(ab==compliant))/total;
       auto &v=table[cap>1][j][zz][yy][m][ab/2][ab%2];
       double value=v[0];for(int g=0;g<4;g++)value-=debt[i][g]*v[g+1];
       score+=weight*prob*value;
      }
    }
    if(explore)score+=.02*sqrt(log(2.+block)/(visits[j]+1.));
    if(score>best){best=score;chosen=j;}
   }return chosen;
  };
  for(int block=0;block<blocks;block++){
   arm=b?pick(true,block):fixed;
   double inc[2][4]={};
   if(!b)arm=fixed;
   double w=0,ob=0;
   for(int t=0;t<len;t++){
    double u[9];for(double &vv:u)vv=unif(gen);
    int y[2]={u[0]<.5,u[1]<.5},m[2]={},a[2],s[2];
    if(z){int seller=y[0]==y[1]?int(u[2]<.5):((u[2]<.5+.05*arm)?y[0]:1-y[0]);m[seller]=1;}
    int nz=u[3]<(z?.65:.2);
    for(int i=0;i<2;i++){
     auto &home=homes[i];s[i]=8*x[i]+4*z+2*y[i]+m[i];
     if(h && t%100==0)home.plan();
     int greedy=home.quality[s[i]][1]>home.quality[s[i]][0];
     double eps=max(.015,.3/sqrt(1.+block/3.));
     a[i]=!h?m[i]:(u[4+i]<eps?int(u[6+i]<.5):greedy);
    }
    int C=a[0]+a[1];
    for(int i=0;i<2;i++){
     auto &home=homes[i];
     double gross=(a[i]?1+1.6*z-.15*C-(x[i]?.1:1.4):.35)-.125*C*C;
     int joint=2*a[i]+a[1-i];
     observed[arm][z][y[i]][m[i]][i][joint]++;
     auto &v=table[cap>1][arm][z][y[i]][m[i]][a[i]][a[1-i]];
     for(int g=0;g<4;g++)inc[i][g]+=v[g+1];
     double net=gross-cap*(a[i]!=m[i]);
     w+=gross;ob+=a[i]==m[i];
     if(variant&2){
      // Known payoff formula: own observed net payoff and own action identify C.
      // Evaluate the other action holding the other home fixed, without observing its SOC.
      for(int alt=0;alt<2;alt++){
       int cnt=C-a[i]+alt;
       double u=(alt?1+1.6*z-.15*cnt-(x[i]?.1:1.4):.35)-.125*cnt*cnt-cap*(alt!=m[i]);
       home.reward[s[i]][alt]+=u;home.count[s[i]][alt]++;
      }
     }else{home.reward[s[i]][a[i]]+=net;home.count[s[i]][a[i]]++;}
     home.freq[z][2*y[i]+m[i]]++;home.p[z][nz]++;
     x[i]=!a[i]&&(x[i]||y[i]);
    }
    z=nz;
   }
   // Training signal: reported aggregate gross welfare, plus observed mismatches.
   for(int i=0;i<2;i++)for(int g=0;g<4;g++)debt[i][g]=max(0.,debt[i][g]+.25*inc[i][g]/len);
   double score=w/len-2*(2-ob/len);
   means[arm]+=(score-means[arm])/++visits[arm];
   if(block>=480){late+=w/(120*len);follow+=ob/(240*len);}
  }
  arm=b?pick(false,blocks):fixed;
  cout<<cap<<','<<seed<<','<<b<<','<<h<<','<<arm<<','<<late<<','<<follow;
  for(auto &home:homes){home.plan();int bits=0;for(int s=0;s<16;s++)bits|=(home.quality[s][1]>home.quality[s][0])<<s;cout<<','<<bits;}cout<<'\n';
 }
}
