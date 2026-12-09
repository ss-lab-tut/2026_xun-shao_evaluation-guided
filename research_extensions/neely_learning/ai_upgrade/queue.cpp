// Per-slot drift-plus-penalty: minimize linearized queue drift minus V times service.
#include <algorithm>
#include <vector>
extern "C" void schedule(int n, int batch, const long *state, const double *service,
                         const double *deviation, double *queue, long *selected, double V) {
    const int profiles = 1 << n;
    std::vector<double> scores(profiles);
    for (int t = 0; t < batch; ++t) {
        const int offset = state[t] * profiles;
        for (int j = 0; j < profiles; ++j) scores[j] = V * service[offset+j];
        for (int i = 0; i < 2*n; ++i) {
            if (queue[i] == 0) continue;
            const double *row = deviation + i*2*profiles + offset;
            for (int j=0; j<profiles; ++j) scores[j] -= queue[i]*row[j];
        }
        const int j = std::max_element(scores.begin(),scores.end())-scores.begin();
        selected[t]=j;
        for (int i=0; i<2*n; ++i)
            queue[i]=std::max(0.,queue[i]+deviation[i*2*profiles+offset+j]);
    }
}

extern "C" void fair_schedule(int n,int batch,const long *state,const double *utility,
                              const double *dev,double *q,double *z,long *out,double V) {
    const int profiles=1<<n;
    for(int t=0;t<batch;++t) {
        int offset=state[t]*profiles;
        int best=0;
        double best_score=-1e100;
        for(int j=0;j<profiles;++j) {
            double score=0;
            for(int i=0;i<n;++i) {
                score+=z[i]*utility[(offset+j)*n+i];
                int bit=(j>>i)&1, idx=2*i+bit;
                score-=q[idx]*dev[idx*2*profiles+offset+j];
            }
            if(score>best_score){best=j;best_score=score;}
        }
        out[t]=best;
        for(int i=0;i<n;++i) {
            const double gamma=z[i]<=0 ? 10.0 : std::clamp(V/(n*z[i])-1.0,0.0,10.0);
            z[i]+=gamma-utility[(offset+best)*n+i];
            int idx=2*i+((best>>i)&1);
            q[idx]=std::max(0.,q[idx]+dev[idx*2*profiles+offset+best]);
        }
    }
}
