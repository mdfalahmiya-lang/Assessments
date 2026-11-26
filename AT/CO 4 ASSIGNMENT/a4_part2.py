import numpy as np, math
from sklearn.datasets import load_digits, load_breast_cancer
from sklearn.model_selection import train_test_split, GridSearchCV
from sklearn.svm import SVC
from sklearn.metrics import accuracy_score, f1_score, log_loss, precision_score, recall_score, confusion_matrix
import time
SEED=42
def normpdf(x,m,v): return np.exp(-(x-m)**2/(2*v))/np.sqrt(2*np.pi*v)
print("=== T3 EM: faulty (no normalisation of r) vs repaired ===")
def em(X,K,T,seed,fixed):
    rng=np.random.RandomState(seed); n=len(X)
    pi=np.ones(K)/K; mu=rng.choice(X,K,replace=False).astype(float); var=np.ones(K)*X.var()
    ll=[];sp=[]
    for t in range(T):
        r=np.array([[pi[k]*normpdf(x,mu[k],var[k]) for k in range(K)] for x in X])
        L=np.log(r.sum(1)+1e-300).sum()   # true log-likelihood of current params
        if fixed: r=r/(r.sum(1,keepdims=True)+1e-300)
        Nk=r.sum(0)+1e-12
        mu=(r*X[:,None]).sum(0)/Nk; var=np.maximum((r*(X[:,None]-mu)**2).sum(0)/Nk,1e-6); pi=Nk/n
        ll.append(L); sp.append(pi.sum())
    return np.array(ll),np.array(sp),pi,mu,var
print("-- T3.2 hand trace dataset X=[1,2,8,9], K=2, mu=[1,9], var=[1,1], pi=[.5,.5]")
X=np.array([1.,2.,8.,9.]); mu=np.array([1.,9.]); var=np.ones(2); pi=np.array([.5,.5])
r=np.array([[pi[k]*normpdf(x,mu[k],var[k]) for k in range(2)] for x in X]); print("raw r =\n",np.round(r,5)); print("row sums (should be 1):",np.round(r.sum(1),5))
Nk=r.sum(0); print("faulty Nk =",np.round(Nk,5),"sum =",round(Nk.sum(),5),"-> pi = Nk/n =",np.round(Nk/4,5),"sum(pi) =",round((Nk/4).sum(),5))
rn=r/r.sum(1,keepdims=True); print("repaired r =\n",np.round(rn,5),"\nNk =",np.round(rn.sum(0),4),"sum(pi)=",(rn.sum(0)/4).sum())
rng=np.random.RandomState(0); Xd=np.concatenate([rng.normal(0,1,60),rng.normal(6,1.2,40)])
dec_f=dec_r=0; rows=[]
for s in range(20):
    lf,sf,*_=em(Xd,2,30,s,False); lr,sr,*_=em(Xd,2,30,s,True)
    dec_f+= np.any(np.diff(lf)<-1e-9); dec_r+= np.any(np.diff(lr)<-1e-9)
    rows.append((s,sf[-1],sr[-1],lf[-1],lr[-1]))
print("seed | sum(pi) faulty | sum(pi) repaired | final LL faulty | final LL repaired")
for r_ in rows[:6]: print("%4d | %14.4f | %16.4f | %15.2f | %17.2f"%r_)
print(f"...over 20 inits: runs where LL decreased: faulty={dec_f}/20 repaired={dec_r}/20; mean sum(pi) faulty={np.mean([r_[1] for r_ in rows]):.3f} repaired={np.mean([r_[2] for r_ in rows]):.3f}")
print("mean final LL faulty=%.2f repaired=%.2f"%(np.mean([r_[3] for r_ in rows]),np.mean([r_[4] for r_ in rows])))
# regression: symmetric data where every row has the same raw responsibility sum
Xs=np.array([1.,1.,9.,9.]); mu0=np.array([1.,9.]); v0=np.ones(2); p0=np.array([.5,.5])
rr=np.array([[p0[k]*normpdf(x,mu0[k],v0[k]) for k in range(2)] for x in Xs]); rn=rr/rr.sum(1,keepdims=True)
for nm,R in (("original",rr),("repaired",rn)):
    N=R.sum(0); m=(R*Xs[:,None]).sum(0)/N; v=(R*(Xs[:,None]-m)**2).sum(0)/N
    print(f"T3.5 regression ({nm}): mu={np.round(m,4)} var={np.round(v,6)} pi={np.round(N/4,4)} sum(pi)={round((N/4).sum(),4)}")
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
fig,ax=plt.subplots(1,2,figsize=(9,3.2))
for s in range(5):
    lf,sf,*_=em(Xd,2,30,s,False); lr,sr,*_=em(Xd,2,30,s,True)
    ax[0].plot(lf,c="r",alpha=.6); ax[0].plot(lr,c="g",alpha=.6); ax[1].plot(sf,c="r"); ax[1].plot(sr,c="g")
ax[0].set_title("log-likelihood/iter (red faulty, green repaired)",fontsize=8); ax[1].set_title("sum of mixing weights",fontsize=8)
for a in ax: a.set_xlabel("iteration")
plt.tight_layout(); plt.savefig("em.png",dpi=130); plt.close()

print("\n=== T4.4 Hand-trace 2-2-1 sigmoid network (in code) ===")
sig=lambda z:1/(1+np.exp(-z))
W1=np.array([[.5,-.4],[.3,.8]]); b1=np.zeros(2); W2=np.array([[.6,-.2]]); b2=np.zeros(1); x=np.array([1.,0.]); y=1.; lr_=.5
z1=W1@x+b1; a1=sig(z1); z2=W2@a1+b2; a2=sig(z2); loss=.5*(a2-y)**2
d2=(a2-y)*a2*(1-a2); d1=(W2.T@d2)*a1*(1-a1)
gW2=np.outer(d2,a1); gW1=np.outer(d1,x)
print("z1=",np.round(z1,4),"a1=",np.round(a1,4),"z2=",np.round(z2,4),"a2=",np.round(a2,4),"loss=",round(float(loss[0]),4))
print("delta2=",np.round(d2,4),"delta1=",np.round(d1,4)); print("dW2=",np.round(gW2,4),"dW1=\n",np.round(gW1,4))
print("new W2=",np.round(W2-lr_*gW2,4),"new W1=\n",np.round(W1-lr_*gW1,4))
a1n=sig((W1-lr_*gW1)@x); a2n=sig((W2-lr_*gW2)@a1n); print("loss after update =",round(float((.5*(a2n-y)**2)[0]),4))

class MLP:
    def __init__(s,sizes,act="sigmoid",seed=0):
        r=np.random.RandomState(seed); s.act=act
        s.W=[r.randn(a,b)*(np.sqrt(2/a) if act=="relu" else np.sqrt(1/a)) for a,b in zip(sizes[:-1],sizes[1:])]; s.b=[np.zeros(b) for b in sizes[1:]]
    def f(s,z): return np.maximum(0,z) if s.act=="relu" else sig(z)
    def df(s,a): return (a>0).astype(float) if s.act=="relu" else a*(1-a)
    def fwd(s,X):
        A=[X]
        for i,(W,b) in enumerate(zip(s.W,s.b)):
            z=A[-1]@W+b; A.append(sig(z) if i==len(s.W)-1 else s.f(z))
        return A
    def grads(s,X,Y,loss="mse"):
        A=s.fwd(X); n=len(X); out=A[-1]
        d=(out-Y)*out*(1-out)/n if loss=="mse" else (out-Y)/n
        gW=[None]*len(s.W); gb=[None]*len(s.W)
        for l in range(len(s.W)-1,-1,-1):
            gW[l]=A[l].T@d; gb[l]=d.sum(0)
            if l>0: d=(d@s.W[l].T)*s.df(A[l])
        return gW,gb
    def loss(s,X,Y): o=s.fwd(X)[-1]; return .5*np.mean(((o-Y)**2).sum(1))
print("\n=== T4.5 Gradient check ===")
Xg=np.random.RandomState(1).randn(5,3); Yg=(np.random.RandomState(2).rand(5,1)>.5).astype(float)
net=MLP([3,4,1],"sigmoid",3); gW,gb=net.grads(Xg,Yg); mx=0
for l in range(2):
    for idx in np.ndindex(net.W[l].shape):
        o=net.W[l][idx]; net.W[l][idx]=o+1e-5; lp=net.loss(Xg,Yg); net.W[l][idx]=o-1e-5; lm=net.loss(Xg,Yg); net.W[l][idx]=o
        num=(lp-lm)/2e-5; mx=max(mx,abs(num-gW[l][idx])/max(1e-8,abs(num)+abs(gW[l][idx])))
print("max relative error analytic vs numeric = %.2e"%mx)
print("\n-- XOR: single-layer perceptron vs 2-4-1 MLP")
Xx=np.array([[0,0],[0,1],[1,0],[1,1]],float); Yx=np.array([[0],[1],[1],[0]],float)
w=np.zeros(2); b=0
for ep in range(1000):
    for xi,yi in zip(Xx,Yx[:,0]):
        p=1. if xi@w+b>0 else 0.; w+=0.1*(yi-p)*xi; b+=0.1*(yi-p)
print("perceptron predictions:",[int(xi@w+b>0) for xi in Xx],"(target 0 1 1 0) accuracy=",np.mean([int(xi@w+b>0)==yi for xi,yi in zip(Xx,Yx[:,0])]))
net=MLP([2,4,1],"sigmoid",1)
for ep in range(20000):
    gW,gb=net.grads(Xx,Yx,"ce")
    for l in range(2): net.W[l]-=1.0*gW[l]; net.b[l]-=1.0*gb[l]
print("MLP outputs:",np.round(net.fwd(Xx)[-1].ravel(),3),"-> predictions",(net.fwd(Xx)[-1].ravel()>.5).astype(int))

print("\n=== T4.6 Digits grid (3000 full-batch epochs cut to 150; seed 0) ===")
D=load_digits(); Xd_=D.data/16.; yd=D.target; Xa,Xb,ya,yb=train_test_split(Xd_,yd,test_size=.25,stratify=yd,random_state=SEED)
Ya=np.eye(10)[ya]
def run(h,lr,act,ep=150):
    net=MLP([64,h,10],act,0); curve=[]; gn=None
    for e in range(ep):
        idx=np.random.RandomState(e).permutation(len(Xa))
        for i in range(0,len(idx),64):
            bi=idx[i:i+64]; gW,gb=net.grads(Xa[bi],Ya[bi],"ce")
            for l in range(2): net.W[l]-=lr*gW[l]; net.b[l]-=lr*gb[l]
        if e%30==0 or e==ep-1: curve.append(round(float(net.loss(Xa,Ya)),3))
    gW,_=net.grads(Xa,Ya,"ce"); gn=[float(np.linalg.norm(g)) for g in gW]
    pr=net.fwd(Xb)[-1].argmax(1); return accuracy_score(yb,pr),f1_score(yb,pr,average="macro"),curve,gn,pr
print("act     hid   lr    | acc   macroF1 | loss@0,30,..,end | per-layer grad norm")
res={}
for act in ("sigmoid","relu"):
    for h in (2,8,32,64):
        for lr in (.001,.01,.1,1.0):
            a,f,c,g,pr=run(h,lr,act); res[(act,h,lr)]=(a,f,c,g,pr)
            if lr in (.001,.1,1.0) or h==32: print(f"{act:7} {h:>3} {lr:>6} | {a:.3f} {f:.3f}  | {c} | {np.round(g,5).tolist()}")
a,f,c,g,pr=res[("relu",64,.1)]; print("Best-like config relu/64/0.1 confusion matrix:\n",confusion_matrix(yb,pr))
print("FAILURE 1 sigmoid h=32 lr=0.001 (vanishing/slow): acc",round(res[("sigmoid",32,.001)][0],3),"grad norms",np.round(res[("sigmoid",32,.001)][3],5).tolist())
print("FAILURE 2 relu h=64 lr=1.0 (instability): acc",round(res[("relu",64,1.0)][0],3),"loss curve",res[("relu",64,1.0)][2])
