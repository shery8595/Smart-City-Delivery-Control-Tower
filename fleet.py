from dataclasses import dataclass
from random import Random
from time import perf_counter
from core import cfg, stops, home, cost


@dataclass(frozen=True)
class Job:
    number: int
    stop: tuple
    kind: str
    load: int
    opens: int
    closes: int


def jobs(n, seed):
    rng = Random(seed)
    result = []
    for i in range(n):
        anchor = min(cfg["slots"]-cfg["width"]+1,1+i*cfg["slots"]//n)
        kind = rng.choice(["standard"]+cfg["classes"])
        result.append(Job(i+1,rng.choice(stops),kind,1,anchor,anchor+cfg["width"]-1))
    return result


def eligible(job,v):
    return job.kind in cfg["capabilities"][v]


def batches(group,priority=None):
    ordered = sorted(group,key=lambda j:(j.stop!=priority,j.number))
    for i in range(0,len(group),cfg["capacity"]):
        yield ordered[i:i+cfg["capacity"]]


def itinerary(batch,priority=None):
    return sorted(set(j.stop for j in batch),key=lambda p:(p!=priority,stops.index(p)))


def trip_cost(batch,priority=None):
    points = [home]+itinerary(batch,priority)+[home]
    return sum(cost(a,b) for a,b in zip(points,points[1:]))


class Schedule:
    def __init__(self, orders, start=1, closed=(), broken=(), ready=None, priority=None):
        self.orders = orders
        self.priority = priority
        self.domains = {}
        for j in orders:
            self.domains[j] = [(v,t) for t in range(max(j.opens,start),j.closes+1)
                               for v in range(cfg["fleet"])
                               if t not in closed and v not in broken and eligible(j,v)
                               and (not ready or ready[v]<=(t-1)*cfg["slot_duration"])]

    def conflicts(self,j,value,assigned):
        v,t = value
        vans = {v}
        group = [j]
        for other,(w,u) in assigned.items():
            if j!=other and u==t:
                vans.add(w)
                if v==w:
                    group.append(other)
        errors = max(0,len(vans)-cfg["bays"])
        errors += max(0,len(group)-cfg["trips"]*cfg["capacity"])
        costs = [trip_cost(batch,self.priority) for batch in batches(group,self.priority)]
        # Reserve the first leg's travel time for vans waiting at the depot.
        wait = 0
        if self.priority and all(k.stop!=self.priority for k in group):
            if any(k.stop==self.priority and u==t for k,(_,u) in assigned.items()):
                wait = cost(home,self.priority)
        return errors+sum(x>cfg["fuel"] for x in costs)+int(sum(costs)+wait>cfg["slot_duration"])

    def backtrack(self,domains,assigned):
        if not domains:
            return assigned
        j = min(domains,key=lambda k:(k.stop!=self.priority,len(domains[k]),k.opens if self.priority else 0))
        for val in sorted(domains[j],key=lambda x:(x[1],sum(y==x for y in assigned.values()),sum(y[0]==x[0] for y in assigned.values()),-len(cfg['capabilities'][x[0]]))):
            self.attempts += 1
            partial = {**assigned,j:val}
            reduced = {}
            for k,opts in domains.items():
                if k==j:
                    continue
                reduced[k] = [o for o in opts if not self.conflicts(k,o,partial)]
                if not reduced[k]:
                    break
            else:
                answer = self.backtrack(reduced,partial)
                if answer is not None:
                    return answer
        return None

    def repair(self,seed):
        rng = Random(seed)
        for restart in range(5):
            # Start with a random pair of complementary vans per slot.
            from itertools import combinations
            pairs = [pair for pair in combinations(range(cfg["fleet"]),cfg["bays"])
                     if all(any(k in cfg["capabilities"][v] for v in pair) for k in cfg["classes"])]
            pool = {t:rng.choice(pairs) for t in range(1,cfg["slots"]+1)}
            trial = {j:rng.choice([x for x in opts if x[0] in pool[x[1]]] or opts)
                     for j,opts in self.domains.items()}
            self.attempts += len(trial)
            for step in range(180):
                bad = [j for j,x in trial.items() if self.conflicts(j,x,trial)]
                if not bad:
                    return trial
                j = rng.choice(bad)
                choices = self.domains[j][:]
                rng.shuffle(choices)
                self.attempts += len(choices)
                trial[j] = min(choices,key=lambda x:self.conflicts(j,x,trial))
        return None

    def solve(self,method="MRV",seed=370):
        self.attempts = 0
        begin = perf_counter()
        answer = None
        if all(self.domains.values()):
            answer = self.backtrack(self.domains,{}) if method=="MRV" else self.repair(seed)
        return answer,self.attempts,round(1000*(perf_counter()-begin),3)
