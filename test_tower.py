import unittest
from core import *
from day import simulate
from fleet import Schedule,jobs
from risk import compare,surface
from rival import tournament
from dispatcher import validate,CASES
from run_all import example


class TestTower(unittest.TestCase):
    def test_city(self):
        from oel_instance import make_instance
        from config.team_config import get_cms_ids
        instance,grid = make_instance(get_cms_ids())
        self.assertEqual(instance["instance_id"],meta["instance_id"])
        self.assertTrue((grid==city.grid).all())
        for g in stops:
            route = plan(home,[g])
            self.assertEqual(route[-1],g)
            self.assertTrue(all(b in neighbours(a) for a,b in zip(route,route[1:])))
            self.assertAlmostEqual(cost(home,g),RoutePlanner(city,[g]).ucs(home).cost)

    def test_game(self):
        result = tournament()
        self.assertEqual(sum(v[0] for v in result["counts"].values()),30)
        self.assertTrue(all(a>=b for _,a,b in result["nodes"]))
        self.assertGreater(result["replans"],0)

    def test_csp(self):
        for n in [cfg["daily"],cfg["stress"]]:
            for method in ["MRV","Min-conflicts"]:
                task = Schedule(jobs(n,1))
                schedule = task.solve(method)[0]
                self.assertEqual(len(schedule),n)
                for j,val in schedule.items():
                    self.assertIn(val,task.domains[j])
                    self.assertEqual(task.conflicts(j,val,schedule),0)

    def test_risk(self):
        cases = compare()
        self.assertGreater(cases[2][2],cases[3][2])
        for row in cases:
            self.assertLess(abs(row[2]-row[5]),.025)
        scores = example()["scores"]
        self.assertLess(scores[1][1],scores[0][1])

    def test_disruptions(self):
        for i in range(3):
            d = simulate(1,events=[i])
            self.assertTrue(any(cfg["events"][i] in msg for msg in d["log"]))
            self.assertEqual(bool(d["pending"]),i==1)
            if i==1:
                self.assertFalse(any(r["slot"] in [5,6] for r in d["rows"]))
            if i==2:
                self.assertFalse(any(r["slot"]>=6 and r["van"]==3 for r in d["rows"]))
            self.assertEqual(len(set(r["parcel"] for r in d["rows"]))+len(d["pending"]),cfg["daily"]+5*(i==0))
        d = simulate(1,events=[0,1,2])
        self.assertEqual(len(d["pending"])+len(d["rows"]),36)

    def test_priority_dispatch(self):
        base = simulate(1,rain=1,rush=1)
        revised = simulate(1,rain=1,rush=1,priority=5)
        self.assertEqual(base["rows"][0]["stop"],3)
        self.assertEqual(revised["rows"][0]["stop"],5)
        self.assertEqual(len({r["parcel"] for r in revised["rows"]}),31)
        priority = revised["rows"][0]
        self.assertEqual(priority["arrival"],min(r["arrival"] for r in revised["rows"]))
        self.assertNotEqual(base["metrics"],revised["metrics"])
        for row in revised["rows"]:
            lo,hi = map(int,row["window"].split("-"))
            self.assertTrue(lo<=row["slot"]<=hi)
            self.assertIn(row["kind"],cfg["capabilities"][row["van"]-1])
        later = simulate(1,priority=2,events=[0,1,2])
        self.assertEqual(next(r["slot"] for r in later["rows"] if r["stop"]==2),3)
        self.assertEqual(len(later["pending"])+len(later["rows"]),36)
        with self.assertRaises(ValueError):
            simulate(1,priority=99)

    def test_rival_modes(self):
        from rival import blocker_demo
        from day import settings
        day = simulate(rain=True,rush=True)
        forced = simulate(**dict(settings(day),force_rival=True))
        def opening(d):
            return [r["trace"][0][1] for r in d["rows"] if r["slot"]==1 and r["trace"]]
        self.assertFalse(any(opening(day)))
        self.assertTrue(opening(forced) and all(opening(forced)))
        self.assertTrue(settings(forced)["force_rival"])
        for seed,caught in [(9,True),(4,False)]:
            game,moves = blocker_demo(seed)
            self.assertEqual(game["caught"],caught)
            self.assertEqual(game["result"],"loss" if caught else "win")
            self.assertTrue(any(m["nodes"] for m in moves))
            self.assertEqual(len(moves)+1,len(game["trace"]))

    def test_validation(self):
        for text,expected in CASES:
            validate(text,expected)
        for text,bad in [("Deliver stop 3","plan_route 2"),("Day 31","simulate 31"),
                         ("Rain off peak","query_risk 1 1"),("Stop 1","delete 1")]:
            with self.assertRaises(ValueError):
                validate(text,bad)


if __name__=="__main__":
    print(identity)
    unittest.main()
