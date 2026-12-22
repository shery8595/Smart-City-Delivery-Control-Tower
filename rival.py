from functools import lru_cache
from math import inf, sqrt
from random import Random
from core import city, distance, neighbours, plan, road, depth, slip, cfg, stops, home
from world import DeliverySimulator, DIRECTIONS

CANDIDATES = [(5,1,3,0.02),(4,4,2,0.03),(8,2,6,0.01)]


@lru_cache(30000)
def decide(a,b,goal,waypoint,fuel,weights,levels=depth,prune=True,maximizing=True):
    """Full minimax with optional alpha-beta cutoffs. Blocker guards the next waypoint."""
    nodes = 0
    def visit(x,y,energy,left,ours,alpha,beta):
        nonlocal nodes
        nodes += 1
        if x==y or energy<0:
            return -10000-left,None
        if x==goal:
            return 10000+left,None
        if not left:
            progress,safety,guard,reserve = weights
            score = (-progress*distance(x,goal)+safety*min(5,distance(x,y))
                     +guard*(distance(y,waypoint)-distance(x,waypoint))+reserve*energy)
            return score,None
        value = -inf if ours else inf
        move = None
        options = neighbours(x if ours else y)
        for z in sorted(options,key=lambda p:distance(p,waypoint)):
            if ours:
                s,_ = visit(z,y,energy-road(z),left-1,False,alpha,beta)
                if s>value:
                    value,move = s,z
                alpha = max(alpha,value)
            else:
                s,_ = visit(x,z,energy,left-1,True,alpha,beta)
                if s<value:
                    value,move = s,z
                beta = min(beta,value)
            if prune and alpha>=beta:
                break
        return value,move
    score,move = visit(a,b,fuel,levels,maximizing,-inf,inf)
    return score,move,nodes


def drive(start,goal,seed,weights,risk=None,rival=None,fuel=None,limit=65,prob=slip,decisions=None):
    sim = DeliverySimulator(city,prob,seed)
    x,y = start,rival
    path = plan(x,[goal],risk)
    fuel = cfg["fuel"] if fuel is None else fuel
    spent = replans = 0
    trace = [(x,y,0)]
    result = "draw"
    for turn in range(limit):
        waypoint = path[min(3,len(path)-1)]
        action = path[1]
        nodes = 0
        if y and distance(x,y)<=5:
            _,action,nodes = decide(x,y,goal,waypoint,round(fuel,2),weights)
        if decisions is not None:
            decisions.append(dict(nodes=nodes,action=action,waypoint=waypoint))
        direction = next(k for k,(i,j) in DIRECTIONS.items() if (x[0]+i,x[1]+j)==action)
        x,_,drift = sim.step(x,direction)
        spent += road(x)
        fuel -= road(x)
        if drift or x!=path[1]:
            path = plan(x,[goal],risk)
            replans += int(drift)
        else:
            path = path[1:]
        if y and x!=y and x!=goal:
            y = decide(x,y,goal,waypoint,round(fuel,2),weights,max(1,depth-1),True,False)[1] if fuel>=0 else y
        trace.append((x,y,round(spent,2)))
        if x==y or fuel<0 or x==goal:
            result = "win" if x==goal and x!=y and fuel>=0 else "loss"
            break
    return dict(result=result,trace=trace,cost=round(spent,2),replans=replans,
                caught=x==y,fuel=fuel)


def spawn(route,seed):
    rng = Random(seed)
    p = route[min(len(route)-2,rng.randint(3,9))]
    for _ in range(rng.randint(1,5)):
        p = rng.choice(neighbours(p))
    return p if p!=route[0] else route[2]


def blocker_demo(seed):
    """Two independent, reproducible first legs to stop 4."""
    goal = stops[3]
    decisions = []
    game = drive(home,goal,seed,CANDIDATES[1],rival=spawn(plan(home,[goal]),seed),
                 decisions=decisions)
    return game,decisions


def match(seed,w):
    route = plan(home,[stops[seed%len(stops)]])
    segment = route[:9]
    return drive(home,segment[-1],seed,w,rival=spawn(segment,seed),limit=22)


def wilson(k,n):
    z = 1.96
    middle = (k+z*z/2)/(n+z*z)
    half = z*sqrt(k*(1-k/n)+z*z/4)/(n+z*z)
    return [k,round(middle-half,4),round(middle+half,4)]


def tournament():
    tuning = []
    for w in CANDIDATES:
        games = [match(i,w) for i in range(12)]
        tuning.append([w,sum({"win":2,"draw":1,"loss":0}[g["result"]] for g in games),
                       sum(len(g["trace"])-1 for g in games)])
    best = max(tuning,key=lambda t:(t[1],-t[2]))[0]
    games = [match(i,best) for i in range(100,130)]
    counts = {k:wilson(sum(g["result"]==k for g in games),len(games)) for k in ("win","draw","loss")}
    route = plan(home,[stops[0]])
    nodes = []
    for d in range(1,depth+1):
        args = (home,route[5],route[8],route[3],cfg["fuel"],best,d)
        m,a = decide(*args,False),decide(*args,True)
        assert m[:2]==a[:2]
        nodes.append([d,m[2],a[2]])
    return dict(tuning=tuning,best=best,nodes=nodes,counts=counts,
                replans=sum(g["replans"] for g in games),turns=sum(len(g["trace"])-1 for g in games))
