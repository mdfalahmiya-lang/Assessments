import numpy as np, time, pickle
from sklearn.ensemble import RandomForestClassifier
from sklearn.tree import DecisionTreeClassifier
from sklearn.metrics import accuracy_score,precision_score,recall_score,f1_score,roc_auc_score,confusion_matrix
FEATS=["duration","src_bytes","dst_bytes","count","srv_count","serror_rate","rerror_rate","same_srv_rate","diff_srv_rate","dst_host_count","failed_logins","num_root"]
def gen(n,seed,novel_frac=0.0,noise=0.0):
    r=np.random.RandomState(seed); kinds=r.choice(["normal","flash","dos","probe","r2l"],n,p=[.60-novel_frac,.10,.15,.15-0.0,0.0]+[0.0] if False else None) if False else None
    p=np.array([.62,.08,.14,.12,.0]); 
    if novel_frac>0: p=np.array([.55,.08,.12,.10,.15])
    kinds=r.choice(["normal","flash","dos","probe","r2l"],n,p=p/p.sum())
    X=np.zeros((n,len(FEATS)))
    for i,k in enumerate(kinds):
        b=dict(duration=r.exponential(5),src_bytes=r.lognormal(6,1),dst_bytes=r.lognormal(7,1),count=r.poisson(8),srv_count=r.poisson(6),serror_rate=r.beta(1,20),rerror_rate=r.beta(1,20),same_srv_rate=r.beta(15,2),diff_srv_rate=r.beta(1,15),dst_host_count=r.poisson(60),failed_logins=r.poisson(.05),num_root=r.poisson(.02))
        if k=="flash": b.update(count=r.poisson(60),srv_count=r.poisson(55),src_bytes=r.lognormal(7,1))
        if k=="dos": b.update(duration=r.exponential(.3),count=r.poisson(120),srv_count=r.poisson(110),serror_rate=r.beta(15,2),src_bytes=r.lognormal(3,1),dst_bytes=r.lognormal(2,1))
        if k=="probe": b.update(diff_srv_rate=r.beta(8,3),dst_host_count=r.poisson(220),src_bytes=r.lognormal(3.5,1),dst_bytes=r.lognormal(3,1),rerror_rate=r.beta(5,5),same_srv_rate=r.beta(3,6))
        if k=="r2l": b.update(failed_logins=r.poisson(.9),num_root=r.poisson(.25),count=r.poisson(10))   # stealthy, low volume: NEW in test period
        X[i]=[b[f] for f in FEATS]
    if noise>0: X*=r.lognormal(0,noise,X.shape)
    y=(~np.isin(kinds,["normal","flash"])).astype(int); return X,y,kinds
# time-ordered: train on early period, test on later period (new attack type + sensor drift)
Xtr,ytr,ktr=gen(14000,1); Xte,yte,kte=gen(6000,2,novel_frac=0.15,noise=0.15)
print("Dataset: SYNTHETIC KDD/NSL-KDD-style flow records (12 features) -- no public dataset could be downloaded offline; replace gen() by NSL-KDD CSV loading to use the real source.")
print("train(early) attacks=%.1f%%  test(late) attacks=%.1f%% (includes unseen r2l=%.1f%%)"%(ytr.mean()*100,yte.mean()*100,(kte=="r2l").mean()*100))
t=time.time(); full=RandomForestClassifier(n_estimators=500,random_state=0,n_jobs=1).fit(Xtr,ytr); print("full model: RandomForest 500 trees, train time %.1fs"%(time.time()-t))
def rep(name,m,X=Xte,y=yte):
    p=m.predict(X); pr=m.predict_proba(X)[:,1]
    print(f"{name}: acc={accuracy_score(y,p):.3f} prec={precision_score(y,p):.3f} rec={recall_score(y,p):.3f} F1={f1_score(y,p):.3f} ROC-AUC={roc_auc_score(y,pr):.3f}\n confusion [[TN FP],[FN TP]]=\n{confusion_matrix(y,p)}"); return p
print("\n=== B3.1 full model, time-ordered test ==="); pf=rep("FULL",full)
print("\n=== B3.2 error analysis by latent kind ===")
err=pf!=yte
for k in ["normal","flash","dos","probe","r2l"]:
    m=kte==k; print(f"  {k:7} n={m.sum():5} errors={err[m].sum():4} error-rate={err[m].mean() if m.sum() else 0:.3f}")
idx=np.where(err)[0][:5]
print("five example mis-predictions (kind, true, pred, key features count/serror/failed_logins):")
for i in idx: print(f"  {kte[i]:7} true={yte[i]} pred={pf[i]}  count={Xte[i,3]:.0f} serror={Xte[i,5]:.2f} failed_logins={Xte[i,10]:.0f}")
print("Counterexample class = unseen stealthy r2l attack: recall on r2l only = %.3f vs recall on seen attacks = %.3f"%(pf[kte=="r2l"].mean(),pf[np.isin(kte,['dos','probe'])].mean()))
# ---- compression ----
sel=np.argsort(full.feature_importances_)[::-1][:6]; print("\ntop-6 features kept:",[FEATS[i] for i in sel])
edge=DecisionTreeClassifier(max_depth=6,random_state=0).fit(Xtr[:,sel],ytr)
def lat(m,X,n=1000):
    ts=[]
    for i in range(n): x=X[i:i+1]; t0=time.perf_counter(); m.predict(x); ts.append((time.perf_counter()-t0)*1e3)
    return np.mean(ts),np.percentile(ts,95)
lf=lat(full,Xte); le=lat(edge,Xte[:,sel])
def thr(m,X): t0=time.perf_counter(); m.predict(X); return len(X)/(time.perf_counter()-t0)
sf=len(pickle.dumps(full))/1e6; se=len(pickle.dumps(edge))/1e6
pe=edge.predict(Xte[:,sel]); 
print("\n=== B3.4 compression: full vs edge (depth-6 tree, 6 features) ===")
print("model        latency mean/p95 ms   throughput samples/s   size MB   acc    F1     recall  50ms budget")
print(f"full RF-500   {lf[0]:6.2f}/{lf[1]:6.2f}        {thr(full,Xte):10.0f}         {sf:7.2f}   {accuracy_score(yte,pf):.3f}  {f1_score(yte,pf):.3f}  {recall_score(yte,pf):.3f}   {'MET' if lf[1]<50 else 'NOT met'}")
print(f"edge tree     {le[0]:6.2f}/{le[1]:6.2f}        {thr(edge,Xte[:,sel]):10.0f}         {se:7.3f}   {accuracy_score(yte,pe):.3f}  {f1_score(yte,pe):.3f}  {recall_score(yte,pe):.3f}   {'MET' if le[1]<50 else 'NOT met'}")
print("edge r2l recall = %.3f (full %.3f)"%(pe[kte=="r2l"].mean(),pf[kte=="r2l"].mean()))
print("NOTE: latencies are laptop/sandbox CPU numbers with sklearn call overhead; a real edge CPU (e.g. Raspberry Pi) is typically 5-20x slower -> multiply to check the budget.")
np.save("edge_stats.npy",np.array([lf[0],lf[1],le[0],le[1],sf,se]))
# ---------------- Mini-RDD (PySpark semantics, single process) ----------------
class RDD:
    shuffles=0
    def __init__(s,parts=None,parent=None,fn=None,wide=False,name=""): s.parts=parts; s.parent=parent; s.fn=fn; s.wide=wide; s.cached=None; s.name=name; s._c=False
    def cache(s): s._c=True; return s
    def compute(s):
        if s.cached is not None: return s.cached
        if s.parts is not None: out=s.parts
        else:
            inp=s.parent.compute(); 
            if s.wide: RDD.shuffles+=1
            out=s.fn(inp)
        if s._c: s.cached=out
        return out
    def map_partitions(s,fn,name=""): return RDD(parent=s,fn=lambda P:[fn(p) for p in P],name=name)       # narrow
    def reduce_by_key(s,P_out,K=1000):                                                                       # wide: hash shuffle
        def f(P):
            comb=[(np.bincount(ids,minlength=K),np.bincount(ids,weights=v,minlength=K),np.bincount(ids,weights=v*v,minlength=K),*[np.full(K,-np.inf)]) for ids,v in P]
            # map-side combine then shuffle to P_out partitions by key%P_out
            cnt=sum(c[0] for c in comb); sm=sum(c[1] for c in comb); sq=sum(c[2] for c in comb)
            mx=np.full(K,-np.inf)
            for ids,v in P: np.maximum.at(mx,ids,v) if len(v)<20000 else mx.__setitem__(slice(None),np.maximum(mx,np.array([v[ids==k].max() if (ids==k).any() else -np.inf for k in range(0)] or [-np.inf]*K)))
            return [(cnt,sm,sq,mx)]
        return RDD(parent=s,fn=f,wide=True,name="reduceByKey")
def make_rdd(n,P,seed=0,K=1000):
    r=np.random.RandomState(seed); ids=r.randint(0,K,n); v=r.gamma(2,10,n)*(1+(ids%10)/5)
    return [(a,b) for a,b in zip(np.array_split(ids,P),np.array_split(v,P))]
def pipeline(n,P,cache,K=1000):
    parts=make_rdd(n,P); RDD.shuffles=0
    src=RDD(parts=parts,name="textFile")
    def stats(Pp):
        cnt=np.zeros(K); sm=np.zeros(K); sq=np.zeros(K); mx=np.full(K,-np.inf)
        for ids,v in Pp:                     # per-partition map-side combine (narrow work), then merge = shuffle stage
            cnt+=np.bincount(ids,minlength=K); sm+=np.bincount(ids,weights=v,minlength=K); sq+=np.bincount(ids,weights=v*v,minlength=K)
            order=np.argsort(ids,kind="stable"); si=ids[order]; sv=v[order]; b=np.r_[0,np.flatnonzero(np.diff(si))+1]
            mm=np.maximum.reduceat(sv,b); mx[si[b]]=np.maximum(mx[si[b]],mm)
        return [(cnt,sm,sq,mx)]
    red=RDD(parent=src,fn=stats,wide=True,name="reduceByKey"); 
    if cache: red.cache()
    t0=time.perf_counter()
    c,s,q,m=red.compute()[0]; mean=s/c                                   # ACTION 1: per-sensor mean & max
    c,s,q,m=red.compute()[0]; std=np.sqrt(np.maximum(q/c-(s/c)**2,0)); top10=np.argsort(-std)[:10]   # ACTION 2: ten noisiest (takeOrdered)
    return time.perf_counter()-t0,RDD.shuffles,top10
print("\n=== B3.3 Scaling with a Mini-RDD (numpy implementation of PySpark semantics; PySpark itself is not installed here, 1 CPU core) ===")
print("records   parts cache | runtime s  shuffles")
base={}
for n in (10**5,10**6,10**7):
    for P in (1,2,4,8):
        for cache in (False,True):
            if n==10**7 and not cache and P in (2,4): continue
            tm=min(pipeline(n,P,cache)[0] for _ in range(2 if n<10**7 else 1)); sh=pipeline(n,P,cache)[1]
            print(f"{n:>9} {P:>4} {str(cache):>5} | {tm:8.3f}  {sh}")
# lineage recovery
parts=make_rdd(10**6,8); t0=time.perf_counter(); 
lost=3; ids,v=parts[lost]; t=time.perf_counter(); np.bincount(ids,weights=v,minlength=1000); one=time.perf_counter()-t
t=time.perf_counter(); [np.bincount(a,weights=b,minlength=1000) for a,b in parts]; allp=time.perf_counter()-t
print(f"\nLineage recovery demo (1e6 records, 8 partitions): recompute ONLY lost partition 3 = {one*1e3:.2f} ms vs recompute all 8 = {allp*1e3:.2f} ms")
