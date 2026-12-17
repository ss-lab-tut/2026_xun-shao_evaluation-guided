"""Check one deployment per year with all 256 strategic sites, ex-post only."""
from pathlib import Path
import subprocess, numpy as np
s=Path('cache/game.cpp').read_text().replace('void run(Config cfg,int first,int second){','''int policies[N]={},focus=0;
void run(Config cfg,int first,int second){''')
s=s.replace('(i==11 || i==243)','true').replace('int policyA=(i==11?first:second);','int policyA=policies[i];')
s=s.replace('if(i==11||i==243)port[i==243]=ui;', 'if(i==focus)port[0]=ui;')
s=s[:s.index('    cout<<y<<')]+'''    cout<<y<<','<<seed<<','<<focus<<','<<policies[focus]<<','<<port[0]<<','<<credited<<','<<sends<<','<<failures<<','<<payout<<'\\n';
}
int main(int argc,char**argv){
 int y=atoi(argv[1]),seed=atoi(argv[2]);int start=atoi(argv[3]),end=atoi(argv[4]);
 init(y);world.build(seed);cout<<setprecision(14);
 string profile=argv[5];assert(profile.size()==N);
 for(int i=0;i<N;i++)policies[i]=profile[i]-'0';
 for(focus=start;focus<end;focus++){
   int old=policies[focus];
   for(int a=0;a<4;a++){policies[focus]=a;run({y,seed,1,9,128,2,100,0,2300},0,0);}
   policies[focus]=old;
 }
}
'''
Path('cache/district.cpp').write_text(s)
subprocess.run(['g++','-std=c++17','-O3','cache/district.cpp','-o','cache/district'],check=True)
