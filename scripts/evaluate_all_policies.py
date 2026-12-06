"""Run the independent 80-case evaluation. Run: python -m scripts.evaluate_all_policies"""
import json, os, time
from collections import Counter, defaultdict
from pathlib import Path

os.environ["VOICEINTEGRITY_TIER3_FULL_SCAN"] = "1"
if not os.getenv("GROQ_API_KEY"):
    raise SystemExit("GROQ_API_KEY is missing; configure it in this PowerShell session.")

from src.tier1.auditor import Tier1Auditor
from src.tier3.judge import Tier3Judge

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "heldout" / "all_policy_eval.jsonl"
OUT = ROOT / "results" / "all_policy_heldout_evaluation.json"

def triage(rows):
    tp=fp=fn=tn=0
    for r in rows:
        e, a = r["expected"] != "SAFE", r["actual"] != "SAFE"
        if e and a: tp += 1
        elif not e and a: fp += 1
        elif e and not a: fn += 1
        else: tn += 1
    p=tp/(tp+fp) if tp+fp else 0
    rec=tp/(tp+fn) if tp+fn else 0
    f=2*p*rec/(p+rec) if p+rec else 0
    return {"tp":tp,"fp":fp,"fn":fn,"tn":tn,
            "precision":round(p,4),"recall":round(rec,4),"f1":round(f,4)}

calls=[json.loads(x) for x in DATA.read_text(encoding="utf-8-sig").splitlines() if x.strip()]
auditor=Tier1Auditor(tier3_judge=Tier3Judge())
rows=[]
start=time.perf_counter()
for call in calls:
    pol=call["policy_id"]
    # Full semantic scan only for P3/P5 examples. Avoid spending Groq
    # requests on policies enforced by deterministic Tier 1 checks.
    os.environ["VOICEINTEGRITY_TIER3_FULL_SCAN"] = (
        "1" if pol in ("P3", "P5") else "0"
    )
    result=auditor.audit_call(call)
    candidates=[x for x in result.get("tier2_candidates",[]) if x.get("policy_id")==pol]
    rows.append({"call_id":call["call_id"],"policy_id":pol,
        "expected":call["expected_verdict"],"actual":result["verdict"],
        "match":call["expected_verdict"]==result["verdict"],
        "tier2_candidate_count":len(candidates),
        "tier3_decisions":result.get("tier3_decisions",[]),
        "incident_count":result.get("incident_count",0),
        "finding_count":len(result.get("tier2_findings",[]))})
elapsed=time.perf_counter()-start
conf=defaultdict(Counter)
for r in rows: conf[r["expected"]][r["actual"]]+=1
per={}
for pol in [f"P{i}" for i in range(1,9)]:
    subset=[r for r in rows if r["policy_id"]==pol]
    per[pol]={"cases":len(subset),
      "exact_accuracy":round(sum(r["match"] for r in subset)/len(subset),4),
      "triage_metrics":triage(subset),
      "expected_counts":dict(Counter(r["expected"] for r in subset)),
      "actual_counts":dict(Counter(r["actual"] for r in subset))}
sem=[r for r in rows if r["policy_id"] in ("P3","P5") and r["expected"]=="BREACH"]
sem_hit=sum(r["tier2_candidate_count"]>0 for r in sem)
report={"evaluation":"independently authored all-policy held-out smoke test",
 "cases":len(rows),"elapsed_seconds":round(elapsed,3),
 "exact_verdict_accuracy":round(sum(r["match"] for r in rows)/len(rows),4),
 "triage_metrics":triage(rows),
 "tier2_p3_p5_breach_candidate_recall":round(sem_hit/len(sem),4) if sem else 0,
 "tier2_p3_p5_breach_candidates_detected":sem_hit,
 "tier2_p3_p5_breach_cases":len(sem),
 "confusion_matrix_expected_to_actual":{k:dict(v) for k,v in conf.items()},
 "per_policy":per,"results":rows,
 "limitations":[
  "80 cases are an engineering smoke test, not a statistically reliable production accuracy estimate.",
  "P1/P4/P6/P8 use deterministic Tier 1 checks; P2/P7 are warning policies that map violations to REVIEW.",
  "P3/P5 use live Tier 3 full-scan adjudication; results depend on model/provider behavior.",
  "Keep this dataset out of training, anchor design and threshold tuning."
 ]}
OUT.parent.mkdir(parents=True,exist_ok=True)
OUT.write_text(json.dumps(report,indent=2),encoding="utf-8")
print(f"Cases evaluated: {len(rows)}")
print(f"Elapsed time: {elapsed:.2f} seconds")
print(f"Exact verdict accuracy: {report['exact_verdict_accuracy']:.1%}")
print(f"Triage precision: {report['triage_metrics']['precision']:.1%}")
print(f"Triage recall: {report['triage_metrics']['recall']:.1%}")
print(f"Triage F1: {report['triage_metrics']['f1']:.1%}")
print(f"Tier 2 P3/P5 BREACH candidate recall: {report['tier2_p3_p5_breach_candidate_recall']:.1%} ({sem_hit}/{len(sem)})")
print("\\nPer-policy exact accuracy:")
for p,m in per.items(): print(f"  {p}: {m['exact_accuracy']:.1%}")
print(f"\\nDetailed report: {OUT}")
