#!/usr/bin/env python3
"""Qualify local model runners against portal controls and gate candidates."""
import argparse,collections,json
from pathlib import Path
def rate(xs):return sum(bool(x.get("passed")) for x in xs)/len(xs) if xs else None
def main(records,cfg):
 q,g=cfg["qualification"],cfg["candidate_gate"];out={"proxies":{},"qualified":[],"candidate":{},"accepted":False,"reasons":[]}
 for p in sorted({x["proxy"] for x in records}):
  rows=[x for x in records if x["proxy"]==p and x.get("genuine",True)];e=[x for x in rows if x.get("group")=="easy" and x.get("mode","ordinary")=="ordinary"];h=[x for x in rows if x.get("group")=="hard" and x.get("mode","ordinary")=="ordinary"];er,hr=rate(e),rate(h)
  ok=len(e)>=q["minimum_attempts_per_group"] and len(h)>=q["minimum_attempts_per_group"] and er>=q["easy_sentinel_min_pass_rate"] and hr<=q["hard_anchor_max_pass_rate"]
  out["proxies"][p]={"easy_attempts":len(e),"easy_pass_rate":er,"hard_attempts":len(h),"hard_pass_rate":hr,"qualified":ok}
  if ok:out["qualified"].append(p)
 c=[x for x in records if x["proxy"] in out["qualified"] and x.get("group")=="candidate" and x.get("genuine",True)];o=[x for x in c if x.get("mode","ordinary")=="ordinary"];t=[x for x in c if x.get("mode")=="team"];r=[x for x in c if x.get("mode")=="red_team"]
 failures=[x for x in o+t if not x.get("passed")];families=collections.Counter(f for x in failures for f in x.get("failure_families",[]));prints=collections.Counter(x.get("patch_fingerprint") for x in o if x.get("patch_fingerprint"));best=max((x.get("checks_passed",0)/x.get("checks_total",1) for x in o+t),default=None)
 m={"ordinary_attempts":len(o),"ordinary_pass_rate":rate(o),"team_attempts":len(t),"team_pass_rate":rate(t),"best_check_fraction":best,"red_team_bug_recall":max((x.get("red_team_bug_recall",0) for x in r),default=None),"patch_convergence":max(prints.values(),default=0)/sum(prints.values()) if prints else None,"distinct_failure_families":len(families),"single_failure_concentration":max(families.values(),default=0)/sum(families.values()) if families else None,"failure_family_counts":dict(families)};out["candidate"]=m
 def req(v,msg):
  if not v:out["reasons"].append(msg)
 req(len(out["qualified"])>=g["qualified_proxies_required"],"not enough qualified proxies");req(m["ordinary_pass_rate"] is not None and m["ordinary_pass_rate"]<=g["ordinary_max_pass_rate"],"ordinary solve rate too high/missing");req(m["team_pass_rate"] is not None and m["team_pass_rate"]<=g["team_max_pass_rate"],"team solve rate too high/missing");req(best is not None and best<=g["best_check_fraction_max"],"best attempt too close/missing");req(m["red_team_bug_recall"] is not None and m["red_team_bug_recall"]<=g["red_team_bug_recall_max"],"red-team recall too high/missing");req(m["patch_convergence"] is not None and m["patch_convergence"]<=g["patch_convergence_max"],"patch convergence too high/missing");req(m["distinct_failure_families"]>=g["minimum_distinct_failure_families"],"failure diversity too low");req(m["single_failure_concentration"] is not None and m["single_failure_concentration"]<=g["maximum_single_failure_concentration"],"single-failure concentration too high/missing")
 out["accepted"]=not out["reasons"];return out
p=argparse.ArgumentParser();p.add_argument("--records",required=True);p.add_argument("--config",required=True);p.add_argument("--output",required=True);a=p.parse_args();records=[json.loads(x) for x in Path(a.records).read_text().splitlines() if x.strip()];result=main(records,json.loads(Path(a.config).read_text()));Path(a.output).write_text(json.dumps(result,indent=2)+"\n");print(json.dumps(result,indent=2));raise SystemExit(0 if result["accepted"] else 1)
