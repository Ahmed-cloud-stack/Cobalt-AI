"""Revision-2 independent cases for exact-absorbing-dag-audit.

No candidate/reference implementation is imported.  The small oracle propagates
raw joint moments directly from the stochastic definition.
"""
from fractions import Fraction as F
import random
import sys

if hasattr(sys, "set_int_max_str_digits"):
    sys.set_int_max_str_digits(0)


def rat(x):
    x = F(x)
    return str(x.numerator) if x.denominator == 1 else f"{x.numerator}/{x.denominator}"


def node(fallback=None): return {"fallback": fallback}


def arc(i, u, v, w, c=0):
    return {"id": i, "from": u, "to": v, "weight": w, "cost": rat(c)}


def formatted(row, outcomes):
    # p, outcome E[C 1_o], outcome E[C^2 1_o], E[C], E[C^2],
    # E[S], E[S^2], E[CS]
    p, oc1, oc2, cm, c2, sm, s2, cs = row
    return {"probabilities": {o: rat(p.get(o, 0)) for o in outcomes},
            "expected_cost": rat(cm), "variance": rat(c2-cm*cm),
            "expected_steps": rat(sm), "variance_steps": rat(s2-sm*sm),
            "cost_steps_covariance": rat(cs-cm*sm),
            "conditional_cost": {
                o: (rat(oc1[o]/p[o]) if p.get(o) else None) for o in outcomes},
            "conditional_cost_variance": {
                o: (rat(oc2[o]/p[o]-(oc1[o]/p[o])**2) if p.get(o) else None)
                for o in outcomes}}


def exact_answers(data, weights=None, costs=None, queries=None):
    arcs = data["arcs"]
    weights = list(weights if weights is not None else (a["weight"] for a in arcs))
    costs = list(costs if costs is not None else (F(a["cost"]) for a in arcs))
    outgoing = [[] for _ in data["nodes"]]
    for k, a in enumerate(arcs): outgoing[a["from"]].append(k)
    rows = [None]*len(outgoing)
    for u in range(len(rows)-1, -1, -1):
        live = [k for k in outgoing[u] if weights[k] > 0]
        if not live:
            o = data["nodes"][u]["fallback"]
            rows[u] = ({o:F(1)}, {o:F(0)}, {o:F(0)}, F(0), F(0), F(0), F(0), F(0))
            continue
        total = sum(weights[k] for k in live)
        p, oc1, oc2 = {}, {}, {}
        cm=c2=sm=s2=cs=F(0)
        for k in live:
            a, c, q = arcs[k], costs[k], F(weights[k], total)
            cp, cf, cg, xm, x2, tm, t2, xt = rows[a["to"]]
            cm += q*(c+xm)
            c2 += q*(c*c+2*c*xm+x2)
            sm += q*(1+tm)
            s2 += q*(1+2*tm+t2)
            cs += q*(c + c*tm + xm + xt)
            for o, chance in cp.items():
                p[o] = p.get(o,F(0))+q*chance
                oc1[o] = oc1.get(o,F(0))+q*(cf[o]+c*chance)
                oc2[o] = oc2.get(o,F(0))+q*(cg[o]+2*c*cf[o]+c*c*chance)
        rows[u] = p,oc1,oc2,cm,c2,sm,s2,cs
    outcomes = sorted({n["fallback"] for n in data["nodes"] if n["fallback"] is not None})
    return [formatted(rows[q], outcomes) for q in (data["base_queries"] if queries is None else queries)]


def exact_output(data):
    by_id = {a["id"]:k for k,a in enumerate(data["arcs"])}
    versions = {"base":([a["weight"] for a in data["arcs"]],
                        [F(a["cost"]) for a in data["arcs"]])}
    answer = {"base":exact_answers(data), "revisions":[]}
    for r in data["revisions"]:
        w,c = (x.copy() for x in versions[r["parent"]])
        for edit in r["edits"]:
            k=by_id[edit["arc"]]; w[k]=edit["weight"]
            if "cost" in edit: c[k]=F(edit["cost"])
        versions[r["id"]]=(w,c)
        answer["revisions"].append({"id":r["id"],
                                    "answers":exact_answers(data,w,c,r["queries"])})
    return answer


def examples():
    yield "null-and-zero-visible", {"nodes":[node("unused"),node("win"),node(None),node("zero")],
        "arcs":[arc("a",0,1,1,"1/3"),arc("b",0,2,2,"7/2"),arc("off",0,3,0,999)],
        "base_queries":[0,1,2,3],"revisions":[]}
    # Both edited tails feed the same ancestors: their reverse cones overlap at 0,1.
    yield "overlap-and-rollback", {"nodes":[node("root"),node(),node(),node("x"),node("y")],
        "arcs":[arc("01",0,1,2,1),arc("02",0,2,3,-1),arc("13",1,3,1,2),
                arc("14",1,4,1,4),arc("23",2,3,1,6),arc("24",2,4,1,8)],
        "base_queries":[0], "revisions":[
          {"id":"both","parent":"base","edits":[{"arc":"13","weight":7,"cost":"1/7"},
             {"arc":"23","weight":0},{"arc":"14","weight":0,"cost":"99"}],"queries":[0,1,2]},
          {"id":"sibling","parent":"base","edits":[{"arc":"13","weight":0},
             {"arc":"23","weight":9,"cost":"-5/3"}],"queries":[0]},
          {"id":"rollback-branch","parent":"both","edits":[{"arc":"13","weight":1,"cost":"2"},
             {"arc":"14","weight":1,"cost":"4"},{"arc":"23","weight":1}],"queries":[0]},
          {"id":"switch-root","parent":"sibling","edits":[{"arc":"01","weight":0},
             {"arc":"02","weight":0}],"queries":[0]}]}


def random_cases(count=40, seed=0xA8D17):
    rng=random.Random(seed); labels=[None,"a","b","a","rare"]
    for z in range(count):
        n=rng.randrange(2,11); nodes=[node(rng.choice(labels)) for _ in range(n)]; arcs=[]
        for u in range(n-1):
            vs=list(range(u+1,n)); rng.shuffle(vs)
            for v in vs[:rng.randrange(min(4,len(vs))+1)]:
                arcs.append(arc(f"e{len(arcs)}",u,v,rng.randrange(6),
                                F(rng.randrange(-20,21),rng.randrange(1,10))))
        revisions=[]
        for i in range(rng.randrange(1,11) if arcs else 0):
            chosen=rng.sample(arcs,rng.randrange(1,min(4,len(arcs))+1)); edits=[]
            for a in chosen:
                e={"arc":a["id"],"weight":rng.randrange(7)}
                if rng.randrange(3): e["cost"]=rat(F(rng.randrange(-30,31),rng.randrange(1,13)))
                edits.append(e)
            revisions.append({"id":f"r{i}","parent":rng.choice(["base"]+[f"r{k}" for k in range(i)]),
                "edits":edits,"queries":rng.sample(range(n),rng.randrange(1,min(4,n)+1))})
        yield f"random-{z:02}",{"nodes":nodes,"arcs":arcs,"base_queries":list(range(n)),
                                "revisions":revisions}


def deterministic_answer(outcomes, outcome, cost, steps):
    p={o:("1" if o==outcome else "0") for o in outcomes}
    nulls={o:(rat(cost) if o==outcome else None) for o in outcomes}
    zero_var={o:("0" if o==outcome else None) for o in outcomes}
    return {"probabilities":p,"expected_cost":rat(cost),"variance":"0",
            "expected_steps":rat(steps),"variance_steps":"0","cost_steps_covariance":"0",
            "conditional_cost":nulls,"conditional_cost_variance":zero_var}


def huge_rationals():
    a,b,c=10**80+7,10**77+33,10**75+91
    costs=[F(a+2,b),F(-b,c),F(a*b+1,c)]; weights=[F(a),F(b),F(c)]; total=sum(weights)
    data={"nodes":[node(),node("x"),node("y"),node(None)],
          "arcs":[arc("x",0,1,a,costs[0]),arc("y",0,2,b,costs[1]),arc("n",0,3,c,costs[2])],
          "base_queries":[0],"revisions":[]}
    p={"x":weights[0]/total,"y":weights[1]/total,None:weights[2]/total}
    oc1={o:p[o]*x for o,x in zip(("x","y",None),costs)}
    oc2={o:p[o]*x*x for o,x in zip(("x","y",None),costs)}
    mean=sum(w*x for w,x in zip(weights,costs))/total
    second=sum(w*x*x for w,x in zip(weights,costs))/total
    row=p,oc1,oc2,mean,second,F(1),F(1),mean
    return data,{"base":[formatted(row,["x","y"])],"revisions":[]}


def deep_chain(length=10000):
    data={"nodes":[node() for _ in range(length)]+[node("bottom")],
          "arcs":[arc(f"e{i}",i,i+1,1,F((-1)**i,(i+1)*(i+2))) for i in range(length)],
          "base_queries":[0,length//2,length],"revisions":[]}
    answers=[]
    for start in data["base_queries"]:
        cost=sum((F((-1)**i,(i+1)*(i+2)) for i in range(start,length)),F(0))
        answers.append(deterministic_answer(["bottom"],"bottom",cost,length-start))
    return data,{"base":answers,"revisions":[]}


def diamond_chain(count=900):
    nodes=[node() for _ in range(3*count)]+[node("done")]; arcs=[]
    mean=variance=F(0)
    for k in range(count):
        s,l,r,n=3*k,3*k+1,3*k+2,3*k+3
        arcs += [arc(f"sl{k}",s,l,2*k+1,F(1,k+2)),arc(f"sr{k}",s,r,2*k+3,F(-1,k+3)),
                 arc(f"ln{k}",l,n,1,F(k+1,7)),arc(f"rn{k}",r,n,1,F(2*k+1,11))]
        p=F(2*k+1,4*k+4); x=F(1,k+2)+F(k+1,7); y=F(-1,k+3)+F(2*k+1,11)
        m=p*x+(1-p)*y; mean+=m; variance+=p*x*x+(1-p)*y*y-m*m
    answer={"probabilities":{"done":"1"},"expected_cost":rat(mean),"variance":rat(variance),
        "expected_steps":rat(2*count),"variance_steps":"0","cost_steps_covariance":"0",
        "conditional_cost":{"done":rat(mean)},"conditional_cost_variance":{"done":rat(variance)}}
    return {"nodes":nodes,"arcs":arcs,"base_queries":[0],"revisions":[]}, \
           {"base":[answer],"revisions":[]}


def sparse_forest(width=16, length=1250):
    """All 20,000 states reach one of 16 outcomes; dense per-outcome caches waste memory."""
    nodes=[]; arcs=[]; starts=[]; labels=[f"outcome-{i:02}" for i in range(width)]
    for branch,label in enumerate(labels):
        start=len(nodes); starts.append(start)
        nodes += [node() for _ in range(length-1)] + [node(label)]
        arcs += [arc(f"s{branch}-{i}",start+i,start+i+1,1,0) for i in range(length-1)]
    expected=[deterministic_answer(labels,labels[i],0,length-1) for i in range(width)]
    return {"nodes":nodes,"arcs":arcs,"base_queries":starts,"revisions":[]}, \
           {"base":expected,"revisions":[]}


def sparse_revision_stress(length=1000, revisions=400):
    labels=[f"terminal-{i:02}" for i in range(16)]
    nodes=[node() for _ in range(length)]+[node(labels[0])]+[node(x) for x in labels[1:]]
    arcs=[arc(f"r{i}",i,i+1,1,0) for i in range(length)]
    data={"nodes":nodes,"arcs":arcs,"base_queries":[],"revisions":[]}
    expected={"base":[],"revisions":[]}
    for i in range(revisions):
        cost=F((-1)**i*(i+1),i+2); ident=f"v{i}"
        data["revisions"].append({"id":ident,"parent":"base",
            "edits":[{"arc":f"r{length-1}","weight":1,"cost":rat(cost)}],"queries":[0]})
        expected["revisions"].append({"id":ident,
            "answers":[deterministic_answer(labels,labels[0],cost,length)]})
    return data,expected


def locality_history(tiles=2000,revisions=6000,seed=927401):
    rng=random.Random(seed); nodes=[]; arcs=[]
    for t in range(tiles):
        nodes += [node("fallback"),node("yes"),node(None)]
        arcs += [arc(f"t{t}a",3*t,3*t+1,1+t%7,F(t-3,t+1)),
                 arc(f"t{t}b",3*t,3*t+2,1+t%11,F(2*t+1,t+2))]
    data={"nodes":nodes,"arcs":arcs,"base_queries":[],"revisions":[]}
    parents=[None]; changes=[{}]; memo={}
    def value(version,k):
        trail=[]
        while version and (version,k) not in memo:
            trail.append((version,k))
            if k in changes[version]: memo[version,k]=changes[version][k]; break
            version=parents[version]
        ans=memo.get((version,k),(arcs[k]["weight"],F(arcs[k]["cost"])))
        for key in trail: memo[key]=ans
        return ans
    def answer(version,t):
        w0,c0=value(version,2*t); w1,c1=value(version,2*t+1)
        if not w0 and not w1:
            return deterministic_answer(["fallback","yes"],"fallback",0,0)
        total=w0+w1; p=F(w0,total); probs={"yes":p,None:1-p}
        oc1={"yes":p*c0,None:(1-p)*c1}; oc2={"yes":p*c0*c0,None:(1-p)*c1*c1}
        mean=p*c0+(1-p)*c1; second=p*c0*c0+(1-p)*c1*c1
        return formatted((probs,oc1,oc2,mean,second,F(1),F(1),mean),["fallback","yes"])
    expected={"base":[],"revisions":[]}
    for i in range(revisions):
        parent=i if i<700 or i%4==0 else rng.randrange(i+1)
        selected=rng.sample(range(tiles),rng.randrange(1,5)); edits=[]; delta={}
        for t in selected:
            k=2*t+rng.randrange(2); w=rng.randrange(10**6)
            c=F(rng.randrange(-10**9,10**9),rng.randrange(1,10**5))
            edits.append({"arc":arcs[k]["id"],"weight":w,"cost":rat(c)}); delta[k]=(w,c)
        other=(selected[0]+1+rng.randrange(tiles-1))%tiles
        data["revisions"].append({"id":f"r{i}","parent":"base" if not parent else f"r{parent-1}",
                                  "edits":edits,"queries":[3*selected[0],3*other]})
        parents.append(parent); changes.append(delta)
        expected["revisions"].append({"id":f"r{i}",
            "answers":[answer(i+1,selected[0]),answer(i+1,other)]})
    return data,expected


def small_cases(): yield from examples(); yield from random_cases()
def large_cases():
    yield "huge-rationals",*huge_rationals()
    yield "deep-chain",*deep_chain()
    yield "diamond-dedup",*diamond_chain()
    yield "sparse-20000x16",*sparse_forest()
    yield "sparse-revisions-400000",*sparse_revision_stress()
    yield "revision-locality",*locality_history()


if __name__ == "__main__":
    for _,case in small_cases(): exact_output(case)
    for name,(case,want) in (("huge",huge_rationals()),("deep",deep_chain()),("diamond",diamond_chain())):
        assert exact_output(case)==want,name
    denominator=deep_chain()[1]["base"][0]["expected_cost"].partition("/")[2]
    assert len(denominator)>4300
    print("revision-2 cases self-check passed")
