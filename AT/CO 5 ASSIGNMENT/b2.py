import numpy as np, itertools, random
SYMS=["noise_high","vibration_high","pressure_low","flow_low","temp_high","leak_visible","current_high","suction_low","lube_low","shaft_play"]
FAULTS=["cavitation","bearing_wear","seal_leak","impeller_clog","motor_overheat"]
PROF={"cavitation":dict(noise_high=.95,vibration_high=.8,pressure_low=.8,flow_low=.6,suction_low=.9),
"bearing_wear":dict(noise_high=.7,vibration_high=.95,temp_high=.6,lube_low=.5,shaft_play=.8),
"seal_leak":dict(leak_visible=.95,pressure_low=.5,flow_low=.3),
"impeller_clog":dict(flow_low=.95,pressure_low=.6,current_high=.7,vibration_high=.3),
"motor_overheat":dict(temp_high=.95,current_high=.85,noise_high=.2,lube_low=.1)}
r=np.random.RandomState(7); cases=[]
for rep in range(6):
    for f in FAULTS:
        cases.append(({s:bool(r.rand()<PROF[f].get(s,.05)) for s in SYMS},f))
r2=np.random.RandomState(8); order=r2.permutation(30)
train=[cases[i] for i in order[:15]]; hold=[cases[i] for i in order[15:]]
# NOTE: cases are SYNTHETIC (sampled from per-fault symptom profiles) because no expert-labelled dataset is available offline.
RULE_TEXT="""R1: IF suction_low AND noise_high THEN cavitation PRIORITY 3
R2: IF noise_high AND vibration_high AND pressure_low THEN cavitation PRIORITY 2
R3: IF suction_low AND pressure_low THEN cavitation PRIORITY 1
R4: IF shaft_play THEN bearing_wear PRIORITY 3
R5: IF vibration_high AND temp_high AND lube_low THEN bearing_wear PRIORITY 3
R6: IF vibration_high AND noise_high AND NOT suction_low THEN bearing_wear PRIORITY 2
R7: IF lube_low AND vibration_high THEN bearing_wear PRIORITY 1
R8: IF leak_visible THEN seal_leak PRIORITY 3
R9: IF pressure_low AND leak_visible THEN seal_leak PRIORITY 3
R10: IF pressure_low AND flow_low AND NOT noise_high AND NOT current_high THEN seal_leak PRIORITY 1
R11: IF flow_low AND current_high THEN impeller_clog PRIORITY 3
R12: IF flow_low AND pressure_low AND NOT suction_low THEN impeller_clog PRIORITY 2
R13: IF flow_low AND NOT noise_high AND NOT temp_high THEN impeller_clog PRIORITY 1
R14: IF temp_high AND current_high THEN motor_overheat PRIORITY 3
R15: IF temp_high AND NOT vibration_high THEN motor_overheat PRIORITY 2
R16: IF current_high AND NOT flow_low THEN motor_overheat PRIORITY 1"""
def parse(line):
    rid,rest=line.split(":",1); cond,rest2=rest.strip()[3:].split(" THEN "); fault,prio=rest2.split(" PRIORITY ")
    conds=[]
    for c in cond.split(" AND "):
        c=c.strip(); conds.append((c[4:],False) if c.startswith("NOT ") else (c,True))
    return dict(id=rid.strip(),conds=conds,fault=fault.strip(),prio=int(prio))
class Shell:
    def __init__(s,rules): s.rules=[parse(l) for l in rules.splitlines()]
    def add_rule(s,text): s.rules.append(parse(text))          # knowledge acquisition: no engine change
    def edit_rule(s,rid,text): s.rules=[parse(text) if x["id"]==rid else x for x in s.rules]
    def fires(s,wm): return [ru for ru in s.rules if all(wm.get(k,None)==v for k,v in ru["conds"])]   # missing evidence -> condition NOT satisfied
    def diagnose(s,wm,strategy="specificity"):
        cs=s.fires(wm)
        if not cs: return None,[],cs
        idx={ru["id"]:i for i,ru in enumerate(s.rules)}
        if strategy=="specificity": key=lambda ru:(len(ru["conds"]),ru["prio"])
        elif strategy=="priority": key=lambda ru:(ru["prio"],len(ru["conds"]))
        elif strategy=="recency": key=lambda ru:idx[ru["id"]]
        elif strategy=="first": key=lambda ru:-idx[ru["id"]]
        win=max(cs,key=key); return win["fault"],win,cs
    def how(s,wm,strategy="specificity"):
        f,win,cs=s.diagnose(wm,strategy)
        if f is None: return "No rule fired: not enough evidence."
        ev=", ".join(f"{k}={'yes' if v else 'no'}" for k,v in win["conds"])
        return f"HOW: concluded {f} by {win['id']} ({ev}); {len(cs)} rule(s) fired: {[c['id'] for c in cs]}; chosen by {strategy}."
    def why(s,symptom): return f"WHY ask '{symptom}'? Used by rules "+str([ru["id"]+"->"+ru["fault"] for ru in s.rules if any(k==symptom for k,_ in ru["conds"])])
def evaluate(sh,cs,strategy="specificity"):
    y=[f for _,f in cs]; p=[sh.diagnose(w,strategy)[0] for w,_ in cs]
    acc=np.mean([a==b for a,b in zip(y,p)]); out={}
    for f in FAULTS:
        tp=sum(a==f and b==f for a,b in zip(y,p)); fp=sum(a!=f and b==f for a,b in zip(y,p)); fn=sum(a==f and b!=f for a,b in zip(y,p))
        out[f]=(tp/(tp+fp) if tp+fp else float("nan"),tp/(tp+fn) if tp+fn else float("nan"))
    return acc,out,p
sh=Shell(RULE_TEXT)
print(f"=== B2.1 Shell with {len(sh.rules)} rules, {len(FAULTS)} faults; rules written on 15 training cases, tested on 15 held-out (synthetic cases) ===")
for name,cs in (("TRAIN(15)",train),("HOLD-OUT(15)",hold)):
    acc,pr,p=evaluate(sh,cs); print(f"{name}: accuracy={acc:.3f}  no-diagnosis={sum(x is None for x in p)}  mean rules fired/case={np.mean([len(sh.fires(w)) for w,_ in cs]):.2f}")
    print("  fault           precision recall"); 
    for f,(a,b) in pr.items(): print(f"  {f:14} {a:9.2f} {b:6.2f}")
print("sample explanations (hold-out):")
for w,f in hold[:3]:
    print(" true:",f,"|",sh.how(w)); 
print(sh.why("suction_low"))
print("\n=== B2.2 Adversarial cases: prediction vs outcome (strategies: specificity / priority / recency) ===")
base={s:False for s in SYMS}
def mk(**k): d=dict(base); d.update(k); return d
adv=[("A1 conflict: leak_visible + shaft_play (R8 seal_leak p3 vs R4 bearing_wear p3, both 1 condition)",mk(leak_visible=True,shaft_play=True),"specificity: tie on length+prio -> max() keeps FIRST seen = bearing_wear (R4); priority: same; recency: last rule = seal_leak"),
("A2 missing evidence: noise+vibration true, suction_low sensor UNREADABLE (key absent; R6 needs NOT suction_low)",{k:v for k,v in mk(noise_high=True,vibration_high=True).items() if k!="suction_low"},"no suction_low key -> R6 cannot fire -> expect NO diagnosis"),
("A3 conflict by specificity: suction_low+noise_high+shaft_play",mk(suction_low=True,noise_high=True,shaft_play=True),"R1(cavitation,2 conds) vs R4(bearing,1 cond): specificity->cavitation; priority tie 3/3 -> falls to length -> cavitation; recency -> bearing_wear"),
("A4 generic rule beats specific: temp_high+current_high+vibration_high",mk(temp_high=True,current_high=True,vibration_high=True),"R14 motor (p3, 2 conds) only; R15 blocked by vibration_high -> motor_overheat under all strategies")]
for name,w,pred in adv:
    res={st:sh.diagnose(w,st)[0] for st in ("specificity","priority","recency")}
    print(name); print("  PREDICTION:",pred); print("  OUTCOME   :",res)
# order dependence
w=mk(leak_visible=True,shaft_play=True); import copy
sh2=Shell(RULE_TEXT); sh2.rules=sh2.rules[::-1]
print("Order dependence (A1 with rule list reversed):",{st:sh2.diagnose(w,st)[0] for st in ("specificity","priority","recency","first")},"vs original order:",{st:sh.diagnose(w,st)[0] for st in ("specificity","priority","recency","first")})
print("\nStrategy comparison on hold-out + 30-case total accuracy:")
for st in ("specificity","priority","recency"):
    print(f"  {st:12} hold-out acc={evaluate(sh,hold,st)[0]:.3f}  all-30 acc={evaluate(sh,cases,st)[0]:.3f}")
print("\n=== B2.3 Knowledge acquisition at run time + regression ===")
before=[sh.diagnose(w)[0] for w,_ in cases]
sh.add_rule("R17: IF temp_high AND lube_low AND shaft_play THEN bearing_wear PRIORITY 4")
sh.edit_rule("R15","R15: IF temp_high AND NOT vibration_high AND NOT lube_low THEN motor_overheat PRIORITY 2")
after=[sh.diagnose(w)[0] for w,_ in cases]
chg=[(i,b,a,cases[i][1]) for i,(b,a) in enumerate(zip(before,after)) if b!=a]
print("Added R17 (new rule) and edited R15 (extra condition NOT lube_low) with engine code unchanged.")
print("diagnoses changed:",len(chg),"of 30;",chg if chg else "none","(format: case, before, after, truth)")
print(f"accuracy before={np.mean([b==c[1] for b,c in zip(before,cases)]):.3f} after={np.mean([a==c[1] for a,c in zip(after,cases)]):.3f}")
