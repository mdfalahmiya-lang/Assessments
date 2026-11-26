import numpy as np, math, json
from sklearn.datasets import load_breast_cancer, load_digits, load_wine
from sklearn.model_selection import train_test_split, cross_val_score, StratifiedKFold
from sklearn.tree import DecisionTreeClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.dummy import DummyClassifier
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, confusion_matrix
SEED=42
print("=== T1.3 Training accuracy vs CV vs held-out (breast cancer, unpruned tree) ===")
X,y=load_breast_cancer(return_X_y=True)
Xtr,Xte,ytr,yte=train_test_split(X,y,test_size=0.25,stratify=y,random_state=SEED)
base=DummyClassifier(strategy="most_frequent").fit(Xtr,ytr)
# use noisy-label version to make overfit visible too
rng=np.random.RandomState(SEED); yn=ytr.copy(); flip=rng.rand(len(yn))<0.15; yn[flip]=1-yn[flip]
m=DecisionTreeClassifier(random_state=SEED).fit(Xtr,yn)
cv=cross_val_score(DecisionTreeClassifier(random_state=SEED),Xtr,yn,cv=StratifiedKFold(5,shuffle=True,random_state=SEED))
print(f"majority baseline test acc : {base.score(Xte,yte):.3f}")
print(f"train accuracy (junior way): {m.score(Xtr,yn):.3f}")
print(f"5-fold CV accuracy         : {cv.mean():.3f} +- {cv.std():.3f}")
print(f"held-out test accuracy     : {m.score(Xte,yte):.3f}")
print(f"optimism (train - CV)      : {m.score(Xtr,yn)-cv.mean():.3f}")

print("\n=== T2.4 Desk-check entropy / information gain ===")
data=[("High","Done","Good","Pass"),("High","Done","Poor","Pass"),("High","Missed","Good","Pass"),("High","Missed","Poor","Fail"),
("Low","Done","Good","Pass"),("Low","Done","Poor","Fail"),("Low","Missed","Good","Fail"),("Low","Missed","Poor","Fail")]
def H(rows):
    n=len(rows); 
    if n==0: return 0
    p=sum(r[-1]=="Pass" for r in rows)/n
    return -sum(q*math.log2(q) for q in (p,1-p) if q>0)
def gain(rows,a):
    g=H(rows)
    for v in set(r[a] for r in rows):
        s=[r for r in rows if r[a]==v]; g-=len(s)/len(rows)*H(s)
    return g
names=["Attendance","Assignments","Internal"]
print(f"H(S)={H(data):.4f}")
for a in range(3):
    parts={v:[r for r in data if r[a]==v] for v in sorted(set(r[a] for r in data))}
    print(names[a],{v:(sum(r[-1]=='Pass' for r in s),len(s),round(H(s),4)) for v,s in parts.items()},f"Gain={gain(data,a):.4f}")
for v in ("High","Low"):
    sub=[r for r in data if r[0]==v]; print(f"Subset Attendance={v}: H={H(sub):.4f}",[ (names[a],round(gain(sub,a),4)) for a in (1,2)])
print("\n-- T2.7 modify row 6 (Low,Done,Poor Fail) -> Pass")
d2=[r if i!=5 else ("Low","Done","Poor","Pass") for i,r in enumerate(data)]
print("new gains",[ (names[a],round(gain(d2,a),4)) for a in range(3)])
print("-- add unique ID attribute: gain =", end=" ")
d3=[(f"id{i}",)+r for i,r in enumerate(data)]
print(round(gain(d3,0),4),"(= H(S): perfect but useless). Repair: gain ratio =",round(gain(d3,0)/math.log2(8),4))
print("Gain ratio Attendance:",round(gain(data,0)/1.0,4),"(split info=1.0)")

print("\n=== T2.5 From-scratch decision tree vs sklearn (wine dataset) ===")
class Node: 
    def __init__(s,**k): s.__dict__.update(k)
def entropy(y):
    c=np.bincount(y); p=c[c>0]/len(y); return -(p*np.log2(p)).sum()
def gini(y):
    p=np.bincount(y)/len(y); return 1-(p**2).sum()
class MyTree:
    def __init__(s,crit="entropy",max_depth=None,min_samples=2): s.crit=crit; s.md=max_depth; s.ms=min_samples
    def imp(s,y): return entropy(y) if s.crit=="entropy" else gini(y)
    def fit(s,X,y): s.k=int(y.max())+1; s.root=s._b(X,y,0); return s
    def _leaf(s,y): return Node(leaf=True,pred=int(np.bincount(y,minlength=s.k).argmax()))
    def _b(s,X,y,d):
        if len(y)==0: return Node(leaf=True,pred=0)
        if len(set(y))==1 or len(y)<s.ms or (s.md is not None and d>=s.md): return s._leaf(y)
        best=(0,None,None); I=s.imp(y)
        for f in range(X.shape[1]):
            v=np.unique(X[:,f]); 
            for t in (v[:-1]+v[1:])/2:
                l=X[:,f]<=t; g=I-l.mean()*s.imp(y[l])-(1-l.mean())*s.imp(y[~l])
                if g>best[0]+1e-12: best=(g,f,t)
        if best[1] is None: return s._leaf(y)
        _,f,t=best; l=X[:,f]<=t
        return Node(leaf=False,f=f,t=t,L=s._b(X[l],y[l],d+1),R=s._b(X[~l],y[~l],d+1),maj=s._leaf(y).pred)
    def _p(s,n,x):
        while not n.leaf: n=n.L if x[n.f]<=n.t else n.R
        return n.pred
    def predict(s,X): return np.array([s._p(s.root,x) for x in X])
    def depth(s,n=None):
        n=n or s.root
        return 0 if n.leaf else 1+max(s.depth(n.L),s.depth(n.R))
    def leaves(s,n=None):
        n=n or s.root
        return 1 if n.leaf else s.leaves(n.L)+s.leaves(n.R)
Xw,yw=load_wine(return_X_y=True)
Xa,Xb,ya,yb=train_test_split(Xw,yw,test_size=0.3,stratify=yw,random_state=SEED)
for crit in ("entropy","gini"):
    mine=MyTree(crit).fit(Xa,ya); sk=DecisionTreeClassifier(criterion=crit,random_state=SEED).fit(Xa,ya)
    pm,ps=mine.predict(Xb),sk.predict(Xb)
    print(f"[{crit}] mine acc={accuracy_score(yb,pm):.3f} sklearn acc={accuracy_score(yb,ps):.3f} agreement={np.mean(pm==ps):.3f} depth mine/sk={mine.depth()}/{sk.get_depth()} leaves={mine.leaves()}/{sk.get_n_leaves()}")
    if crit=="entropy":
        print(" precision(macro)=%.3f recall(macro)=%.3f F1(macro)=%.3f"%(precision_score(yb,pm,average='macro'),recall_score(yb,pm,average='macro'),f1_score(yb,pm,average='macro')))
        print(" confusion matrix:\n",confusion_matrix(yb,pm))
print("\n=== T2.6 Overfitting & pruning (breast cancer with 15% label noise in train) ===")
Xt,Xv,yt,yv=train_test_split(Xtr,yn,test_size=0.3,stratify=yn,random_state=SEED)
print("max_depth | depth leaves | train  val   test")
for md in (None,8,5,3,2,1):
    t=MyTree("entropy",max_depth=md).fit(Xt,yt)
    print(f"{str(md):>9} | {t.depth():>5} {t.leaves():>6} | {accuracy_score(yt,t.predict(Xt)):.3f} {accuracy_score(yv,t.predict(Xv)):.3f} {accuracy_score(yte,t.predict(Xte)):.3f}")
