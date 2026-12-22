from functools import lru_cache
from itertools import product
import numpy as np
from core import city, cfg

X,Y = cfg["causes"]
parents = {"Rain":(), "Rush":(), X:(), Y:("Rain",),
           "Jam":("Rain","Rush",X), "Late":("Jam",X,Y)}


def sample(n, seed, tables=None):
    rng = np.random.default_rng(seed)
    data = {}
    for node, fields in parents.items():
        if tables is None:
            # Synthetic traffic mechanism, independent innovations per node.
            if not fields:
                prob = {"Rain":.32, "Rush":.42, X:.26}[node]
            elif node == Y:
                prob = .08+.57*data["Rain"]
            elif node == "Jam":
                prob = .05+.20*data["Rain"]+.41*data["Rush"]+.26*data[X]
            else:
                prob = .025+.35*data["Jam"]+.28*data[X]+.29*data[Y]
        else:
            idx = np.zeros(n,dtype=int)
            for f in fields:
                idx = 2*idx+data[f]
            prob = np.asarray(tables[node])[idx]
        data[node] = (rng.random(n)<prob).astype(int)
    return data


@lru_cache(None)
def fit():
    d = sample(20000,370)
    tables = {}
    for node, fields in parents.items():
        tables[node] = []
        for bits in product((0,1),repeat=len(fields)):
            mask = np.ones(len(d[node]),bool)
            for key, value in zip(fields,bits):
                mask &= d[key]==value
            tables[node].append(float(d[node][mask].mean()))
    return tables


@lru_cache(None)
def engine():
    # pgmpy 0.1.19 uses the NumPy 1.x spelling for prod.
    if not hasattr(np,"product"):
        np.product = np.prod
    from pgmpy.models import BayesianNetwork
    from pgmpy.factors.discrete import TabularCPD
    from pgmpy.inference import VariableElimination
    net = BayesianNetwork([(f,n) for n,fs in parents.items() for f in fs])
    for name, row in fit().items():
        fs = list(parents[name])
        net.add_cpds(TabularCPD(name,2,[[1-p for p in row],row],
                                evidence=fs or None,evidence_card=[2]*len(fs) or None))
    net.check_model()
    return VariableElimination(net)


@lru_cache(None)
def exact(target="Late", **evidence):
    return float(engine().query([target],evidence=evidence,show_progress=False).values[1])


def compare():
    cases = [("Late",dict(Rain=1,Rush=1)),("Late",dict(Rain=0,Rush=0)),
             (X,dict(Jam=1)),(X,dict(Jam=1,Rush=1))]
    rows = []
    for name, ev in cases:
        row = [name,str(ev),exact(name,**ev)]
        for size in (1000,100000):
            d = sample(size,42,fit())
            keep = np.ones(size,bool)
            for k,v in ev.items():
                keep &= d[k]==v
            row.extend([float(d[name][keep].mean()),int(keep.sum())])
        rows.append(row)
    return rows


@lru_cache(None)
def surface(rain,rush):
    result = {}
    for r,c in np.argwhere(city.grid>=0).tolist():
        # Central construction band and rain-sensitive ford sensors.
        evidence = {X:int(12<=c<=14 and r%6!=0),Y:int(rain and (city.grid[r,c]==3 or (r+2*c)%7==0))}
        result[r,c] = exact(Rain=rain,Rush=rush,**evidence)
    return result
