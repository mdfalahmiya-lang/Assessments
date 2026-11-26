import numpy as np, time, random, re
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import precision_recall_fscore_support, confusion_matrix
I={
"open_alerts":(["which alerts are open","show me open alerts","list all unresolved alerts","what alerts are still active","any open alerts right now","display pending alerts","give me the active alert list","which intrusion alerts are not closed","show unresolved warnings","open alerts please"],
 ["what alerts are open","list the open alerts","tell me active alerts","are there unresolved alerts","show pending warnings"]),
"why_flagged":(["why was this flagged","explain why this connection was flagged","what made the model flag this","give the reason for this alert","why did the system raise this alarm","explain the alert reason","how did you decide this was an attack","what features triggered the flag","reason for flagging this flow","justify this detection"],
 ["why did you flag this","explain this flag","what triggered this alarm","reason this was detected","how was this flagged as attack"]),
"alert_count":(["how many alerts today","count the alerts raised today","what is the number of alerts","total alerts in the last hour","how many attacks were detected","tell me the alert count","number of intrusions detected today","how many warnings so far","give total detections","alerts count please"],
 ["how many alerts were raised","number of attacks today","count of detections","total number of alerts","how many intrusions so far"]),
"latest_alert":(["show the latest alert","what is the most recent alert","last alert details","newest alert please","when was the last alert","show recent detection","tell me the latest attack","latest warning details","what just got flagged","most recent intrusion"],
 ["latest alert","show the newest alert","what was the last alert","recent detection details","most recent attack"]),
"model_accuracy":(["what is the model accuracy","how accurate is the detector","show the precision and recall","what is the f1 score","how well does the model perform","tell me detection accuracy","model performance metrics","how good is the classifier","report accuracy of the system","current model quality"],
 ["how accurate is the model","show model metrics","what is the detector f1","model performance please","accuracy of the classifier"]),
"attack_types":(["what attack types can you detect","list the kinds of attacks","which intrusions are supported","what categories of attacks are known","show detectable attack classes","what threats do you recognise","types of attacks detected","name the attack classes","which attacks do you cover","supported attack categories"],
 ["which attack types are detected","list attack classes","what kinds of attacks exist","detectable threat types","attack categories please"]),
"system_status":(["is the system running","what is the system status","is the detector online","health check please","are you working properly","show device status","is the monitor active","system health report","is everything running fine","status of the edge device"],
 ["is the system online","give system status","is the device healthy","status check","are the sensors running"]),
"latency":(["what is the response latency","how fast is detection","time taken per sample","show inference latency","how long does a prediction take","detection speed please","latency of the model","what is the delay per flow","show processing time","how quick is the detector"],
 ["how fast is the model","inference time please","what is the latency","delay per sample","prediction speed"])}
OOS=["what is the weather today","tell me a joke","who won the cricket match","book a flight to delhi","play some music","what is the capital of france","recommend a good restaurant","translate hello into tamil","set an alarm for six","how do i cook rice","what is the stock price of tcs","open my email","tell me about movies","how tall is mount everest","remind me to buy milk"]
names=list(I); tx=[];ty=[]
for k,(tr,te) in I.items():
    for u in tr: tx.append(u); ty.append(k)
vec=TfidfVectorizer(ngram_range=(1,2),sublinear_tf=True).fit(tx); M=vec.transform(tx); ty=np.array(ty)
def predict(u,thr):
    s=(vec.transform([u])@M.T).toarray()[0]; i=int(s.argmax()); return (ty[i] if s[i]>=thr else "OOS"),s[i]
inx=[(u,k) for k,(tr,te) in I.items() for u in te]; oosx=[(u,"OOS") for u in OOS]
THR=0.30
def metrics(test,thr):
    yt=[k for _,k in test]; yp=[predict(u,thr)[0] for u,_ in test]; return yt,yp
yt,yp=metrics(inx+oosx,THR); labs=names+["OOS"]
P,R,F,S=precision_recall_fscore_support(yt,yp,labels=labs,zero_division=0)
print(f"=== B4.1 retrieval chatbot: 8 intents + OOS fallback, TF-IDF(1-2 gram) cosine, threshold={THR}; train {len(tx)} utt, test {len(inx)} in-scope + {len(oosx)} out-of-scope ===")
print("intent            precision recall  F1   support")
for l,p,r,f,s in zip(labs,P,R,F,S): print(f"{l:16}  {p:8.2f} {r:6.2f} {f:5.2f}  {s}")
print("accuracy overall = %.3f"%np.mean(np.array(yt)==np.array(yp)))
print("confusion matrix (rows true, cols pred) order:",labs); print(confusion_matrix(yt,yp,labels=labs))
t=[];
for u,_ in (inx+oosx)*20: t0=time.perf_counter(); predict(u,THR); t.append((time.perf_counter()-t0)*1e3)
print("response latency per query: mean %.2f ms, p95 %.2f ms"%(np.mean(t),np.percentile(t,95)))
vocab=sorted(set(w for u in tx for w in u.split()))
def corrupt(u,wer,rng):
    out=[]
    for w in u.split():
        if rng.rand()<wer:
            c=rng.choice(["sub","del","ins"])
            if c=="sub": out.append(rng.choice(vocab))
            elif c=="ins": out+= [w,rng.choice(vocab)]
        else: out.append(w)
    return " ".join(out) if out else "um"
print("\n=== B4.2 simulated ASR errors (avg of 20 corruptions per utterance, threshold 0.30) ===")
print("WER   intent-acc(in-scope)  OOS-detect(correct reject)  false-accept rate(OOS accepted)")
rng=np.random.RandomState(0)
for wer in (0,.1,.2,.3):
    ia=[];od=[]
    for rep in range(20):
        ia+= [predict(corrupt(u,wer,rng),THR)[0]==k for u,k in inx]
        od+= [predict(corrupt(u,wer,rng),THR)[0]=="OOS" for u,_ in oosx]
    print(f"{int(wer*100):3}%  {np.mean(ia):12.3f}          {np.mean(od):12.3f}               {1-np.mean(od):10.3f}")
print("\nthreshold sweep at WER=20%:  thr | in-scope acc | OOS reject | false-accept | in-scope wrongly rejected")
rng=np.random.RandomState(1); curve=[]
for thr in (0.0,.1,.2,.3,.4,.5,.6):
    ia=[];od=[];rej=[]
    for rep in range(20):
        for u,k in inx: p=predict(corrupt(u,.2,rng),thr)[0]; ia.append(p==k); rej.append(p=="OOS")
        for u,_ in oosx: od.append(predict(corrupt(u,.2,rng),thr)[0]=="OOS")
    curve.append((thr,np.mean(ia),np.mean(od),1-np.mean(od),np.mean(rej))); print(f"{thr:>27.1f} | {np.mean(ia):12.3f} | {np.mean(od):10.3f} | {1-np.mean(od):12.3f} | {np.mean(rej):.3f}")
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
c=np.array(curve); plt.figure(figsize=(4.8,3)); plt.plot(c[:,0],c[:,1],label="in-scope acc"); plt.plot(c[:,0],c[:,2],label="OOS rejected"); plt.plot(c[:,0],c[:,3],label="false-accept"); plt.xlabel("confidence threshold"); plt.legend(fontsize=7); plt.title("Threshold sweep, WER 20%",fontsize=9); plt.tight_layout(); plt.savefig("thr.png",dpi=130)
