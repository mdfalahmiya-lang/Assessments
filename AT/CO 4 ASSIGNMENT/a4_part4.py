import numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
SL=32; KWH=[0.,1.,2.]; 
def price(s,adv=False):
    if adv: return 3. if 2<=s<=9 else 1.      # adversarial: expensive window right before arrival
    return 3. if 12<=s<=20 else 1.
class Env:
    def __init__(s,seed,adv=False): s.r=np.random.RandomState(seed); s.adv=adv
    def reset(s):
        s.s=0; s.t=5; s.day_occ=s.r.rand()<.85; s.out=s.r.choice([5,6]); return s.obs()
    def occ(s): return int(s.day_occ and 8<=s.s<=27)
    def obs(s): return (s.s,s.t,s.occ())
    def step(s,a):
        cost=KWH[a]*price(s.s,s.adv); viol=int(s.occ()==1 and not(2<=s.t<=3))
        r=-cost-6.*viol
        d={0:0,1:-1,2:-2}[a]
        if a==0: s.t+= 1 if (s.t<s.out and s.r.rand()<.5) else 0
        else: s.t+= (d if s.r.rand()<.85 else 0)+ (1 if s.r.rand()<.15 else 0)   # noisy
        s.t=int(np.clip(s.t,0,6)); s.s+=1
        return s.obs(),r,s.s>=SL,KWH[a],viol
def baseline(o): 
    s,t,occ=o; return 2 if t>=5 else (1 if t==4 else 0)
def train(seed,gamma=.95,eps_ep=6000,adv=False):
    env=Env(seed,adv); rng=np.random.RandomState(seed+1000); Q=np.zeros((SL+1,7,2,3)); N=np.zeros_like(Q); curve=[]
    for ep in range(eps_ep):
        eps=max(.05,1-ep/(.6*eps_ep)); o=env.reset(); R=0
        while True:
            a=rng.randint(3) if rng.rand()<eps else int(Q[o].argmax())
            o2,r,done,_,_=env.step(a); N[o+(a,)]+=1; al=max(.05,1/(1+.05*N[o+(a,)]))
            Q[o+(a,)]+= al*(r+(0 if done else gamma*Q[o2].max())-Q[o+(a,)]); o=o2; R+=r
            if done: break
        curve.append(R)
    return Q,curve
def evaluate(policy,seed,adv=False,days=300):
    env=Env(seed+5000,adv); E=V=R=0
    for _ in range(days):
        o=env.reset()
        while True:
            o,r,d,e,v=env.step(policy(o)); E+=e; V+=v; R+=r
            if d: break
    return E/days,V/days,R/days
print("=== T6 Stage 5 toy desk-check (3 states cold/ok/hot, 2 actions Off/Cool; alpha=0.5 gamma=0.9) ===")
Q={(s,a):0. for s in("cold","ok","hot") for a in("Off","Cool")}
T=[("hot","Cool",-1,"ok"),("ok","Off",-0.5,"hot"),("hot","Cool",-1,"ok"),("ok","Off",0.0,"ok"),("ok","Off",0.0,"ok")]
for s,a,r,s2 in T:
    tgt=r+.9*max(Q[(s2,"Off")],Q[(s2,"Cool")]); old=Q[(s,a)]; Q[(s,a)]=old+.5*(tgt-old)
    print(f"({s},{a}) r={r:+.1f} -> {s2}: target={tgt:+.3f} Q: {old:+.3f} -> {Q[(s,a)]:+.3f}")
print("\n=== T6 Stage 6: Q-learning vs fixed thermostat, 20 seeds (normal price pattern) ===")
rows=[];curves=[]
for sd in range(20):
    Qt,c=train(sd); curves.append(c)
    pol=lambda o,Qt=Qt:int(Qt[o].argmax()); rows.append(evaluate(pol,sd)+evaluate(baseline,sd))
A=np.array(rows); print("            energy kWh/day   comfort violations/day   mean reward/day")
print(f"Q-learning  {A[:,0].mean():6.2f}+-{A[:,0].std():.2f}   {A[:,1].mean():6.2f}+-{A[:,1].std():.2f}        {A[:,2].mean():7.2f}")
print(f"Thermostat  {A[:,3].mean():6.2f}+-{A[:,3].std():.2f}   {A[:,4].mean():6.2f}+-{A[:,4].std():.2f}        {A[:,5].mean():7.2f}")
print("Q better than thermostat in reward on",int((A[:,2]>A[:,5]).sum()),"/ 20 seeds")
C=np.array(curves); sm=np.convolve(C.mean(0),np.ones(200)/200,"valid")
conv=[int(np.argmax(np.convolve(c,np.ones(200)/200,"valid")>=0.95*np.convolve(c,np.ones(200)/200,"valid")[-1]))for c in C]
print("episodes to reach 95% of final smoothed reward (mean over seeds):",int(np.mean(conv)))
plt.figure(figsize=(5,3)); plt.plot(sm); plt.xlabel("episode"); plt.ylabel("smoothed reward/day"); plt.title("Q-learning learning curve (20 seeds avg)",fontsize=9); plt.tight_layout(); plt.savefig("rl.png",dpi=130); plt.close()
print("\n=== T6 Attack: expensive pre-arrival window (slots 2-9 cost 3x), myopic gamma=0.3 vs gamma=0.95 ===")
print("PREDICTION: gamma=0.3 will not pre-cool (cost is immediate, benefit 6 per violation arrives later) -> many violations at arrival.")
rr=[]
for sd in range(10):
    Q3,_=train(sd,gamma=.3,adv=True); Q9,_=train(sd,gamma=.95,adv=True)
    rr.append(evaluate(lambda o:int(Q3[o].argmax()),sd,True)+evaluate(lambda o:int(Q9[o].argmax()),sd,True)+evaluate(baseline,sd,True))
B=np.array(rr); print("policy        energy  violations  reward")
for i,n in enumerate(("gamma=0.3","gamma=0.95","thermostat")): print(f"{n:12} {B[:,3*i].mean():6.2f} {B[:,3*i+1].mean():8.2f} {B[:,3*i+2].mean():9.2f}")
