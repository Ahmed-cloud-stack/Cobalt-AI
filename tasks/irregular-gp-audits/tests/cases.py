import math,random
from decimal import Decimal,localcontext
KEYS=("log_rate","log_signal_variance","log_noise_scale")
def inverse(a):
    n=len(a);m=[row[:] + [1.0 if i==j else 0.0 for j in range(n)] for i,row in enumerate(a)]
    for k in range(n):
        p=max(range(k,n),key=lambda i:abs(m[i][k]));m[k],m[p]=m[p],m[k];z=m[k][k]
        for j in range(2*n):m[k][j]/=z
        for i in range(n):
            if i!=k:
                z=m[i][k]
                for j in range(2*n):m[i][j]-=z*m[k][j]
    return[row[n:] for row in m]
def base_dense(doc):
    p=doc["parameters"];rs=doc["rows"];n=len(rs);s=p["signal_variance"]
    K=[[s*math.exp(-p["rate"]*abs(rs[i]["tick"]-rs[j]["tick"])) for j in range(n)] for i in range(n)]
    for i,r in enumerate(rs):K[i][i]+=p["noise_scale"]*r["sd"]**2
    L=[[0.0]*n for _ in range(n)];logdet=0.0
    for i in range(n):
        for j in range(i+1):
            v=K[i][j]-sum(L[i][q]*L[j][q] for q in range(j))
            L[i][j]=math.sqrt(v) if i==j else v/L[j][j]
        logdet+=2*math.log(L[i][i])
    y=[r["y"] for r in rs];z=[]
    for i in range(n):z.append((y[i]-sum(L[i][j]*z[j] for j in range(i)))/L[i][i])
    ll=-.5*(n*math.log(2*math.pi)+logdet+sum(x*x for x in z));Q=inverse(K);aud=[None]*n;groups={};claimed=set()
    for i,r in enumerate(rs):
        if "panel" in r:groups.setdefault(r["panel"],[]).append(i);claimed.add(i)
    groups.update({f"@{i}":[i] for i in range(n) if i not in claimed});qy=[sum(Q[i][j]*y[j] for j in range(n)) for i in range(n)]
    for inds in groups.values():
        A=inverse([[Q[i][j] for j in inds] for i in inds])
        for a,i in enumerate(inds):aud[i]=(y[i]-sum(A[a][b]*qy[j] for b,j in enumerate(inds)),A[a][a])
    if claimed:
        with localcontext() as ctx:
            ctx.prec=80;rate=Decimal(str(p["rate"]));sig=Decimal(str(s));scale=Decimal(str(p["noise_scale"]));D=[[sig*(-rate*Decimal(abs(rs[i]["tick"]-rs[j]["tick"]))).exp() for j in range(n)] for i in range(n)]
            for i,r in enumerate(rs):D[i][i]+=scale*Decimal(str(r["sd"]))**2
            def di(a):
                z=len(a);m=[a[i][:]+[Decimal(i==j) for j in range(z)] for i in range(z)]
                for k in range(z):
                    q=max(range(k,z),key=lambda i:abs(m[i][k]));m[k],m[q]=m[q],m[k];v=m[k][k]
                    for j in range(2*z):m[k][j]/=v
                    for i in range(z):
                        if i!=k:
                            v=m[i][k]
                            for j in range(2*z):m[i][j]-=v*m[k][j]
                return[r[z:] for r in m]
            allset=set(range(n));yd=[Decimal(str(x)) for x in y]
            for inds in groups.values():
                o=sorted(allset-set(inds));qi=di([[D[i][j] for j in o] for i in o]) if o else []
                wy=[sum(qi[a][b]*yd[j] for b,j in enumerate(o)) for a in range(len(o))]
                for i in inds:
                    mu=sum(D[i][j]*wy[a] for a,j in enumerate(o)) if o else Decimal(0);va=D[i][i]-sum(D[i][j]*sum(qi[a][b]*D[k][i] for b,k in enumerate(o)) for a,j in enumerate(o)) if o else D[i][i];aud[i]=(float(mu),float(va))
    return ll,aud
def numeric_expected(doc,h=2e-5,basefun=base_dense):
    ll,a=basefun(doc);gp=[0.0]*3;mg=[[0.0]*3 for _ in a];vg=[[0.0]*3 for _ in a]
    import copy
    for k,key in enumerate(("rate","signal_variance","noise_scale")):
        hi=copy.deepcopy(doc);lo=copy.deepcopy(doc);hi["parameters"][key]*=math.exp(h);lo["parameters"][key]*=math.exp(-h)
        lh,ah=basefun(hi);llow,al=basefun(lo);gp[k]=(lh-llow)/(2*h)
        for i in range(len(a)):mg[i][k]=(ah[i][0]-al[i][0])/(2*h);vg[i][k]=(math.log(ah[i][1])-math.log(al[i][1]))/(2*h)
    return{"log_likelihood":ll,"gradient":dict(zip(KEYS,gp)),"audits":[{"row":i,"mean":x[0],"variance":x[1],"mean_gradient":dict(zip(KEYS,mg[i])),"log_variance_gradient":dict(zip(KEYS,vg[i]))} for i,x in enumerate(a)]}
def message_base(doc):
    p=doc["parameters"];rs=doc["rows"];rate=p["rate"];s=p["signal_variance"];scale=p["noise_scale"];fm=[];fv=[];m=0.;v=s;ll=0.
    for i,r in enumerate(rs):
        if i:
            rho=math.exp(-rate*(r["tick"]-rs[i-1]["tick"]));v=rho*rho*v+s*(-math.expm1(-2*rate*(r["tick"]-rs[i-1]["tick"])));m*=rho
        fm.append(m);fv.append(v);R=scale*r["sd"]**2;F=v+R;e=r["y"]-m;ll-=.5*(math.log(2*math.pi*F)+e*e/F);m+=v/F*e;v=v*R/F
    J=h=0.;aud=[None]*len(rs)
    for i in range(len(rs)-1,-1,-1):
        pc=1/fv[i]+J;aud[i]=((fm[i]/fv[i]+h)/pc,1/pc+scale*rs[i]["sd"]**2);R=scale*rs[i]["sd"]**2;J+=1/R;h+=rs[i]["y"]/R
        if i:
            rho=math.exp(-rate*(rs[i]["tick"]-rs[i-1]["tick"]));q=s*(-math.expm1(-2*rate*(rs[i]["tick"]-rs[i-1]["tick"])));T=1+q*J;J=rho*rho*J/T;h=rho*h/T
    return ll,aud
def stable_dense_base(doc):
    return message_base(doc)[0],base_dense(doc)[1]
def small_cases(sample):
    docs=[("sample",sample)];rng=random.Random(4412)
    docs += [("single",{"parameters":{"rate":1e-18,"signal_variance":3.0,"noise_scale":1e-8},"rows":[{"tick":0,"y":2.0,"sd":1e-6}]})]
    docs += [("near-rank-panel",{"parameters":{"rate":1e-12,"signal_variance":1000000.,"noise_scale":1e-8},"rows":[{"tick":i,"y":.2*i-.4,"sd":1e-6,**({"panel":"tiny"} if i in (1,4) else {})} for i in range(6)]})]
    for z in range(9):
        n=2+rng.randrange(7);ticks=[];x=-20
        for _ in range(n):x+=1+rng.randrange(12);ticks.append(x)
        d={"parameters":{"rate":10**rng.uniform(-4,1),"signal_variance":10**rng.uniform(-2,2),"noise_scale":10**rng.uniform(-4,1)},"rows":[{"tick":ticks[i],"y":rng.uniform(-2,2),"sd":10**rng.uniform(-3,.5)} for i in range(n)]}
        if n>=4:d["rows"][0]["panel"]="p";d["rows"][0]["sd"]=1.0;d["rows"][n-1]["panel"]="p";d["rows"][n-1]["sd"]=1.0
        docs.append((f"dense-{z}",d))
    return[(n,d,numeric_expected(d,basefun=(stable_dense_base if n=="near-rank-panel" else base_dense))) for n,d in docs]
def coupled_case(n=30000):
    return{"parameters":{"rate":.007,"signal_variance":1.7,"noise_scale":.3},"rows":[{"tick":i,"y":math.sin(i*.013)+.1*math.cos(i*.031),"sd":.2+(i%7)*.03} for i in range(n)]}
def independent_case(n=60000):
    return{"parameters":{"rate":1000.,"signal_variance":2.5,"noise_scale":.4},"rows":[{"tick":i*10000000000,"y":((i%19)-9)/7,"sd":.1+(i%5)*.04} for i in range(n)]}
def independent_expected(doc):
    p=doc["parameters"];s=p["signal_variance"];scale=p["noise_scale"];ll=0.;aud=[];gs=gn=0.
    for i,r in enumerate(doc["rows"]):
        R=scale*r["sd"]**2;F=s+R;y=r["y"];ll-=.5*(math.log(2*math.pi*F)+y*y/F);d=.5*(y*y/F-1)/F;gs+=d*s;gn+=d*R
        aud.append({"row":i,"mean":0.,"variance":F,"mean_gradient":{k:0. for k in KEYS},"log_variance_gradient":{"log_rate":0.,"log_signal_variance":s/F,"log_noise_scale":R/F}})
    return{"log_likelihood":ll,"gradient":{"log_rate":0.,"log_signal_variance":gs,"log_noise_scale":gn},"audits":aud}
def panel_pairs_case(groups=2000):
    rows=[]
    for g in range(groups):
        t=g*10000000000;rows.append({"tick":t,"y":math.sin(g*.03),"sd":.7,"panel":f"p{g}"});rows.append({"tick":t+1,"y":math.cos(g*.02),"sd":.9,"panel":f"p{g}"})
    return{"parameters":{"rate":1.,"signal_variance":1.8,"noise_scale":.6},"rows":rows}
def panel_pairs_expected(doc):
    ll,_=message_base(doc);h=2e-5;grad=[];import copy
    for key in ("rate","signal_variance","noise_scale"):
        hi=copy.deepcopy(doc);lo=copy.deepcopy(doc);hi["parameters"][key]*=math.exp(h);lo["parameters"][key]*=math.exp(-h);grad.append((message_base(hi)[0]-message_base(lo)[0])/(2*h))
    s=doc["parameters"]["signal_variance"];scale=doc["parameters"]["noise_scale"];aud=[]
    for i,r in enumerate(doc["rows"]):
        R=scale*r["sd"]**2;F=s+R;aud.append({"row":i,"mean":0.,"variance":F,"mean_gradient":{k:0. for k in KEYS},"log_variance_gradient":{"log_rate":0.,"log_signal_variance":s/F,"log_noise_scale":R/F}})
    return{"log_likelihood":ll,"gradient":dict(zip(KEYS,grad)),"audits":aud}
