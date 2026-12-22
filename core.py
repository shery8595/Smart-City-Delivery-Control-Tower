import json
from functools import lru_cache
from pathlib import Path
from config.team_config import stamp
from world import load_instance, DIRECTIONS
from search import RoutePlanner

if not Path("grid_"+json.loads(Path("instance.json").read_text())["instance_id"]+".npy").exists():
    raise FileNotFoundError("Missing matching OEL grid")
city, meta = load_instance()
cfg = json.loads(Path("settings.json").read_text())
project = json.loads(Path("project.json").read_text(encoding="utf-8-sig"))
if project["oel_instance"] != meta:
    raise ValueError("Mismatched project and OEL city")
ext = project["project_extension"]
cfg.update(source="Project " + meta["instance_id"], fleet=ext["fleet_size"],
           capacity=ext["vehicle_capacity"], classes=ext["special_parcel_classes"],
           capabilities=ext["vehicle_capabilities"], daily=ext["parcels_per_day"],
           stress=ext["stress_test_parcels"], slots=ext["horizon_slots"],
           width=ext["time_window_width_slots"], bays=ext["charging_bays"],
           causes=ext["bn_extra_causes"], disruptions=ext["disruptions"],
           events=[e["type"].replace("_"," ").capitalize() for e in ext["disruptions"]])
cfg["lambda"] = ext["risk_lambda"]
home = tuple(meta["start"])
stops = list(map(tuple, meta["delivery_stops"]))
identity = stamp()
depth = meta["adversary_search_depth"]
slip = meta["slip_probability"]


@lru_cache(None)
def neighbours(p):
    return tuple((p[0]+i,p[1]+j) for i,j in DIRECTIONS.values()
                 if city.is_valid_cell(p[0]+i,p[1]+j))


def distance(a,b):
    return abs(a[0]-b[0])+abs(a[1]-b[1])


class Planner(RoutePlanner):
    def __init__(self, goals, risk):
        super().__init__(city, goals)
        self.risk = risk

    def get_transition_cost(self, pos, mask):
        base = super().get_transition_cost(pos, mask)
        return base * (1 + cfg["lambda"] * self.risk.get(pos,0))


def plan(start, goals, risk=None):
    goals = list(dict.fromkeys(g for g in goals if g != start))
    if not goals:
        return [start]
    result = Planner(goals, risk or {}).a_star(start)
    if not result.path:
        raise ValueError("Unreachable goal")
    return result.path


@lru_cache(None)
def cost(a,b):
    return round(sum(city.get_step_cost(*p)*1.1 for p in plan(a,[b])[1:]), 4)


def road(p):
    return city.get_step_cost(*p)*1.1
