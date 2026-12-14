#include <algorithm>
#include <array>
#include <cmath>
#include <fstream>
#include <iostream>
#include <numeric>
#include <random>
#include <vector>
using namespace std;
struct Rule{int quota;double alpha,w,pen,full[2][6],continuation[2][6];};
struct Home{
 double avg[48][2]={},next[6][2]={};int cnt[48][2]={},nv[6]={};int prev=-1,py=0,pm=0;
 // next[e][x] learns the pre-decision continuation by sampling the next context,
 // for both hypothetical charge states; reward is learned only for the executed action.
 double q(int e,int x,int y,int m,int a)const{
   int s=x*24+e*4+y*2+m;
   return (cnt[s][a]?avg[s][a]:2.)+.95*next[e][!a&&(x||y)];
 }
 void visit(int e,int y,int m){
  if(prev>=0){int k=++nv[prev];double eta=min(1.,4./pow(k,.65));
    for(int x=0;x<2;x++){double val=max(q(e,x,y,m,0),q(e,x,y,m,1));next[prev][x]+=eta*(val-next[prev][x]);}}
  prev=e;
 }
 void update(int e,int x,int y,int m,int a,double u){int s=x*24+e*4+y*2+m;avg[s][a]+=(u-avg[s][a])/++cnt[s][a];}
};
struct Meter{
 double days=0,w=0,ob=0,empty=0,over=0,match=0; vector<int> bad;
 Meter(int n):bad(n){}
};
int main(int argc,char**argv){
 int n=atoi(argv[1]),cor=atoi(argv[2]),S=atoi(argv[3]),k=n*3/8;
 ifstream f("env"+to_string(n)+"_"+to_string(cor)+".txt");
 double high,z0,z1,stick,wm[3],py[3][2]; f>>high>>z0>>z1>>stick;
 for(auto &v:wm)f>>v;for(auto &v:py)for(double &a:v)f>>a;
 Rule rules[15];for(auto &r:rules){double q;f>>q>>r.alpha>>r.w>>r.pen;r.quota=lround(q);if(r.quota<1||r.quota>=n/2||r.w<.1*n||r.pen<.7)return 5;for(int g=0;g<2;g++){for(auto &v:r.full[g])f>>v;for(auto &v:r.continuation[g])f>>v;}}
 if(!f)return 2;
 int trace[365][300];ifstream tr("trace.txt");for(auto &r:trace)for(auto &v:r)tr>>v;if(!tr)return 3;
 cout<<"N,weather,seed,cap,B,H,horizon,test,arm,ref_W,rule_W,pstar,W,follow,all_table,actual_quota,empty_sales,above_quota,clean_homes\n";
 ofstream policies("pol"+to_string(n)+"_"+to_string(cor)+".txt");
 for(int seed=0;seed<S;seed++)for(double cap:{1.15,1.35})for(int mode=0;mode<4;mode++){
  // B=0 holds best certified rule fixed; H=0 is a literal follower.
  bool B=mode&2,H=mode&1;int ref=-1;
  for(int j=0;j<15;j++)if(rules[j].pen<=cap&&(ref<0||rules[j].w>rules[ref].w))ref=j;
  if(ref<0)return 4;
  mt19937 pop(9401+seed);vector<int> ids;
  for(int g=0;g<2;g++){vector<int> pool(g?149:150);iota(pool.begin(),pool.end(),g?151:1);shuffle(pool.begin(),pool.end(),pop);ids.insert(ids.end(),pool.begin(),pool.begin()+n/2);}
  vector<Home> home(n);vector<int> x(n,1),y(n),m(n),a(n);vector<double> u(n),ex(n),er(n);vector<pair<double,int>> order(n);
  int z=0,w=0,arm=ref,t=0;double debt[2][4]={},est[15][9]={};int visits[15]={};
  auto pick=[&](bool explore){if(!B)return ref;int best=ref;double mx=-1e80;
   for(int j=0;j<15;j++)if(rules[j].pen<=cap){
    double score=(rules[j].w/n+visits[j]*est[j][0])/(1+visits[j]);
    for(int g=0;g<2;g++)for(int b=0;b<4;b++)score-=debt[g][b]*est[j][1+4*g+b];
    if(explore)score+=.04*sqrt(log(2.+t/64)/(1+visits[j]));
    if(score>mx){best=j;mx=score;}
   }return best;};
  mt19937 train(10001+seed);uniform_real_distribution<double> U;
  auto step=[&](mt19937 &rng,bool learning,int realday,Meter *meter,double *block){
    int nz=U(rng)<(z?z1:z0);double r=U(rng),refresh=U(rng);
    if(refresh>=stick)w=r<wm[0]?0:(r<wm[0]+wm[1]?1:2);
    double mix=U(rng);double sy=0;
    for(int i=0;i<n;i++){int g=i/(n/2);double draw=U(rng);
     y[i]=realday<0?draw<py[w][g]:trace[realday][ids[i]];sy+=y[i];u[i]=U(rng);ex[i]=U(rng);er[i]=U(rng);}
    if(realday>=0){z=trace[realday][0];w=0;for(int j=1;j<3;j++)if(abs(sy/n-(py[j][0]+py[j][1])/2)<abs(sy/n-(py[w][0]+py[w][1])/2))w=j;}
    int e=2*w+z;auto &rule=rules[arm];
    fill(m.begin(),m.end(),0);
    for(int i=0;i<n;i++)order[i]={u[i]+(mix<rule.alpha?y[i]:0),i};
    if(z)for(int g=0;g<2;g++){
     auto b=order.begin()+g*(n/2);int count=g?k-rule.quota:rule.quota;
     nth_element(b,b+count,b+n/2);for(auto it=b;it!=b+count;it++)m[it->second]=1;
    }
    int C=0;
    for(int i=0;i<n;i++){auto &h=home[i];if(H&&learning)h.visit(e,y[i],m[i]);
     bool greedy=h.q(e,x[i],y[i],m[i],1)>h.q(e,x[i],y[i],m[i],0);
     a[i]=H?(learning&&ex[i]<max(.015,.3/sqrt(1.+t/1500.))?er[i]<.5:greedy):m[i];C+=a[i];}
    double share=double(C)/n,pr=z?high:1;
    if(meter){meter->days++;meter->over+=C>k*z;meter->match+=C==k*z;}
    for(int i=0;i<n;i++){
     int g=i/(n/2);double deg=g?.15:.05;
     double gross=(a[i]?pr-.3*share-(x[i]?deg:1.4):.35)-.5*share*share;
     if(learning&&H)home[i].update(e,x[i],y[i],m[i],a[i],gross-cap*(a[i]!=m[i]));
     if(meter){meter->w+=gross;meter->ob+=a[i]==m[i];meter->empty+=a[i]&&!x[i];meter->bad[i]+=a[i]!=m[i];}
     if(block){double full=rule.full[g][e];
      block[0]+=((a[i]?pr-.3*share-(full*deg+(1-full)*1.4):.35)-.5*share*share)/n;
      for(int sx=0;sx<2;sx++){double v[2];
       for(int alt=0;alt<2;alt++){double frac=double(C-a[i]+alt)/n;
        v[alt]=(alt?pr-.3*frac-(sx?deg:1.4):.35)-.5*frac*frac-cap*(alt!=m[i])+(!alt&&(sx||y[i]))*rule.continuation[g][e];}
       block[1+4*g+2*sx+m[i]]+=(sx?full:1-full)*(v[1-a[i]]-v[a[i]])/(n/2);}
     }x[i]=!a[i]&&(x[i]||y[i]);
    }z=nz;
  };
  double block[9]={};int used=0;
  for(t=0;t<32768;t++){
   if(!used)arm=pick(true);
   step(train,true,-1,nullptr,block);used++;
   if(used==64){visits[arm]++;for(int j=0;j<9;j++){
    double val=block[j]/64;est[arm][j]+=(val-est[arm][j])/visits[arm];if(j)debt[(j-1)/4][(j-1)%4]=max(0.,debt[(j-1)/4][(j-1)%4]+.25*val);
    block[j]=0;}used=0;}
   if(t+1!=365&&t+1!=3650&&t+1!=32768)continue;
   int oldarm=arm,oldz=z,oldw=w;auto oldx=x;arm=pick(false);
   int clean=0;for(auto &h:home){bool ok=true;for(int e=0;e<6;e++)for(int sx=0;sx<2;sx++)for(int yy=0;yy<2;yy++)for(int mm=0;mm<=(e%2);mm++)
    ok&=!H||((h.q(e,sx,yy,mm,1)>h.q(e,sx,yy,mm,0))==mm);clean+=ok;}
   if(cor){policies<<seed<<' '<<cap<<' '<<int(B)<<' '<<int(H)<<' '<<t+1<<' '<<arm;
    for(int i=0;i<n;i++){unsigned long long mask=0;
     for(int sx=0;sx<2;sx++)for(int e=0;e<6;e++)for(int yy=0;yy<2;yy++)for(int mm=0;mm<2;mm++){
      int key=sx*24+e*4+yy*2+mm;
      if(H?(home[i].q(e,sx,yy,mm,1)>home[i].q(e,sx,yy,mm,0)):bool(mm))mask|=1ULL<<key;
     }policies<<' '<<ids[i]<<' '<<mask;
    }policies<<'\n';}
   for(int test=0;test<2;test++){mt19937 rng(72155+seed);fill(x.begin(),x.end(),1);z=w=0;Meter met(n);
    int days=test?120:3100;for(int day=0;day<days;day++)step(rng,false,test?245+day:-1,day>=(test?30:100)?&met:nullptr,nullptr);
    cout<<n<<','<<cor<<','<<seed<<','<<cap<<','<<B<<','<<H<<','<<t+1<<','<<test<<','<<arm<<','<<rules[ref].w<<','<<rules[arm].w<<','<<rules[arm].pen<<','<<met.w/met.days<<','<<met.ob/(met.days*n)<<','<<clean<<','<<met.match/met.days<<','<<met.empty/(met.days*n)<<','<<met.over/met.days<<','<<count(met.bad.begin(),met.bad.end(),0)<<'\n';
   }arm=oldarm;x=oldx;z=oldz;w=oldw;
  }
 }
}
