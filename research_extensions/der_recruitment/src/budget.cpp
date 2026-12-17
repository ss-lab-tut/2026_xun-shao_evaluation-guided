// Same multiple-choice knapsack as the earlier experiment. Backtrack only the chosen action.
#include <algorithm>
#include <vector>
extern "C" void allocate(const double* scores, int n, int limit, int* out) {
    std::vector<double> best(limit+1,0), next(limit+1,0);
    std::vector<unsigned char> choice(n*(limit+1),0);
    for(int i=0;i<n;i++) {
        const double low=scores[2*i], high=scores[2*i+1];
        auto row=choice.data()+i*(limit+1);
        for(int b=11;b<=14;b++){
            bool buy=best[b-11]+low>best[b];
            next[b]=buy ? best[b-11]+low : best[b];
            row[b]=buy;
        }
        for(int b=15;b<=limit;b++){
            double x=best[b-11]+low;
            double y=best[b-15]+high;
            double ordinary=std::max(best[b],x);
            row[b]=(y>ordinary) ? 2 : (x>best[b]);
            next[b]=std::max(ordinary,y);
        }
        best.swap(next);
    }
    int b=limit;
    for(int i=n-1;i>=0;i--){
        out[i]=choice[i*(limit+1)+b];
        b-=out[i]==2 ? 15 : (out[i]==1 ? 11 : 0);
    }
}

// Exact Poisson-binomial lower tail for independent responses to an ordered list.
extern "C" int prefix(const double* probability,int n,int target,double risk){
    std::vector<double> mass(target,0.);
    mass[0]=1;
    for(int i=0;i<n;i++){
        const double p=probability[i];
        double tail=0;
        for(int k=target-1;k>=1;k--){
            mass[k]=mass[k]*(1-p)+p*mass[k-1];
            tail+=mass[k];
        }
        mass[0]*=(1-p);
        if(tail+mass[0]<=risk)return i+1;
    }
    return n;
}
