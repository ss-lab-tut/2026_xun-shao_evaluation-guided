"""Separate policy experiment. Budget deposited daily, up to a bounded unused amount carried."""
from screen import *
s=Path('cache/split.cpp').read_text()
s=s.replace('double fee;', 'double fee,ceiling;')
s=s.replace('double maxUse=0;', 'double cash=0,maxdiff=0,cumulative=0,worst=0;int extraDays=0;double maxUse=0;')
s=s.replace('double bank=1.65*total,','double allot=1.65*total,bank=allot+cash,')
s=s.replace('maxUse=max(maxUse,escrow/bank);','''maxUse=max(maxUse,escrow/bank);
            extraDays+=paid>allot+EPS;
            maxdiff=max(maxdiff,paid-allot);
            cumulative+=allot-paid;worst=min(worst,cumulative);
            cash=min(ceiling,max(0.,bank-paid));
            assert(cumulative+EPS>=cash);''')
s=s.replace('<<whole<<\',\'<<profit','<<whole<<\',\'<<profit<<\',\'<<ceiling<<\',\'<<extraDays<<\',\'<<maxdiff<<\',\'<<cumulative<<\',\'<<worst')
s=s.replace('assert(argc==11);','assert(argc==11);ceiling=atof(getenv("ROLL"));')
s=s.replace('constexpr double rebate=.50;', 'double rebate;').replace('assert(argc==11);','assert(argc==11);rebate=atof(getenv("REBATE"));')
Path('cache/roll.cpp').write_text(s)
subprocess.run(['g++','-std=c++17','-O3','cache/roll.cpp','-o','cache/roll'],check=True)
def call(job):
    y,seed,mode,price,rank,credit,cap=job
    cmd=['cache/roll',y,seed,0,0,profile(y),mode,price,1,rank,2300]
    return subprocess.check_output(list(map(str,cmd)),env=dict(os.environ,ROLL=str(cap),REBATE=str(credit))).decode().splitlines()[0]+','+str(credit)
fields.extend('roll extraDays excess balance minbalance rebate'.split())
# Store at most the value of 1, 2 or 4 kWh at the floor. Also check no carry.
opts=[(1,1.18,9,.5,r) for r in (0,1.18,2.36,4.72)]
opts.extend([(0,0,9,.65,2.36),(1,1.1,9,.5,2.36),(1,1.18,8,.5,2.36)])
write('carry',[(y,z,*o) for y in (11,12) for z in seeds[32:] for o in opts],call)
