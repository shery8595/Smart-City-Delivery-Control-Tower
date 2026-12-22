from random import Random
from core import cfg,home,stops,plan,slip,road
from fleet import jobs,Schedule,eligible,batches,itinerary,Job
from rival import drive,spawn,CANDIDATES
from risk import surface


def settings(day):
    """Only these inputs can be shared between the dispatcher and Operations."""
    return {key:day[key] for key in ("seed","mode","rain","rush","prob","events","priority","force_rival")}


def simulate(seed=1,mode="C2",events=(),weights=CANDIDATES[1],prob=slip,rain=None,rush=None,priority=0,force_rival=False):
    if priority and (mode=="C0" or priority not in range(1,len(stops)+1)):
        raise ValueError("Select a valid priority stop in C1 or C2.")
    target_stop = stops[priority-1] if priority else None
    rng = Random(seed)
    rain = int(rng.random()<.32) if rain is None else int(rain)
    rush = int(rng.random()<.42) if rush is None else int(rush)
    risks = surface(rain,rush)
    penalties = risks if mode=="C2" else None
    orders = jobs(cfg["daily"],seed)
    slots = cfg["slots"]
    span = cfg["slot_duration"]
    ready = [0]*cfg["fleet"]
    rows,log = [],[]
    if mode=="C0":
        schedule = {j:(i%cfg["bays"],1+i*slots//len(orders)) for i,j in enumerate(orders)}
    else:
        schedule = Schedule(orders,priority=target_stop).solve()[0]
        if schedule is None:
            raise ValueError("Infeasible initial schedule")
    pending = list(orders)
    closed,broken,held = set(),set(),[]
    for t in range(1,slots+1):
        for idx in events:
            event = cfg["disruptions"][idx]
            if t!=event["slot"]:
                continue
            target = event["target"]
            if event["type"]=="rush_parcel":
                for i in range(target):
                    j = Job(len(orders)+1,rng.choice(stops),"standard",1,t,t+cfg["width"]-1)
                    pending.append(j)
                    orders.append(j)
            elif event["type"]=="depot_outage":
                closed.update(range(t,t+target))
            elif event["type"]=="vehicle_breakdown":
                broken.add(target)
            problem = Schedule(pending,t,closed,broken,ready,target_stop)
            blocked = [j for j,opts in problem.domains.items() if not opts]
            held.extend(j.number for j in blocked)
            pending = [j for j in pending if j not in blocked]
            new = Schedule(pending,t,closed,broken,ready,target_stop).solve()[0]
            if new is None:
                raise ValueError("Remaining orders have no joint assignment")
            changes = sum(new[j]!=schedule.get(j) for j in pending)
            schedule = new
            log.append(f"Slot {t} / {cfg['events'][idx]} / {len(new)} replanned, {changes} changed, {len(blocked)} held")
        leaders = {v for j,(v,u) in schedule.items() if j.stop==target_stop and u==t}
        release = (t-1)*span
        wait_moves = 0
        for v in sorted(range(cfg["fleet"]),key=lambda v:v not in leaders):
            group = [j for j in pending if schedule[j]==(v,t)]
            if not group:
                continue
            track = [] if v in leaders else [(home,None,0)]*wait_moves
            for batch in batches(group,target_stop):
                fuel = cfg["fuel"]
                pos = home
                clock = max(ready[v],(t-1)*span if v in leaders else release)
                key = seed*1000+batch[0].number
                delays = Random(key+70000)
                failed = False
                for k,dest in enumerate(itinerary(batch,target_stop)+[home]):
                    enemy = None
                    if k==0 and (force_rival or (t+v+seed)%3==0):
                        enemy = spawn(plan(pos,[dest]),key)
                    leg = drive(pos,dest,key+50000*k,weights,penalties,enemy,fuel,prob=prob)
                    track.extend(leg["trace"])
                    for p,_,_ in leg["trace"][1:]:
                        clock += road(p)+8*(delays.random()<risks[p])
                    fuel = leg["fuel"]
                    failed = leg["result"]!="win"
                    if dest==target_stop:
                        release = max(release,clock)
                        wait_moves = max(wait_moves,len(track)-1)
                    served = [j for j in batch if j in pending and (j.stop==dest or failed)]
                    for i,j in enumerate(served):
                        pending.remove(j)
                        ok = eligible(j,v) and j.opens<=t and clock<=j.closes*span
                        status = ("Intercepted" if leg["caught"] else "Failed") if failed else ("On time" if ok else "Late / ineligible")
                        rows.append(dict(parcel=j.number,van=v+1,slot=t,stop=stops.index(j.stop)+1,
                                         kind=j.kind,load=j.load,window=f"{j.opens}-{j.closes}",
                                         arrival=round(clock,1),cost=leg["cost"] if i==0 else 0,
                                         caught=leg["caught"] and i==0,status=status,trace=[]))
                    if dest==home:
                        rows[-1]["cost"] += leg["cost"]
                    if failed:
                        clock += 100
                        break
                    pos = dest
                ready[v] = clock
            if track:
                rows[-1]["trace"] = track
    pending = held+[j.number for j in pending]
    return dict(seed=seed,mode=mode,rain=rain,rush=rush,rows=rows,log=log,
                pending=pending,force_rival=force_rival,priority=priority,events=list(events),prob=prob,
                metrics=[100*sum(r["status"]=="On time" for r in rows)/len(orders),
                         round(sum(r["cost"] for r in rows),2),sum(r["caught"] for r in rows)])
