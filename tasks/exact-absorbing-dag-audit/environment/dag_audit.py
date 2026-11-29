#!/usr/bin/env python3
import json,sys
from fractions import Fraction as F
BASE=1000000000
def istr(n):
    if n==0:return "0"
    sign="-" if n<0 else "";n=abs(n);parts=[]
    while n:n,r=divmod(n,BASE);parts.append(r)
    return sign+str(parts[-1])+"".join(f"{x:09d}" for x in reversed(parts[:-1]))
def qstr(x):
    return str(x.numerator) if x.denominator==1 else str(x.numerator)+"/"+str(x.denominator)
def parse(x):return F(x)
def audit(doc):
    nodes=doc["nodes"];n=len(nodes);arcs=doc["arcs"];outs=sorted({x["fallback"] for x in nodes if x["fallback"] is not None});oi={x:i for i,x in enumerate(outs)};null=len(outs);k=null+1
    outgoing=[[] for _ in range(n)];parents=[[] for _ in range(n)];arcid={}
    weights=[];costs=[];tails=[];heads=[]
    for j,a in enumerate(arcs):
        arcid[a["id"]]=j;weights.append(a["weight"]);costs.append(parse(a["cost"]));tails.append(a["from"]);heads.append(a["to"]);outgoing[a["from"]].append(j);parents[a["to"]].append(a["from"])
    stats=[None]*n
    def terminal(i):
        z=lambda:[F(0) for _ in range(k)]
        p=z();o=nodes[i]["fallback"];p[null if o is None else oi[o]]=F(1);return p,z(),z(),z(),z(),z()
    def recompute(i):
        active=[j for j in outgoing[i] if weights[j]>0];total=sum(weights[j] for j in active)
        if total==0:stats[i]=terminal(i);return
        p=[F(0) for _ in range(k)];m=[F(0) for _ in range(k)];s=[F(0) for _ in range(k)];t=[F(0) for _ in range(k)];u=[F(0) for _ in range(k)];h=[F(0) for _ in range(k)]
        for j in active:
            q=F(weights[j],total);cp,cm,cs,ct,cu,ch=stats[heads[j]];c=costs[j]
            for o in range(k):
                p[o]+=q*cp[o];m[o]+=q*(cm[o]+c*cp[o]);s[o]+=q*(cs[o]+2*c*cm[o]+c*c*cp[o]);t[o]+=q*(ct[o]+cp[o]);u[o]+=q*(cu[o]+ct[o]+cp[o]);h[o]+=q*(ch[o]+c*ct[o]+c*cp[o])
        stats[i]=p,m,s,t,u,h
    for i in range(n-1,-1,-1):recompute(i)
    def answer(i):
        p,m,s,t,u,h=stats[i];mean=sum(m,F(0));second=sum(s,F(0));steps=sum(t,F(0));step2=sum(u,F(0));cross=sum(h,F(0))
        return{"probabilities":{o:qstr(p[j]) for j,o in enumerate(outs)},"expected_cost":qstr(mean),"variance":qstr(second-mean*mean),"conditional_cost":{o:(qstr(m[j]/p[j]) if p[j] else None) for j,o in enumerate(outs)},"expected_steps":qstr(steps),"variance_steps":qstr(step2-steps*steps),"cost_steps_covariance":qstr(cross-mean*steps),"conditional_cost_variance":{o:(qstr(s[j]/p[j]-(m[j]/sum(p))**2) if p[j] else None) for j,o in enumerate(outs)}}
    base=[answer(i) for i in doc.get("base_queries",[])]
    revisions=doc.get("revisions",[]);rid={"base":-1};children=[[] for _ in range(len(revisions)+1)]
    for i,r in enumerate(revisions):rid[r["id"]]=i;children[rid[r["parent"]]+1].append(i)
    results=[None]*len(revisions);stack=[(i,0,None) for i in reversed(children[0])]
    while stack:
        i,phase,undo=stack.pop();r=revisions[i]
        if phase==0:
            edits=r["edits"];js=[arcid[e["arc"]] for e in edits];seen=set();pending=[tails[js[0]]]
            while pending:
                x=pending.pop()
                if x in seen:continue
                seen.add(x);pending.extend(parents[x])
            affected=sorted(seen,reverse=True);oldstats=[stats[x] for x in affected];old=[(j,weights[j],costs[j]) for j in js]
            for j,edit in zip(js,edits):
                weights[j]=edit["weight"];costs[j]=parse(edit.get("cost","0"))
            for x in affected:recompute(x)
            results[i]={"id":r["id"],"answers":[answer(x) for x in r.get("queries",[])]}
            stack.append((i,1,(old,affected,oldstats)))
            for c in reversed(children[i+1]):stack.append((c,0,None))
        else:
            old,affected,oldstats=undo
            for j,w,c in old:weights[j],costs[j]=w,c
            for x,s in zip(affected,oldstats):stats[x]=s
    return{"base":base,"revisions":results}
def main():
    with open(sys.argv[1],encoding="utf-8") as f:doc=json.load(f)
    with open(sys.argv[2],"w",encoding="utf-8") as f:json.dump(audit(doc),f,ensure_ascii=False,separators=(",",":"))
if __name__=="__main__":main()
