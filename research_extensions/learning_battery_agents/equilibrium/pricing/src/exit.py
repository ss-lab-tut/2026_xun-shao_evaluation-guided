"""Evaluate any permanent opt-out, ending BOTH preparation and evening service."""
from screen import *
carry=os.environ.get('CARRY')=='1'
split=carry or os.environ.get('SPLIT')=='1'
exe='cache/exit_roll' if carry else 'cache/exit_split' if split else 'cache/exit'
s=Path('cache/roll.cpp' if carry else 'cache/split.cpp' if split else 'cache/post.cpp').read_text()
s=s.replace('Log baseLog[N];','''Log baseLog[N];
struct Event{int t;double before,after,netincome;};
vector<Event> events[N];''')
s=s.replace('h.b+=.90;', 'events[i].push_back({d*48+t,h.b,h.b+.9,0});h.b+=.90;')
s=s.replace('h.b-=u;', 'if(!warm)events[i].push_back({d*48+t,h.b,h.b-u,u*(offer[k]-.05-h.margin)});h.b-=u;')
l=s.index('    auto output=')
s=s[:l].replace('worst','lowBalance')+r'''    int profitable=0,worst=-1,when=-1,initial=0,changes=0;
    double worstGain=0,meanGain=0,initialGain=0;
    for(int i=0;i<N;i++){
        double stop=0,g=0;
        for(int m=int(events[i].size())-1;m>=0;m--){
            const auto &ev=events[i][m];
            // Difference of stopping immediately and stopping after this event.
            double b0=ev.before,b1=ev.after,c0=0,c1=0;
            for(int r=ev.t+1;r<D*48 && fabs(b0-b1)>1e-11;r++){
                double x=net[r/48][r%48][i];
                charge(b0,x,price(r%48),c0);
                charge(b1,x,price(r%48),c1);
            }
            double delta=c1-c0+.4*(b0-b1)-ev.netincome;
            if(scheme==1 && fee>=1.18)assert(delta<1e-7);
            stop+=delta;
            if(stop>g)g=stop;
            if(stop>worstGain){worstGain=stop;worst=i;when=ev.t;}
            changes++;
        }
        initial+=(stop>1e-7);initialGain=max(initialGain,stop);
        profitable+=(g>1e-7);meanGain+=g/N;
    }
    cout<<y<<','<<seed<<','<<scheme<<','<<fee<<','<<credited<<','<<sends<<','<<failures<<','<<payout<<','<<changes<<','<<profitable<<','<<worstGain<<','<<meanGain<<','<<initial<<','<<initialGain<<','<<worst<<','<<when<<'\n';
}
int main(int argc,char**argv){
    int y=atoi(argv[1]),seed=atoi(argv[2]);scheme=atoi(argv[3]);fee=atof(argv[4]);
    init(y);world.build(seed);cout<<setprecision(14);focus=-1;limitActions=1;
    run({y,seed,0,9,128,2,100,0,2300},0,0);
}
'''
assert s.count('events[i].push_back')==2
if split:s=s.replace('h.b+.9,0}', 'h.b+.9,-.15}')
if carry:s=s.replace('int y=atoi(argv[1])','ceiling=2.36;rebate=.50;int y=atoi(argv[1])')
Path(exe+'.cpp').write_text(s)
subprocess.run(['g++','-O3','-std=c++17',exe+'.cpp','-o',exe],check=True)
def ex(job):return subprocess.check_output(list(map(str,[exe,*job]))).decode().strip()
fields[:]='year seed scheme price credit sends miss paid actions profitable maximum mean initial maxinitial worst time'.split()
write('exits_carry' if carry else 'exits_split' if split else 'exits',[(y,z,*o) for y in (11,12) for z in seeds[32:] for o in ([(1,1.18)] if carry else [(1,1.10),(1,1.18)] if split else [(0,0),(1,1.10),(1,1.18)])],ex)
