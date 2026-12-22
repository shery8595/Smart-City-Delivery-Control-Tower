"""Part B: Heuristics, Admissibility Proofs, Consistency Verification, and Baselines.

CS-370 Open Ended Lab.
"""
import numpy as np
from typing import List, Tuple, Set, Dict, Optional, Any

def manhattan_distance(p1: Tuple[int, int], p2: Tuple[int, int]) -> int:
    """Manhattan distance L1 between two 2D coordinates."""
    return abs(p1[0] - p2[0]) + abs(p1[1] - p2[1])

def compute_mst_weight(points: List[Tuple[int, int]]) -> int:
    """Compute the Minimum Spanning Tree weight over a set of 2D points using Prim's algorithm."""
    k = len(points)
    if k <= 1:
        return 0
    
    # Prim's algorithm on complete graph with Manhattan edge weights
    visited = [False] * k
    min_edge = [float('inf')] * k
    min_edge[0] = 0
    total_weight = 0
    
    for _ in range(k):
        # Pick unvisited vertex with smallest edge weight
        u = -1
        smallest = float('inf')
        for i in range(k):
            if not visited[i] and min_edge[i] < smallest:
                smallest = min_edge[i]
                u = i
        
        if u == -1:
            break
        
        visited[u] = True
        total_weight += int(smallest)
        
        # Update distances to remaining unvisited points
        pu = points[u]
        for v in range(k):
            if not visited[v]:
                dist = manhattan_distance(pu, points[v])
                if dist < min_edge[v]:
                    min_edge[v] = dist
                    
    return total_weight

class DeliveryHeuristic:
    """Heuristics engine for delivery routing under terrain and payload friction."""
    
    def __init__(self, delivery_stops: List[Tuple[int, int]], min_terrain_cost: float, min_twist_factor: float = 1.0):
        self.all_stops = delivery_stops
        self.num_stops = len(delivery_stops)
        self.min_terrain_cost = min_terrain_cost
        self.min_twist_factor = min_twist_factor
        
        # Precompute pairwise Manhattan distances between all stops for speed
        self._dist_matrix = np.zeros((self.num_stops, self.num_stops), dtype=int)
        for i in range(self.num_stops):
            for j in range(i + 1, self.num_stops):
                d = manhattan_distance(self.all_stops[i], self.all_stops[j])
                self._dist_matrix[i, j] = d
                self._dist_matrix[j, i] = d
                
        # Cache MST weights for all 2^k subsets of stops
        self._mst_cache: Dict[int, int] = {}
        for mask in range(1 << self.num_stops):
            sub_points = [self.all_stops[i] for i in range(self.num_stops) if (mask & (1 << i))]
            self._mst_cache[mask] = compute_mst_weight(sub_points)

    def get_remaining_mask(self, delivered_mask: int) -> int:
        """Bitmask of remaining undelivered stops."""
        full_mask = (1 << self.num_stops) - 1
        return full_mask & (~delivered_mask)

    def custom_heuristic(self, pos: Tuple[int, int], delivered_mask: int) -> float:
        """Custom admissible and consistent heuristic:
        
        h(s) = (min_{u in Remaining} dist(pos, u) + MST(Remaining)) * min_terrain_cost * min_twist_factor
        
        Mathematical Proof (Split-at-First-Stop):
        1. Any valid delivery path P* from state s must visit every stop in Remaining.
        2. Let u_1 be the first stop visited in P*. The distance from current pos to u_1
           is at least the distance to the closest remaining stop:
           dist(pos, u_1) >= min_{u in Remaining} dist(pos, u).
        3. The rest of P* is a continuous walk starting at u_1 visiting all remaining stops.
           The length of any connected walk spanning a set of vertices is bounded below
           by the weight of the Minimum Spanning Tree of that set:
           length(P*_{u_1 -> ...}) >= MST(Remaining).
        4. Every grid step incurs at least min_terrain_cost * min_twist_factor (for payload
           friction, empty robot mass >= 0, so min_twist_factor = 1.0).
        5. Therefore, h_custom(s) <= h*(s), proving admissibility.
        """
        remaining_mask = self.get_remaining_mask(delivered_mask)
        if remaining_mask == 0:
            return 0.0
        
        # Distance to closest undelivered stop
        min_to_stop = min(
            manhattan_distance(pos, self.all_stops[i])
            for i in range(self.num_stops)
            if (remaining_mask & (1 << i))
        )
        
        mst_cost = self._mst_cache.get(remaining_mask, 0)
        return float((min_to_stop + mst_cost) * self.min_terrain_cost * self.min_twist_factor)

    def baseline_min_manhattan(self, pos: Tuple[int, int], delivered_mask: int) -> float:
        """Baseline 1: Manhattan distance to the nearest undelivered stop."""
        remaining_mask = self.get_remaining_mask(delivered_mask)
        if remaining_mask == 0:
            return 0.0
        min_d = min(
            manhattan_distance(pos, self.all_stops[i])
            for i in range(self.num_stops)
            if (remaining_mask & (1 << i))
        )
        return float(min_d * self.min_terrain_cost * self.min_twist_factor)

    def baseline_farthest_stop(self, pos: Tuple[int, int], delivered_mask: int) -> float:
        """Baseline 2: Distance to the farthest undelivered stop."""
        remaining_mask = self.get_remaining_mask(delivered_mask)
        if remaining_mask == 0:
            return 0.0
        max_d = max(
            manhattan_distance(pos, self.all_stops[i])
            for i in range(self.num_stops)
            if (remaining_mask & (1 << i))
        )
        return float(max_d * self.min_terrain_cost * self.min_twist_factor)

    def ablation_no_mst(self, pos: Tuple[int, int], delivered_mask: int) -> float:
        """Ablation: Custom heuristic without the MST component (weaker admissible heuristic)."""
        return self.baseline_min_manhattan(pos, delivered_mask)

    def inadmissible_weighted(self, pos: Tuple[int, int], delivered_mask: int, weight: float = 2.5) -> float:
        """Inadmissible variant: Overweighted heuristic (h_inadmissible = 2.5 * h_custom).
        
        Overestimates the remaining true cost, sacrificing optimality for aggressive greedy search.
        """
        return weight * self.custom_heuristic(pos, delivered_mask)

    def test_consistency_empirically(self, city, num_samples: int = 10000, rng_seed: int = 42) -> Dict[str, Any]:
        """Empirically test the consistency condition (triangle inequality):
        
        h(s) <= c(s, a, s') + h(s')
        
        for 10,000 randomly sampled valid transitions (s, a, s').
        """
        rng = np.random.default_rng(rng_seed)
        violations = 0
        tested = 0
        max_slack = -float('inf')
        
        free_cells = [
            (r, c) for r in range(city.size) for c in range(city.size) if city.grid[r, c] >= 0
        ]
        if not free_cells:
            return {"tested": 0, "violations": 0, "consistent": True}
        
        actions = [(-1, 0), (1, 0), (0, 1), (0, -1)]
        
        for _ in range(num_samples):
            # Pick random free cell
            pos = free_cells[rng.integers(len(free_cells))]
            # Pick random delivered bitmask
            del_mask = int(rng.integers(1 << self.num_stops))
            
            # Pick random valid neighbor
            dr, dc = actions[rng.integers(4)]
            nr, nc = pos[0] + dr, pos[1] + dc
            if not city.is_valid_cell(nr, nc):
                continue
                
            next_pos = (nr, nc)
            # Update delivered mask if next_pos is an undelivered stop
            next_mask = del_mask
            for idx, stop in enumerate(self.all_stops):
                if next_pos == stop:
                    next_mask |= (1 << idx)
                    
            step_cost = city.get_step_cost(nr, nc)
            h_s = self.custom_heuristic(pos, del_mask)
            h_next = self.custom_heuristic(next_pos, next_mask)
            
            # Consistency condition: h(s) <= step_cost + h(s')
            slack = (step_cost + h_next) - h_s
            if slack > max_slack:
                max_slack = slack
            if slack < -1e-6:  # numerical tolerance
                violations += 1
            tested += 1
            
        return {
            "tested_samples": tested,
            "violations": violations,
            "is_consistent": (violations == 0),
            "min_slack": round(float(slack), 4) if tested > 0 else 0.0
        }
