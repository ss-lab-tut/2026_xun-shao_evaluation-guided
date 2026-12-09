// Feedforward DQN and its hysteretic ablation. Inputs are one-hot private messages.
struct Net {
 double in[2][4]{}, out[2][4]{}, bias[2]{};
 double eval(int m,int a)const{
  double v=bias[a];for(int h=0;h<4;h++)v+=std::max(0.,in[m][h])*out[a][h];return v;
 }
 void update(int m,int a,double step){
  for(int h=0;h<4;h++){double x=in[m][h],w=out[a][h];
   if(x>0){out[a][h]+=step*x;in[m][h]+=step*w;}
  }
  bias[a]+=step;
 }
};
struct LocalDQN{
 struct Sample{int m,a,next;double r;};
 Net online,target; Sample replay[512]{}; int count=0,prevM=0,prevA=0;double prevR=0.;
 void init(std::mt19937 &rng){
  std::uniform_real_distribution<double> u(0.,1.);
  for(auto &row:online.in)for(double &x:row)x=.15+.35*u(rng);
  for(auto &row:online.out)for(double &x:row)x=.1*(2*u(rng)-1);
  target=online;
 }
 void observe(int t,int next,const unsigned ids[4],double ratio,bool fixed){
  if(!t)return;
  replay[count++%512]={prevM,prevA,next,prevR};
  if(count>=32 && t%8==0)for(int j=0;j<4;j++){
   const auto &e=replay[ids[j]%std::min(count,512)];
   const Net &reference=fixed?target:online;
   double td=e.r+.9*std::max(reference.eval(e.next,0),reference.eval(e.next,1))-online.eval(e.m,e.a);
   online.update(e.m,e.a,.015*(td<0?ratio:1.)*std::clamp(td,-1.,1.));
  }
  if(t%128==0)target=online;
 }
};
