import numpy as np
N=5
def run(starts,steps,label,order="NESW",sync=True):
    pos=list(starts); mark=np.zeros((N,N),int)
    for p in pos: mark[p]+=1
    print(label); print("start:",pos)
    for t in range(1,steps+1):
        snap=mark.copy(); new=[]
        for i,(x,y) in enumerate(pos):
            best=None;bs=None
            for d in order:
                dx,dy={"N":(-1,0),"E":(0,1),"S":(1,0),"W":(0,-1)}[d]; nx,ny=x+dx,y+dy
                if not(0<=nx<N and 0<=ny<N): continue
                sc=(snap if sync else mark)[nx,ny]
                if bs is None or sc<bs: bs=sc;best=(nx,ny)
            new.append(best)
            if not sync: mark[best]+=1; 
            pos[i]=best if not sync else pos[i]
        if sync:
            pos=new
            for p in pos: mark[p]+=1
        print(f" t={t}: drones at {pos}  cells covered={int((mark>0).sum())}/25  total visits={int(mark.sum())}")
    return mark
run([(0,0),(0,4),(4,2)],6,"A2.3 three drones, tie order N,E,S,W (visit-count rule, shared marks)")
m=run([(2,2),(2,2),(2,2)],6,"A2.4 FAILURE: three drones start in the same cell, synchronous moves, identical state")
print("marks:\n",m)
