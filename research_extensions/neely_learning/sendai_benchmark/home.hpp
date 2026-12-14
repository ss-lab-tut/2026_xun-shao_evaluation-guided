#include <algorithm>
#include <array>
#include <cmath>
#include <cstdlib>
#include <iostream>
#include <random>
using namespace std;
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
