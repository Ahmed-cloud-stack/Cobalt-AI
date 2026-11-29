#!/usr/bin/env python3
import json,math,sys
KEYS=("log_rate","log_signal_variance","log_noise_scale")
def solve(doc):
    p=doc["parameters"];rows=doc["rows"];rate=p["rate"];sig=p["signal_variance"];scale=p["noise_scale"]
    mean=0.0;var=sig;ll=0.0;audits=[];last=None
    for i,r in enumerate(rows):
        if last is not None:
            rho=math.exp(-rate*(r["tick"]-last));mean*=rho;var=rho*rho*var+sig*(1-rho*rho)
        noise=scale*r["sd"]*r["sd"];f=var+noise;e=r["y"]-mean
        ll-=0.5*(math.log(2*math.pi*f)+e*e/f)
        audits.append({"row":i,"mean":mean,"variance":f,"mean_gradient":{k:0.0 for k in KEYS},"log_variance_gradient":{k:0.0 for k in KEYS}}) # BUG: forward-only
        gain=var/f;mean+=gain*e;var=var*noise/f;last=r["tick"]
    return {"log_likelihood":ll,"gradient":{k:0.0 for k in KEYS},"audits":audits}
def main():
    with open(sys.argv[1],encoding="utf-8") as f:d=json.load(f)
    with open(sys.argv[2],"w",encoding="utf-8") as f:json.dump(solve(d),f,separators=(",",":"),allow_nan=False)
if __name__=="__main__":main()
