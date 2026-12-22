from pathlib import Path
import json
from statistics import mean,stdev
from math import sqrt
from core import cfg,meta,identity,home,stops,plan,road
from fleet import Schedule,jobs
from rival import tournament
from day import simulate
from risk import compare,fit,surface
from dispatcher import audit, CASES
from conversation import answer


def chat_audit():
    """Replay the public chat entry point without reading anyone's saved history."""
    day = simulate(1, rain=1, rush=1)
    def evaluate(question, expected, history, active=day):
        reply = answer(question, history, active)
        history.append(dict(reply, question=question))
        proposed, actual = reply.get("proposal"), reply.get("call")
        return dict(question=question, expected=expected, proposed=proposed,
                    executed=actual, matched=actual==expected,
                    corrected=bool(proposed and proposed!=actual),
                    response=reply["reply"],operations=reply.get("operations"))

    independent = [evaluate(q,expected,[]) for q,expected in CASES]
    turns = []
    dialogue = []
    active = day
    for q,expected in [
        ("Plan a route to stop 3","plan_route 3"),
        ("What about stop 4?","plan_route 4"),
        ("Simulate day 2","simulate 2"),
        ("Reschedule after a depot outage","reschedule 2"),
        ("Delay risk in rain during rush hour?","query_risk 1 1"),
        ("What if it's dry instead?","query_risk 0 1"),
        ("Deliver stop 99 first",None)]:
        check = evaluate(q,expected,turns,active)
        dialogue.append(check)
        if check["operations"]:
            active = simulate(**check["operations"])
            assert active["metrics"]==turns[-1]["metrics"]
    # Confirm an actual change of order, distinct from a read-only route preview.
    priority = evaluate("Deliver stop 5 first","plan_route 5",[])
    revised = simulate(**priority["operations"])
    assert revised["rows"][0]["stop"]==5
    priority["before"] = [r["stop"] for r in day["rows"] if r["slot"]==1]
    priority["after"] = [r["stop"] for r in revised["rows"] if r["slot"]==1]
    return dict(independent=independent,dialogue=dialogue,
                priority_test=priority,
                recovery_day=turns[3].get("context",{}).get("seed"))


def interval(values):
    # Two-sided 95% t interval, 10 paired day seeds, df=9.
    m = mean(values)
    half = 2.262157*stdev(values)/sqrt(len(values))
    return [round(v,3) for v in (m,m-half,m+half)]


def example():
    risk = surface(1,1)
    for a in [home]+stops:
        for b in stops:
            base = plan(a,[b])
            safer = plan(a,[b],risk)
            if base!=safer:
                def score(path):
                    return [round(sum(road(x)*(1+k*risk[x]) for x in path[1:]),2)
                            for k in (0,cfg["lambda"])]
                return dict(origin=a,goal=b,base=base,aware=safer,scores=[score(base),score(safer)])
    return None


def run():
    from oel_instance import make_project_extension
    from config.team_config import get_cms_ids
    from core import ext
    assert ext == make_project_extension(get_cms_ids())
    print(identity,cfg["source"],flush=True)
    results = dict(team=identity,settings=cfg,city=meta,rival=tournament(),fleet=[])
    for n in (cfg["daily"],cfg["stress"]):
        for method in ("MRV","Min-conflicts"):
            problem = Schedule(jobs(n,1))
            solution,count,ms = problem.solve(method)
            results["fleet"].append([n,method,count,ms,solution is not None])
    results.update(tables=fit(),queries=compare(),route=example())
    results["days"] = {}
    results["summary"] = {}
    for mode in ("C0","C1","C2"):
        data = [simulate(i,mode,weights=results["rival"]["best"])["metrics"] for i in range(1,11)]
        results["days"][mode] = data
        results["summary"][mode] = [interval(col) for col in zip(*data)]
        print(identity,mode,results["summary"][mode],flush=True)
    results["events"] = [simulate(1,events=[i])["log"] for i in range(3)]
    results["audit"] = audit()
    results["chat"] = chat_audit()
    Path("results.json").write_text(json.dumps(results,indent=2),encoding="utf8")
    from report import build
    build(results)
    print(identity,"Completed results.json and report.pdf")


if __name__=="__main__":
    run()
