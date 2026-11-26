import numpy as np, time, math, re
from sklearn.datasets import load_digits, make_moons
from sklearn.model_selection import train_test_split, GridSearchCV
from sklearn.svm import SVC
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score, log_loss
src=open("a4_part1.py").read(); i=src.index("class Node"); j=src.index("Xw,yw=")
exec("import numpy as np\n"+src[i:j])
SEED=42
print("=== T5.1 Naive Bayes from scratch (multinomial counts on digits pixel intensities, binary: digit>=5?) ===")
print("toy zero-count demo: 3 examples, word 'free' seen only in Spam: P(free|Ham)=0/n -> P(Ham|'free')=0 for any text containing 'free' (alpha=0); alpha=1 gives (0+1)/(n+V)>0")
D=load_digits(); X=D.data; y=(D.target>=5).astype(int)
Xa,Xb,ya,yb=train_test_split(X,y,test_size=.3,stratify=y,random_state=SEED)
def nb_fit(X,y,a):
    cl=[0,1]; lp=np.log(np.array([np.mean(y==c) for c in cl]))
    ll=[]
    for c in cl:
        cnt=X[y==c].sum(0)+a
        with np.errstate(divide="ignore"): ll.append(np.log(cnt/cnt.sum()))
    return lp,np.array(ll)
def nb_proba(m,X):
    lp,ll=m
    with np.errstate(invalid="ignore"): s=lp+X@ll.T
    s=np.nan_to_num(s,nan=-1e9,neginf=-1e9); s-=s.max(1,keepdims=True); p=np.exp(s); return p/p.sum(1,keepdims=True)
print("alpha | acc    prec   rec    F1     logloss  | #zero-prob features")
for a in (0,.1,1,10):
    m=nb_fit(Xa,ya,a); p=nb_proba(m,Xb); pr=p.argmax(1); pc=np.clip(p,1e-15,1-1e-15)
    print(f"{a:>5} | {accuracy_score(yb,pr):.3f}  {precision_score(yb,pr):.3f}  {recall_score(yb,pr):.3f}  {f1_score(yb,pr):.3f}  {log_loss(yb,pc):7.3f}  | {int(np.isneginf(m[1]).sum())}")
print("\n=== T5.2 Linear vs RBF SVM vs Naive Bayes vs Task-2 tree (moons, noise=0.25, n=600) ===")
Xm,ym=make_moons(600,noise=.25,random_state=SEED); Xa,Xb,ya,yb=train_test_split(Xm,ym,test_size=.3,stratify=ym,random_state=SEED)
res={}
for name,est,grid in (("linear",SVC(kernel="linear"),{"C":[.1,1,10,100]}),("rbf",SVC(kernel="rbf"),{"C":[.1,1,10,100],"gamma":[.01,.1,1,10]})):
    t=time.time(); g=GridSearchCV(est,grid,cv=5).fit(Xa,ya); tt=time.time()-t; b=g.best_estimator_; pr=b.predict(Xb)
    print(f"{name:7} best={g.best_params_} #SV={int(b.n_support_.sum())} acc={accuracy_score(yb,pr):.3f} F1={f1_score(yb,pr):.3f} search+train time={tt:.2f}s"); res[name]=b
# gaussian NB scratch
mu=[Xa[ya==c].mean(0) for c in (0,1)]; var=[Xa[ya==c].var(0) for c in (0,1)]; pri=[np.mean(ya==c) for c in (0,1)]
sc=np.array([np.log(pri[c])+(-.5*np.log(2*np.pi*var[c])-(Xb-mu[c])**2/(2*var[c])).sum(1) for c in (0,1)]).T; pr=sc.argmax(1)
print(f"GaussNB acc={accuracy_score(yb,pr):.3f} F1={f1_score(yb,pr):.3f}")
tr=MyTree("entropy",max_depth=5).fit(Xa,ya); pr=tr.predict(Xb); print(f"Task2 tree (depth<=5) acc={accuracy_score(yb,pr):.3f} F1={f1_score(yb,pr):.3f}")
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
fig,ax=plt.subplots(1,2,figsize=(8,3.2)); gx,gy=np.meshgrid(np.linspace(-2,3,200),np.linspace(-1.5,2,200))
for a,(n,m) in zip(ax,res.items()):
    a.contourf(gx,gy,m.predict(np.c_[gx.ravel(),gy.ravel()]).reshape(gx.shape),alpha=.3,cmap="coolwarm"); a.scatter(*Xb.T,c=yb,s=8,cmap="coolwarm"); a.set_title(n+" SVM",fontsize=9)
plt.tight_layout(); plt.savefig("svm.png",dpi=130); plt.close()

print("\n=== T5.3 Explanation-based learning ===")
# domain theory (propositional-first-order over one substation s)
facts={"HighLoad(s1)","LowCooling(s1)","AgedTransformer(s1)","OnlineBreaker(s1)"}
rules=[("Overheat(x)",["HighLoad(x)","LowCooling(x)"]),("Stress(x)",["AgedTransformer(x)","Overheat(x)"]),("InsulationRisk(x)",["Stress(x)"]),
("FaultPath(x)",["OnlineBreaker(x)"]),("Hazard(x)",["InsulationRisk(x)","FaultPath(x)"]),("Alarm(x)",["Hazard(x)"])]
def prove(goal,fs,steps):
    steps[0]+=1
    if goal in fs: return True
    c=goal[goal.index("(")+1:-1]
    for h,b in rules:
        if h.split("(")[0]==goal.split("(")[0] and all(prove(g.replace("(x)",f"({c})"),fs,steps) for g in b): return True
    return False
st=[0]; print("prove Hazard(s1):",prove("Hazard(s1)",facts,st),"steps =",st[0])
learned=["HighLoad(x)","LowCooling(x)","AgedTransformer(x)","OnlineBreaker(x)"]
rng=np.random.RandomState(3); cases=[]; names=["HighLoad","LowCooling","AgedTransformer","OnlineBreaker"]
for k in range(20):
    f=set(f"{n}(c{k})" for n in names if rng.rand()<.7); cases.append((k,f))
ok=0; sd=0; sl=0
for k,f in cases:
    s=[0]; p=prove(f"Hazard(c{k})",f,s); sd+=s[0]
    l=all(g.replace("x",f"c{k}") in f for g in learned); sl+=len(learned); ok+=(p==l)
print(f"learned rule: Hazard(x) <- {' ^ '.join(learned)}\nagreement with theory on 20 cases = {ok}/20; avg inference steps: theory={sd/20:.1f}, learned rule={sl/20:.1f}")
