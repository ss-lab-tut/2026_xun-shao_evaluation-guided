#include "home.hpp"
#include <fstream>
#include <vector>
struct Group{double sell[2],v[2][2][2][2][8][5];};
struct Rule{Group g[2];double W,p;};
Rule rules[2][11];
struct Lot{double p;array<int,4> counts;};
int main(int argc,char**){
 bool m3=argc>1;
 vector<Lot> lot[2][5][5];
 if(m3)for(int c=0;c<2;c++){
  ifstream in(c?"lot1.8.txt":"lot1.66.txt");int a,b;Lot l;
  while(in>>a>>b>>l.p>>l.counts[0]>>l.counts[1]>>l.counts[2]>>l.counts[3])lot[c][a][b].push_back(l);
  if(lot[c][0][0].empty())return 3;
 }
 ifstream f("eight.bin",ios::binary);f.read((char*)rules,sizeof(rules));if(!f)return 2;
 cout<<"cap,seed,manager,home,arm,refW,pstar,frozen_W,frozen_follow,all_follow,late_W,late_follow\n";
 for(int c=0;c<2;c++)for(int seed=0;seed<16;seed++)for(int B=0;B<(m3?1:2);B++)for(int H=0;H<2;H++){
 double cap=c?1.8:1.66;int ref=0;
 for(int j=0;j<11;j++)if(rules[c][j].p<=cap&&rules[c][j].W>rules[c][ref].W)ref=j;
 mt19937 gen(95000+seed);uniform_real_distribution<double> unif;Home home[8];int x[8],z=0,visits[11]={},arm=0;fill(x,x+8,1);
 // Pool publicly observed responses within each exchangeable group.
 double obs[11][2][2][2][2][16]={},debt[2][4]={};
 double lateW=0,lateF=0,evalW=0,evalF=0;bool all=true;
 for(int block=0;block<660;block++){
  bool test=block>=600;
  if(!test||block==600){
   double best=-1e90;
   for(int j=0;j<11;j++){
    auto &r=rules[c][j];if(r.p>cap)continue;double score=0;
    for(int g=0;g<2;g++)for(int zz=0;zz<2;zz++)for(int y=0;y<2;y++)for(int m=0;m<2;m++){
     double py=g?.4:.6,pm=zz*r.g[g].sell[y],wt=(zz?4./11:7./11)*(y?py:1-py)*(m?pm:1-pm);
     if(wt<1e-12)continue;
     auto &cell=obs[j][g][zz][y][m];double tot=1;for(auto v:cell)tot+=v;
     for(int ab=0;ab<16;ab++){
      double prob=(cell[ab]+(ab==8*m+3*zz-m))/tot;
      auto &v=r.g[g].v[zz][y][m][ab/8][ab%8];double val=v[0];
      for(int k=0;k<4;k++)val-=debt[g][k]*v[1+k];
      score+=wt*prob*val;
     }
    }
    if(!test)score+=.02*sqrt(log(2.+block)/(1+visits[j]));if(score>best){best=score;arm=j;}
   }
   if(!B)arm=ref;
  }
  if(block==600){for(auto &h:home)h.plan();z=0;fill(x,x+8,1);
   for(int i=0;i<8;i++)for(int s=0;s<16;s++)if(H&&((s/4)%2||!(s%2)))all&=((home[i].quality[s][1]>home[i].quality[s][0])==(s%2));
  }
  double inc[2][4]={},w=0,ob=0;
  for(int t=0;t<500;t++){
   double mix=unif(gen);int y[8],m[8]={},s[8],a[8],C=0;pair<double,int> rank[8];
   int nz=unif(gen)<(z?.65:.2);
   for(int i=0;i<8;i++){y[i]=unif(gen)<(i<4?.6:.4);rank[i]={unif(gen)+(mix<arm*.1?y[i]:0),i};}
   sort(rank,rank+8);
   if(z&&m3){
    int l=y[0]+y[1]+y[2]+y[3],h=y[4]+y[5]+y[6]+y[7];double u=mix;
    auto counts=lot[c][l][h].back().counts;
    for(auto &entry:lot[c][l][h]){u-=entry.p;if(u<=0){counts=entry.counts;break;}}
    for(auto &v:rank){int i=v.second,type=2*(i/4)+y[i];if(counts[type]>0){m[i]=1;counts[type]--;}}
   }else if(z)for(int i=0;i<3;i++)m[rank[i].second]=1;
   for(int i=0;i<8;i++){
    auto &h=home[i];if(!test&&H&&t%100==0)h.plan();
    s[i]=8*x[i]+4*z+2*y[i]+m[i];double explore=unif(gen),randact=unif(gen);
    a[i]=H?((!test&&explore<max(.015,.3/sqrt(1.+block/3.)))?int(randact<.5):int(h.quality[s[i]][1]>h.quality[s[i]][0])):m[i];
    C+=a[i];
   }
   for(int i=0;i<8;i++){
    auto &h=home[i];int g=i/4;double gross=(a[i]?1+1.6*z-.3*C/8-(x[i]?(g?.15:.05):1.4):.35)-.5*C*C/64;
    if(!test){
     obs[arm][g][z][y[i]][m[i]][8*a[i]+C-a[i]]++;
     auto &v=rules[c][arm].g[g].v[z][y[i]][m[i]][a[i]][C-a[i]];
     for(int k=0;k<4;k++)inc[g][k]+=v[k+1];
     h.reward[s[i]][a[i]]+=gross-cap*(a[i]!=m[i]);h.count[s[i]][a[i]]++;
     h.freq[z][2*y[i]+m[i]]++;h.p[z][nz]++;
    }
    ob+=m[i]==a[i];w+=gross;x[i]=!a[i]&&(x[i]||y[i]);
   }
   z=nz;
  }
  if(!test){visits[arm]++;for(int g=0;g<2;g++)for(int k=0;k<4;k++)debt[g][k]=max(0.,debt[g][k]+.25*inc[g][k]/2000);}
  if(block>=480&&!test){lateW+=w/60000;lateF+=ob/480000;}
  if(block>=601){evalW+=w/29500;evalF+=ob/236000;}
 }
 cout<<cap<<','<<seed<<','<<B<<','<<H<<','<<(m3?-1:arm)<<','<<(m3?4.398904322380231:rules[c][ref].W)<<','<<(m3?1.6336514917562788:rules[c][arm].p)<<','<<evalW<<','<<evalF<<','<<all<<','<<lateW<<','<<lateF<<'\n';
 }
}
