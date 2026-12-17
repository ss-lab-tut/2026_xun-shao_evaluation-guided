// Voluntary policy layer. The independently audited reference sends no realized choice
// to the ranker. No household observes later commands when making a decision.
#include "common.h"
constexpr int R=6;
const char *labels[R]={"always","cash","cold","paired","pretrain","paired75"};
double diff[R][T],gap[R],worst[R],pay[R],lateGap[R];
int bad[R],skips[R],lateSkip[R],offers[R],lateOffer[R],coldCount[R];
double demo(int day,int time,int i,double b,double amount,double k,double factor){
    // Rehearse the first grant on each of the last 28 fully closed local days.
    // No actual grant or dispatch decision is used as a label.
    double avg=0;
    for(int lag=2;lag<=29;lag++){
        int start=(day-lag)*48+time,end=(day-lag+1)*48+33;
        double small=b-amount,big=b;
        double x=normal(i,small,start+1,end)-normal(i,big,start+1,end);
        double hold=x+U*(big-small);
        double reward=low*amount+factor*max(0.,hold+(cost-low)*amount);
        avg+=reward-k*amount-hold;
    }
    return avg/(28*amount);
}
void learn(int i){
    double k=.05+margin[i],b=initial[i],actual[R],score[R][4]={},delta[R]={};
    fill(actual,actual+R,b);int seen[R][4]={};
    mt19937 coin(seed+i*8121);
    for(int day=119;day<D;day++){
        Day h(day,i);int pre=day*48+33;
        bool buy=grant[pre][i]<0;
        int begin=day==119?day*48:pre;
        double ordinary=normal(i,b,begin,pre);
        double before=b;
        ordinary+=normal(i,b,pre,pre+1);
        if(buy)b+=.90;
        double refGrid[4]={},tmp=0;
        refGrid[0]=charge(b,net[day][34][i],price(34),tmp);ordinary+=tmp;
        if(!buy&&h.n==1){
            bool same[R];
            double B=b,base=ordinary+normal(i,B,h.start+1,h.end);
            for(int r=0;r<R;r++){
                same[r]=day==119||abs(actual[r]-before)<=1e-10;
                if(same[r]){actual[r]=B;continue;}
                double dc=normal(i,actual[r],pre,pre+1),E0=b;
                for(int j=0;j<4;j++){
                    double x=net[day][34+j][i],u=0;
                    double gr=j?charge(E0,x,price(34+j),u):refGrid[0];
                    diff[r][h.start+j]+=gr-charge(actual[r],x,price(34+j),dc);
                }
                dc+=normal(i,actual[r],h.start+4,h.end);
                delta[r]+=dc-base;
            }
            b=B;
            continue;
        }
        int j0=0;while(j0<4&&!h.w[j0])j0++;
        // Compute realized labels only after decisions. Index by the first received quantity.
        int state=j0==4?0:h.w[j0]-1;
        bool yes[R];bool tie=coin()&1;
        for(int r=0;r<R;r++){
            if(j0==4){yes[r]=true;continue;}
            offers[r]++;lateOffer[r]+=day>=315;
            double v=preB[h.start+j0][i],x=.25*h.w[j0];
            double &q=score[r][state];
            if(!seen[r][state]){
                coldCount[r]++;
                if(r>=4)q=demo(day,34+j0,i,v,x,k,r==5?.75:1.);
            }
            if(r==0)yes[r]=true;
            else if(r==1)yes[r]=low*x >= k*x+val(value[day][j0][i][1],v)-val(value[day][j0][i][1],v-x);
            else yes[r]=abs(q)<1e-12?tie:q>0;
            skips[r]+=!yes[r];lateSkip[r]+=(!yes[r]&&day>=315);
        }
        vector<Row>a(h.n);
        for(int code=0;code<h.n;code++){
            auto &z=a[code];
            for(int j=0;j<4;j++){z.q[j]=(code/h.stride[j])%(h.w[j]+1);z.x+=.25*z.q[j];}
            assert(h.simulate(b,i,z));
            z.g=a[0].c-z.c+(h.end==T?.4:U)*(z.b-a[0].b);
            z.R=max(0.,z.g+(cost-low)*z.x);
            for(int j=0;j<4;j++)if(z.q[j])z.R=max(z.R,a[code-h.stride[j]].R);
        }
        double ref=b;
        for(int j=0;j<4;j++){
            if(j)refGrid[j]=charge(ref,net[day][34+j][i],price(34+j),tmp);
            ref-=h.w[j]*.25;
        }
        for(int r=0;r<R;r++){
            double f=r==5?.75:1.,p0=low*h.size+f*a.back().R;
            if(j0<4){
                double signal=(p0-k*h.size-a.back().g)/h.size;
                if(r!=2||yes[r]){
                    score[r][state]+=.25*(signal-score[r][state]);
                    seen[r][state]++;
                }
            }
            double &v=actual[r];
            double dc=normal(i,v,begin,pre);
            bool took=buy&&v<EPS;dc+=normal(i,v,pre,pre+1);if(took)v+=.9;
            int code=0;
            for(int j=0;j<4;j++){
                double gr=charge(v,net[day][34+j][i],price(34+j),dc);
                int n=yes[r]?min(h.w[j],int(floor((v+EPS)*4))):0;
                code+=(h.w[j]-n)*h.stride[j];v-=.25*n;
                diff[r][h.start+j]+=refGrid[j]-gr-.25*(h.w[j]-n);
            }
            dc+=normal(i,v,h.start+4,h.end);
            double pe=low*(h.size-a[code].x)+f*(a.back().R-a[code].R);
            delta[r]+=p0-pe-k*a[code].x+dc-ordinary-a[0].c-.15*(buy-took);
            pay[r]+=pe+.5*took;
        }
        b=a[0].b;
    }
    for(int r=0;r<R;r++){
        double g=delta[r]+.4*(b-actual[r]);
        gap[r]+=g;worst[r]=max(worst[r],g);bad[r]+=g>1e-7;
        if(r!=5)assert(g>-1e-6);
    }
}
int main(int argc,char**argv){
    year=atoi(argv[1]);init(year);cout<<setprecision(14);
    while(cin>>seed>>ranker){
        memset(grant,0,sizeof grant);memset(diff,0,sizeof diff);
        for(int r=0;r<R;r++){gap[r]=worst[r]=pay[r]=0.;coldCount[r]=skips[r]=lateSkip[r]=bad[r]=offers[r]=lateOffer[r]=0;}
        ifstream f("cache/paths/"+to_string(year)+"_"+to_string(seed)+"_"+to_string(ranker));assert(f);string tag;
        while(f>>tag){
            int t,i;double x;
            if(tag=="H")f>>i>>initial[i]>>control[i]>>margin[i];
            if(tag=="S")f>>t>>tgt[t]>>slot[t];
            if(tag=="E"){f>>t>>i>>x>>preB[t][i];grant[t][i]=x<0?-1:lround(x*4);}
            if(tag=="U")f>>i>>referenceU[i];
            if(tag=="F")break;
        }
        for(int i=0;i<N;i++)learn(i);
        for(int r=0;r<R;r++){
            int miss=0;double credited=0;
            for(int d=119;d<D;d++){
                bool fail=false;
                for(int j=34;j<38;j++){
                    int t=d*48+j;double v=slot[t]+diff[r][t];
                    fail|=v+EPS<tgt[t];credited+=clamp(v,0.,tgt[t]);
                }
                miss+=fail;
            }
            cout<<year<<','<<seed<<','<<ranker<<','<<labels[r]<<','<<offers[r]<<','<<coldCount[r]<<','<<skips[r]<<','<<lateOffer[r]<<','<<lateSkip[r]<<','<<gap[r]<<','<<worst[r]<<','<<bad[r]<<','<<credited<<','<<miss<<','<<pay[r]<<'\n';
        }
        cout<<flush;
    }
}
