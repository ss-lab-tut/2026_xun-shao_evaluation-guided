// Use the shadow state only. All updates read observations available by the relevant slot.
int cen,home,allowance,ignoredTo[N],callsOmitted,flags,nbTx,nhour,sel[3],usedState[3][3];
double fixedM[N],fixedP[N],weekUse[N],Qval[3][3],errorV[2],errorQ[3];
int pick,st,oldTx,reportedV,zeroUse,falseSkip;
mt19937 learner;
int pickAction(int day,int state){
    int a=0;
    for(int k=1;k<3;k++)if(Qval[state][k]>Qval[state][a]+1e-10)a=k;
    if(learner()/4294967296. < .04+.32*exp(-(day-119.)/65))a=learner()%3;
    sel[a]++;usedState[state][a]++;return a;
}
int dayState(double target,double cash){return target<=8?0:cash<1.?1:2;}
void report(int d,int t,int i,double b,int packets,bool received){
    if(d<119||t>=37||!packets||home==0)return;
    int alg=home;
    // RL chooses how the operator reads the same packet. All modes have identical bit budget.
    const int a0=count3;
    int base=local;local=alg==1||alg==3?1:(alg==4||alg==6?2:3);
    sendReport(d,t,i,b,packets,received);local=base;
    if(!received)return;
    double r=reported[i]; int at=d*48+t,span=37-t;
    if(alg<=2)return;
    bool halt=false;
    if(span>=2 && r==0){
        if(alg==3)halt=(b<.25-EPS && net[d][t][i]<=0);
        else{
            // Probability that the battery can supply >=.25 kWh at ANY later slot,
            // conditional on no extra dispatch. Compare history average and local analogues.
            double yes=0,sw=0;
            for(int k=1;k<=28;k++){
                double v=b,w=1;
                if(alg!=4&&alg!=6){
                    double sq=0;
                    for(int z=0;z<4;z++)sq+=pow(net[d-k][t-z][i]-net[d][t-z][i],2)/(z+1.);
                    w=1./(.02+sq);
                }
                bool can=false;
                for(int j=1;j<=span;j++){
                    double x=net[d-k][t+j][i],tmp=0;
                    charge(v,x,price(t+j),tmp);
                    can|=x<=0 && min(v,1.5+x)+EPS>=.25;
                }
                sw+=w;yes+=w*can;
            }
            halt=yes<.10*sw;
        }
        if(halt){ignoredTo[i]=at+span;flags++;}
    }
    // 8 symbols in total: silence, one-slot zero, .25/.50/.75/1, plus two intermediate scores.
    // Opportunity value of the next tranche at current information (not a settlement input).
    if(r>0 && (alg==6||alg==7||alg==8||alg==9)){
        double u=min(b,r),mc=0;
        if(u>EPS){
            const auto *v=value[d][t-34][i][alg==6?0:1];
            mc=clamp((val(v,b)-val(v,b-u))/u,0.,.95);
        }
        double x=r*(1.-.50*mc/.95);
        static double grid[]={.125,.25,.375,.5,.75,1.};
        r=.125;for(double z:grid)if(abs(z-x)<abs(r-x))r=z;
        reported[i]=r;
    }
}
