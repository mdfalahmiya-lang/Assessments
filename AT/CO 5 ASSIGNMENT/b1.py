import numpy as np, heapq, time, math
# ---------------- Delivery drone (A1/B1.1/B1.2) ----------------
class World:
    def __init__(s,n=8,blocked=(),nofly=(),sudden=None,wind=0.0,seed=0):
        s.n=n; s.blocked=set(blocked); s.nofly=set(nofly); s.sudden=sudden; s.wind=wind; s.r=np.random.RandomState(seed); s.t=0
    def sense_obstacle(s,cell): return cell in s.blocked or cell in s.nofly or not(0<=cell[0]<s.n and 0<=cell[1]<s.n)
    def tick(s):
        s.t+=1
        if s.sudden and s.t==s.sudden[0]: s.blocked.add(s.sudden[1])
MOV={"N":(-1,0),"S":(1,0),"E":(0,1),"W":(0,-1)}
def astar(world,start,goal,known):
    pq=[(0,0,start,[])]; seen=set()
    while pq:
        f,g,c,path=heapq.heappop(pq)
        if c==goal: return path
        if c in seen: continue
        seen.add(c)
        for a in "ENSW":   # fixed order -> deterministic tie-breaking
            nc=(c[0]+MOV[a][0],c[1]+MOV[a][1])
            if nc in known or not(0<=nc[0]<world.n and 0<=nc[1]<world.n): continue
            heapq.heappush(pq,(g+1+abs(nc[0]-goal[0])+abs(nc[1]-goal[1]),g+1,nc,path+[a]))
    return None
class Drone:
    def __init__(s,pos,goal,base,battery,thr=5): s.pos=pos; s.goal=goal; s.base=base; s.b=battery; s.thr=thr; s.mode="MISSION"; s.known=set(); s.log=[]; s.landed=False; s.delivered=False
    def decide(s,w):
        # reactive safety layer: look at next planned cell
        for a in "NESW": 
            c=(s.pos[0]+MOV[a][0],s.pos[1]+MOV[a][1])
            if w.sense_obstacle(c): s.known.add(c)
        if s.b<=0: return "LAND","SAFETY(battery empty)"
        tgt=s.goal
        if s.b<=s.thr:
            dg=abs(s.pos[0]-s.goal[0])+abs(s.pos[1]-s.goal[1]); db=abs(s.pos[0]-s.base[0])+abs(s.pos[1]-s.base[1])
            tgt=s.goal if dg<=db else s.base; layer="BATTERY"
        else: layer="PLANNER"
        if s.pos==tgt: return "LAND",layer+"(at pad)"
        path=astar(w,s.pos,tgt,s.known)
        if path is None and tgt==s.goal:
            tgt=s.base; layer="SAFETY(goal unreachable->RTB)"
            if s.pos==tgt: return "LAND",layer
            path=astar(w,s.pos,tgt,s.known)
        if path is None: return "LAND","SAFETY(no path to any pad)"
        nxt=(s.pos[0]+MOV[path[0]][0],s.pos[1]+MOV[path[0]][1])
        if nxt in s.known and layer=="PLANNER": return "SIDESTEP","REACTIVE"
        return path[0],layer
def fly(w,d,maxt=30,verbose=True):
    out=[]
    for t in range(1,maxt+1):
        w.tick(); a,layer=d.decide(w); out.append((t,d.pos,d.b,sorted(w.blocked),layer,a))
        if a=="LAND":
            d.landed=True; d.delivered=(d.pos==d.goal); break
        if a=="HOVER/RTB":
            if d.b>0: d.b-=1
            continue
        if a=="SIDESTEP":
            for m in "SNEW":
                c=(d.pos[0]+MOV[m][0],d.pos[1]+MOV[m][1])
                if not w.sense_obstacle(c) and c not in d.known: d.pos=c; out[-1]=out[-1][:5]+(f"SIDESTEP-{m}",); break
        else: d.pos=(d.pos[0]+MOV[a][0],d.pos[1]+MOV[a][1])
        d.b-=1
    return out
def show(title,out,d):
    print("--",title); print(" t | pos(before) | batt | layer | action")
    for t,p,b,bl,l,a in out: print(f"{t:2} | {str(p):11} | {b:3} | {l:22} | {a}")
    print(f" final pos={d.pos} battery={d.b} landed={d.landed} delivered={d.delivered}")
print("=== B1.1 scenarios ===")
w=World(); d=Drone((0,0),(0,6),(0,0),10,5); w.sudden=None; o=fly(w,d); show("S1 normal flight (no obstacle, battery 10)",o,d)
w=World(sudden=(3,(0,3))); d=Drone((0,0),(0,6),(0,0),10,5); o=fly(w,d); show("S2 sudden obstacle at (0,3) appearing at t=3, battery threshold 5  [=A1.5 trace scenario]",o,d); trace_s2=o
w=World(blocked=[(0,5),(1,6),(1,5)]); d=Drone((0,0),(0,6),(0,0),10,5)
o=fly(w,d); show("S3a boundary: goal reachable only through a gap at (0,7); low battery on the way (tests nearest-pad rule)",o,d)
w=World(blocked=[(0,5),(1,6),(0,7)]); d=Drone((0,0),(0,6),(0,0),14,5)
o=fly(w,d); show("S3c boundary: goal fully enclosed ((0,5),(1,6),(0,7) blocked) -> must return to base, not wander",o,d)
w=World(); d=Drone((0,0),(0,6),(0,0),3,5); o=fly(w,d); show("S3b boundary: battery 3 (< distance to goal 6)",o,d)
w=World(nofly=[(0,3),(1,3),(2,3)]); d=Drone((0,0),(0,6),(0,0),14,5); o=fly(w,d); show("S4 no-fly zone wall (0..2,3) forces detour",o,d)
# hand trace written BEFORE running (A1.5)
hand=[(1,(0,0),10,"E"),(2,(0,1),9,"E"),(3,(0,2),8,"SIDESTEP"),(4,(1,2),7,"E"),(5,(1,3),6,"E"),(6,(1,4),5,"E"),(7,(1,5),4,"E"),(8,(1,6),3,"N"),(9,(0,6),2,"LAND")]
hand_layer=["PLANNER","PLANNER","REACTIVE","PLANNER","PLANNER","BATTERY","BATTERY","BATTERY","BATTERY"]
print("\n=== B1.2 hand trace (A1.5) vs program trace, scenario S2 ===")
print(" t | hand: pos batt action layer             | program: pos batt action layer          | state/action | layer")
for h,hl,pr in zip(hand,hand_layer,trace_s2):
    pa=pr[5]; pl=pr[4].split("(")[0]
    ok=(h[1]==pr[1] and h[2]==pr[2] and (h[3]==pa or (h[3]=="SIDESTEP" and pa in "SNEW")))
    print(f"{h[0]:2} | {str(h[1]):9} {h[2]:3} {h[3]:9} {hl:9} | {str(pr[1]):9} {pr[2]:3} {pa:6} {pl:9} | {'same' if ok else 'DIFF'} | {'same' if hl==pl else 'DIFF'}")
# ---------------- Swarm coverage (A2/B1.3/B1.4) ----------------
def run_swarm(N,seed,fail_frac,mode,n=20,T=250,battery=140):
    r=np.random.RandomState(seed); g=n*n
    visits=np.zeros((n,n),int); phero=np.zeros((n,n))
    pos=[(r.randint(n),r.randint(n)) for _ in range(N)] if mode!="single" else [(0,0)]
    if mode=="single": N=1
    batt=[battery]*N; alive=[True]*N
    fail_t={}
    if fail_frac>0:
        k=int(round(fail_frac*N)); 
        for i in r.choice(N,k,replace=False): fail_t[i]=r.randint(20,T//2)
    cov=[]; moves=0; used=0; lat=[]
    for i,p in enumerate(pos): visits[p]+=1
    for t in range(T):
        phero*=0.98
        for i in range(N):
            if not alive[i]: continue
            if i in fail_t and t>=fail_t[i]: alive[i]=False; continue
            if batt[i]<=0: continue
            t0=time.perf_counter(); x,y=pos[i]; best=None;bs=1e9
            for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
                nx,ny=x+dx,y+dy
                if not(0<=nx<n and 0<=ny<n): continue
                sc=(visits[nx,ny]*2+phero[nx,ny]*(3 if mode=="swarm" else 0)) if mode in("swarm","single") else r.rand()   # local rule: go to least-visited/least-marked neighbour
                if mode=="single": sc=visits[nx,ny]*2+r.rand()*0.01
                else: sc+=r.rand()*0.01
                if sc<bs: bs=sc;best=(nx,ny)
            lat.append(time.perf_counter()-t0)
            pos[i]=best; visits[best]+=1; phero[best]+=1; batt[i]-=1; used+=1
        cov.append((visits>0).mean())
    unique=(visits>0).sum()
    return dict(cov=np.array(cov),final=cov[-1],red=visits.sum()/max(1,unique),battery=used/ N,lat=np.mean(lat)*1e3,success=cov[-1]>=0.9)
print("\n=== B1.3/B1.4 swarm vs single (20x20 area, T=250 steps, battery 140 moves, success = >=90% covered, 30 seeds) ===")
print("mode          N  fail | success%  cov@T  cov@50  redundancy  battery/drone  latency ms/decision")
import sys
rows=[]
def agg(mode,N,ff):
    rs=[run_swarm(N,s,ff,mode) for s in range(30)]
    return (np.mean([x['success'] for x in rs])*100,np.mean([x['final'] for x in rs]),np.mean([x['cov'][49] for x in rs]),np.mean([x['red'] for x in rs]),np.mean([x['battery'] for x in rs]),np.mean([x['lat'] for x in rs]))
r1=agg("single",1,0); print("single        1  0%%   | %6.1f  %6.3f  %6.3f  %8.2f  %10.1f  %10.4f"%r1)
for mode in ("random","swarm"):
    for N in (5,10,25,50):
        for ff in (0,.1,.3):
            if mode=="random" and ff>0: continue
            r_=agg(mode,N,ff); print(f"{mode:12} {N:3} {int(ff*100):3}%% | %6.1f  %6.3f  %6.3f  %8.2f  %10.1f  %10.4f"%r_)
