#!/usr/bin/env python3
import copy,json,math,sys
from array import array
from decimal import Decimal,localcontext
KEYS=("log_rate","log_signal_variance","log_noise_scale")
def transition(rate,dt,sig):
    x=rate*dt;rho=math.exp(-x) if x<746 else 0.0;one=-math.expm1(-2*x) if x<350 else 1.0
    return rho,sig*one
def invert(a):
    n=len(a);m=[a[i][:]+[1.0 if i==j else 0.0 for j in range(n)] for i in range(n)]
    for k in range(n):
        p=max(range(k,n),key=lambda i:abs(m[i][k]));m[k],m[p]=m[p],m[k];z=m[k][k]
        for j in range(2*n):m[k][j]/=z
        for i in range(n):
            if i!=k:
                z=m[i][k]
                for j in range(2*n):m[i][j]-=z*m[k][j]
    return [r[n:] for r in m]
def decimal_panels(p,rows,panels):
    with localcontext() as ctx:
        ctx.prec=80;rate=Decimal(str(p["rate"]));sig=Decimal(str(p["signal_variance"]));scale=Decimal(str(p["noise_scale"]));n=len(rows)
        K=[[sig*(-rate*Decimal(abs(rows[i]["tick"]-rows[j]["tick"]))).exp() for j in range(n)] for i in range(n)]
        for i,r in enumerate(rows):K[i][i]+=scale*Decimal(str(r["sd"]))**2
        def dinv(a):
            z=len(a);m=[a[i][:]+[Decimal(i==j) for j in range(z)] for i in range(z)]
            for k in range(z):
                q=max(range(k,z),key=lambda i:abs(m[i][k]));m[k],m[q]=m[q],m[k];v=m[k][k]
                for j in range(2*z):m[k][j]/=v
                for i in range(z):
                    if i!=k:
                        v=m[i][k]
                        for j in range(2*z):m[i][j]-=v*m[k][j]
            return [r[z:] for r in m]
        ans={};allset=set(range(n));y=[Decimal(str(r["y"])) for r in rows]
        for inds in panels.values():
            outside=sorted(allset-set(inds))
            if outside:
                Q=dinv([[K[i][j] for j in outside] for i in outside]);wy=[sum(Q[a][b]*y[j] for b,j in enumerate(outside)) for a in range(len(outside))]
            for i in inds:
                if outside:
                    mean=sum(K[i][j]*wy[a] for a,j in enumerate(outside));var=K[i][i]-sum(K[i][j]*sum(Q[a][b]*K[k][i] for b,k in enumerate(outside)) for a,j in enumerate(outside))
                else:mean=Decimal(0);var=K[i][i]
                ans[i]=(float(mean),float(var))
        return ans
def base_eval(doc):
    p=doc["parameters"];rows=doc["rows"];n=len(rows);rate=p["rate"];sig=p["signal_variance"];scale=p["noise_scale"]
    fm=array('d',[0.0])*n;fv=array('d',[0.0])*n;mean=0.0;var=sig;ll=0.0
    for i,r in enumerate(rows):
        if i:
            rho,q=transition(rate,r["tick"]-rows[i-1]["tick"],sig);mean*=rho;var=rho*rho*var+q
        fm[i]=mean;fv[i]=var;R=scale*r["sd"]**2;F=var+R;e=r["y"]-mean;ll-=.5*(math.log(2*math.pi*F)+e*e/F);mean+=var/F*e;var=var*R/F
    means=array('d',[0.0])*n;variances=array('d',[0.0])*n;J=h=0.0
    for i in range(n-1,-1,-1):
        pc=1/fv[i]+J;means[i]=(fm[i]/fv[i]+h)/pc;R=scale*rows[i]["sd"]**2;variances[i]=1/pc+R;J+=1/R;h+=rows[i]["y"]/R
        if i:
            rho,q=transition(rate,rows[i]["tick"]-rows[i-1]["tick"],sig);T=1+q*J;J=rho*rho*J/T;h=rho*h/T
    panels={}
    for i,r in enumerate(rows):
        if "panel" in r:panels.setdefault(r["panel"],[]).append(i)
    if panels:
        diag=[0.0]*n;off=[0.0]*(n-1);info=[0.0]*n;diag[0]=1/sig
        for i in range(1,n):
            rho,q=transition(rate,rows[i]["tick"]-rows[i-1]["tick"],sig);iq=1/q;diag[i-1]+=rho*rho*iq;diag[i]+=iq;off[i-1]=-rho*iq
        for i,r in enumerate(rows):R=scale*r["sd"]**2;diag[i]+=1/R;info[i]=r["y"]/R
        d=[0.0]*n;l=[0.0]*n;d[0]=diag[0]
        for i in range(1,n):l[i]=off[i-1]/d[i-1];d[i]=diag[i]-l[i]*off[i-1]
        y=[0.0]*n;y[0]=info[0]
        for i in range(1,n):y[i]=info[i]-l[i]*y[i-1]
        z=[y[i]/d[i] for i in range(n)];post=[0.0]*n;post[-1]=z[-1]
        for i in range(n-2,-1,-1):post[i]=z[i]-l[i+1]*post[i+1]
        cdiag=[0.0]*n;cdiag[-1]=1/d[-1]
        for i in range(n-2,-1,-1):cdiag[i]=1/d[i]+l[i+1]*l[i+1]*cdiag[i+1]
        plog=[0.0]*n;pzero=[0]*n
        for i in range(1,n):
            t=-l[i];plog[i]=plog[i-1]+(math.log(t) if t>0 else 0.0);pzero[i]=pzero[i-1]+(t==0)
        def cov(i,j):
            if i>j:i,j=j,i
            if i==j:return cdiag[i]
            if pzero[j]-pzero[i]:return 0.0
            x=plog[j]-plog[i]
            return 0.0 if x < -746 else cdiag[j]*math.exp(x)
        for inds in panels.values():
            C=[[cov(i,j) for j in inds] for i in inds];precision=invert(C);k=len(inds);A=[r[:] for r in precision];rhs=[0.0]*k
            for a,i in enumerate(inds):
                R=scale*rows[i]["sd"]**2;A[a][a]-=1/R;rhs[a]=sum(precision[a][b]*post[j] for b,j in enumerate(inds))-rows[i]["y"]/R
            cavity=invert(A);cm=[sum(cavity[a][b]*rhs[b] for b in range(k)) for a in range(k)]
            for a,i in enumerate(inds):means[i]=cm[a];variances[i]=cavity[a][a]+scale*rows[i]["sd"]**2
        if n<=24:
            for i,(m,v) in decimal_panels(p,rows,panels).items():means[i]=m;variances[i]=v
    return ll,means,variances
def compute(doc):
    ll,means,vars=base_eval(doc);n=len(means);h=2e-5;grad=[0.0]*3;mg=[array('d',[0.0])*n for _ in range(3)];vg=[array('d',[0.0])*n for _ in range(3)]
    for k,key in enumerate(("rate","signal_variance","noise_scale")):
        hi=copy.deepcopy(doc);lo=copy.deepcopy(doc);hi["parameters"][key]*=math.exp(h);lo["parameters"][key]*=math.exp(-h)
        lh,mh,vh=base_eval(hi);low,ml,vl=base_eval(lo);grad[k]=(lh-low)/(2*h)
        for i in range(n):mg[k][i]=(mh[i]-ml[i])/(2*h);vg[k][i]=(math.log(vh[i])-math.log(vl[i]))/(2*h)
    return ll,grad,means,vars,mg,vg
def main():
    with open(sys.argv[1],encoding="utf-8") as f:doc=json.load(f)
    ll,g,m,v,mg,vg=compute(doc)
    with open(sys.argv[2],"w",encoding="utf-8") as f:
        f.write('{"log_likelihood":'+json.dumps(ll)+',"gradient":'+json.dumps(dict(zip(KEYS,g)),separators=(",",":"))+',"audits":[')
        for i in range(len(m)):
            if i:f.write(',')
            row={"row":i,"mean":m[i],"variance":v[i],"mean_gradient":{KEYS[k]:mg[k][i] for k in range(3)},"log_variance_gradient":{KEYS[k]:vg[k][i] for k in range(3)}};f.write(json.dumps(row,separators=(",",":"),allow_nan=False))
        f.write(']}')
if __name__=="__main__":main()
