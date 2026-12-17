"""Per-event inference of exactly the scikit-learn forest, without batch overhead."""
import numpy as np

def pack(f):
    trees=[x.tree_ for x in f.estimators_]
    start=np.cumsum([0]+[t.node_count for t in trees[:-1]])
    feat=np.concatenate([t.feature for t in trees])
    cut=np.concatenate([t.threshold for t in trees])
    value=np.concatenate([t.value[:,0,0] for t in trees])
    children=[]
    for attr in ['children_left','children_right']:
        children.append(np.concatenate([i+np.where(getattr(t,attr)<0,np.arange(t.node_count),getattr(t,attr)) for i,t in zip(start,trees)]))
    return start,feat,cut,value,*children

def infer(f,x):
    i,feat,cut,v,left,right=f
    x=np.asarray(x,dtype=np.float32)
    while (feat[i]>=0).any():
        i=np.where(x[feat[i]]<=cut[i],left[i],right[i])
    return v[i].mean()>0

def route(model,x2,x3):
    m2,m30,m31=model
    k=int(x2[0]>0 and infer(m2,x2))
    return 2*k+int(x3[0]>0 and infer(m31 if k else m30,x3))
