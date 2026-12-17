"""Instrument the existing simulator. No replacement of its ranking or battery model."""
from pathlib import Path
s=Path('../src/restore.cpp').read_text()
def sub(old,new):
    global s
    assert s.count(old)==1
    s=s.replace(old,new)
sub('void run(Config cfg,ostream& out,ostream& people){','''void run(Config cfg,int first,int second){
    double credited=0,whole=0,payout=0,profit=0,pre=0,port[2]={};
    int sends=0,failures=0;''')
sub('                if(heard){','''                if(in && !warm && (i==11 || i==243)){
                    int policyA=(i==11?first:second);
                    if(policyA==1&&k==0)q=0;
                    if(policyA==2)q=step*floor((available[i]+EPS)/step);
                    if(policyA==3)q=0;
                }
                if(heard){''')
a=s.index('            if(d>=119)out<<')
b=s.index('        for(auto &h:a){\n            h.failDebt',a)
s=s[:a]+'''            if(!warm){credited+=credit;sends+=req+reply+grants+ack;}
        }
        if(d>=119){
            failures+=(nmiss>0);if(!nmiss)whole+=total;
            payout+=paid;pre+=extra;sends+=prepTx;
        }
'''+s[b:]
s=s[:s.index('        people<<i')]+'''        double ui=h.earned-h.wear-h.bill+h.normal+.4*(end-initDiff[i]);
        profit+=ui;
        if(i==11||i==243)port[i==243]=ui;
    }
    cout<<y<<','<<seed<<','<<Mode<<','<<first<<','<<second<<','<<port[0]<<','<<port[1]<<','<<credited<<','<<whole<<','<<sends<<','<<failures<<','<<payout<<','<<profit<<','<<pre<<'\\n';
}
int main(int argc,char**argv){
    assert(argc>=6);int y=atoi(argv[1]),seed=atoi(argv[2]),m=atoi(argv[3]),start=atoi(argv[4]),end=atoi(argv[5]);
    init(y);world.build(seed);
    cout<<setprecision(14);
    for(int code=start;code<end;code++)run({y,seed,1,m,128,2,100,0,2300},code/4,code%4);
}
'''
Path('cache/game.cpp').write_text(s)
