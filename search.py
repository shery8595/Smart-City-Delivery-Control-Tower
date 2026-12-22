"""Part B: Route Planning Search Algorithms from Scratch.

Includes: BFS, UCS, DLS, IDS, Greedy Best-First, and A*.
Full native support for blocked_cells, avoid_terrains, priority_stops, and memory node caps.
"""
import time
import heapq
from collections import deque
from typing import List, Tuple, Set, Dict, Optional, Any, Callable
from world import GridCity, DIRECTIONS, TERRAIN_NAMES
from heuristics import DeliveryHeuristic

class SearchNode:
    """Node in the search tree."""
    __slots__ = ('pos', 'delivered_mask', 'cost', 'path', 'actions', 'parent', 'h')
    
    def __init__(self, pos: Tuple[int, int], delivered_mask: int, cost: float, 
                 path: List[Tuple[int, int]], actions: List[str], h: float = 0.0):
        self.pos = pos
        self.delivered_mask = delivered_mask
        self.cost = cost
        self.path = path
        self.actions = actions
        self.h = h

    def __lt__(self, other: 'SearchNode') -> bool:
        # Comparison for priority queue: (cost + h)
        return (self.cost + self.h) < (other.cost + other.h)

class SearchResult:
    """Standardized result object for all search algorithms."""
    def __init__(self, algorithm: str, path: List[Tuple[int, int]], actions: List[str],
                 cost: float, nodes_expanded: int, peak_nodes: int, runtime_ms: float, status: str):
        self.algorithm = algorithm
        self.path = path
        self.actions = actions
        self.cost = round(cost, 2)
        self.nodes_expanded = nodes_expanded
        self.peak_nodes = peak_nodes
        self.runtime_ms = round(runtime_ms, 2)
        self.status = status

    def to_dict(self) -> Dict[str, Any]:
        return {
            "algorithm": self.algorithm,
            "status": self.status,
            "cost": self.cost,
            "path_length": len(self.path),
            "nodes_expanded": self.nodes_expanded,
            "peak_nodes": self.peak_nodes,
            "runtime_ms": self.runtime_ms
        }

class RoutePlanner:
    """From-scratch search planners supporting twists and dynamic constraints."""
    
    def __init__(self, city: GridCity, delivery_stops: List[Tuple[int, int]], 
                 payload_friction_alpha: float = 0.1):
        self.city = city
        self.stops = delivery_stops
        self.num_stops = len(delivery_stops)
        self.goal_mask = (1 << self.num_stops) - 1
        self.alpha = 0.1  # 10% extra cost per remaining undelivered parcel
        
        self.heuristic_engine = DeliveryHeuristic(self.stops, self.city.min_terrain_cost, min_twist_factor=1.0)

    def get_parcels_left(self, delivered_mask: int) -> int:
        """Count number of remaining undelivered parcels."""
        delivered_count = bin(delivered_mask).count('1')
        return max(0, self.num_stops - delivered_count)

    def get_transition_cost(self, next_pos: Tuple[int, int], current_delivered_mask: int) -> float:
        """Calculate movement cost: terrain_cost * (1 + 0.1 * parcels_left)."""
        base_cost = self.city.get_step_cost(next_pos[0], next_pos[1])
        if base_cost == float('inf'):
            return float('inf')
        
        parcels_left = self.get_parcels_left(current_delivered_mask)
        return base_cost * (1.0 + 0.1 * parcels_left)

    def get_successors(self, pos: Tuple[int, int], delivered_mask: int,
                       avoid_terrains: Optional[Set[str]] = None,
                       blocked_cells: Optional[Set[Tuple[int, int]]] = None,
                       priority_stops: Optional[List[int]] = None) -> List[Tuple[Tuple[int, int], int, float, str]]:
        """Generate valid successors: (next_pos, next_delivered_mask, step_cost, action)."""
        successors = []
        r, c = pos
        
        for act, (dr, dc) in DIRECTIONS.items():
            nr, nc = r + dr, c + dc
            next_pos = (nr, nc)
            
            # Check grid bounds and obstacles
            if not self.city.is_valid_cell(nr, nc):
                continue
                
            # Check dynamically blocked cells (e.g. rival, road closures)
            if blocked_cells and next_pos in blocked_cells:
                continue
                
            # Check avoid terrains constraint
            terrain_idx = self.city.grid[nr, nc]
            if avoid_terrains and terrain_idx >= 0:
                terrain_name = TERRAIN_NAMES[terrain_idx]
                if terrain_name in avoid_terrains:
                    continue
                    
            # Check if entering a delivery stop
            next_mask = delivered_mask
            valid_delivery = True
            for idx, stop in enumerate(self.stops):
                if next_pos == stop and not (delivered_mask & (1 << idx)):
                    # Check priority stops constraint:
                    # 1. If idx is in priority_stops, all earlier priority stops must already be delivered
                    # 2. If idx is NOT in priority_stops, ALL priority stops must already be delivered
                    if priority_stops:
                        if idx in priority_stops:
                            p_idx = priority_stops.index(idx)
                            for req_idx in priority_stops[:p_idx]:
                                if not (delivered_mask & (1 << req_idx)):
                                    valid_delivery = False
                                    break
                        else:
                            for req_idx in priority_stops:
                                if not (delivered_mask & (1 << req_idx)):
                                    valid_delivery = False
                                    break
                    if valid_delivery:
                        next_mask = delivered_mask | (1 << idx)
                        
            if not valid_delivery:
                continue
                
            cost = self.get_transition_cost(next_pos, delivered_mask)
            successors.append((next_pos, next_mask, cost, act))
            
        return successors

    # -------------------------------------------------------------
    # Breadth-First Search (Hop-Optimal, Ignores Terrain Cost)
    # -------------------------------------------------------------
    def bfs(self, start_pos: Tuple[int, int], target_mask: Optional[int] = None,
            blocked_cells: Optional[Set[Tuple[int, int]]] = None,
            avoid_terrains: Optional[Set[str]] = None,
            priority_stops: Optional[List[int]] = None,
            node_limit: int = 200000) -> SearchResult:
        t0 = time.perf_counter()
        target = self.goal_mask if target_mask is None else target_mask
        
        queue = deque([(start_pos, 0, 0.0, [start_pos], [])])
        visited = {(start_pos, 0)}
        expansions = 0
        peak_nodes = 1
        
        while queue:
            peak_nodes = max(peak_nodes, len(queue) + len(visited))
            if peak_nodes > node_limit:
                return SearchResult("BFS", [], [], 0.0, expansions, peak_nodes, (time.perf_counter() - t0)*1000, "NODE_LIMIT_EXCEEDED")
                
            pos, mask, cost, path, actions = queue.popleft()
            expansions += 1
            
            if (mask & target) == target:
                return SearchResult("BFS", path, actions, cost, expansions, peak_nodes, (time.perf_counter() - t0)*1000, "SUCCESS")
                
            for next_pos, next_mask, step_cost, act in self.get_successors(pos, mask, avoid_terrains, blocked_cells, priority_stops):
                state_key = (next_pos, next_mask)
                if state_key not in visited:
                    visited.add(state_key)
                    queue.append((next_pos, next_mask, cost + step_cost, path + [next_pos], actions + [act]))
                    
        return SearchResult("BFS", [], [], 0.0, expansions, peak_nodes, (time.perf_counter() - t0)*1000, "FAILED")

    # -------------------------------------------------------------
    # Uniform Cost Search (Dijkstra - Cost-Optimal)
    # -------------------------------------------------------------
    def ucs(self, start_pos: Tuple[int, int], target_mask: Optional[int] = None,
            blocked_cells: Optional[Set[Tuple[int, int]]] = None,
            avoid_terrains: Optional[Set[str]] = None,
            priority_stops: Optional[List[int]] = None,
            node_limit: int = 200000) -> SearchResult:
        t0 = time.perf_counter()
        target = self.goal_mask if target_mask is None else target_mask
        
        # Priority queue entry: (cost, counter, pos, mask, path, actions)
        counter = 0
        pq = [(0.0, counter, start_pos, 0, [start_pos], [])]
        best_cost = {(start_pos, 0): 0.0}
        expansions = 0
        peak_nodes = 1
        
        while pq:
            peak_nodes = max(peak_nodes, len(pq) + len(best_cost))
            if peak_nodes > node_limit:
                return SearchResult("UCS", [], [], 0.0, expansions, peak_nodes, (time.perf_counter() - t0)*1000, "NODE_LIMIT_EXCEEDED")
                
            cost, _, pos, mask, path, actions = heapq.heappop(pq)
            expansions += 1
            
            if (mask & target) == target:
                return SearchResult("UCS", path, actions, cost, expansions, peak_nodes, (time.perf_counter() - t0)*1000, "SUCCESS")
                
            if cost > best_cost.get((pos, mask), float('inf')):
                continue
                
            for next_pos, next_mask, step_cost, act in self.get_successors(pos, mask, avoid_terrains, blocked_cells, priority_stops):
                new_cost = cost + step_cost
                state_key = (next_pos, next_mask)
                if new_cost < best_cost.get(state_key, float('inf')):
                    best_cost[state_key] = new_cost
                    counter += 1
                    heapq.heappush(pq, (new_cost, counter, next_pos, next_mask, path + [next_pos], actions + [act]))
                    
        return SearchResult("UCS", [], [], 0.0, expansions, peak_nodes, (time.perf_counter() - t0)*1000, "FAILED")

    # -------------------------------------------------------------
    # Depth-Limited Search (DLS) with Cycle Avoidance on Path Stack
    # -------------------------------------------------------------
    def dls(self, start_pos: Tuple[int, int], limit: int, target_mask: Optional[int] = None,
            blocked_cells: Optional[Set[Tuple[int, int]]] = None,
            avoid_terrains: Optional[Set[str]] = None,
            node_limit: int = 100000) -> SearchResult:
        t0 = time.perf_counter()
        target = self.goal_mask if target_mask is None else target_mask
        expansions = 0
        peak_nodes = 1
        
        # in_current_path prevents cycles along the active recursion branch
        in_current_path = {(start_pos, 0)}
        
        def recursive_dls(pos, mask, cost, depth, path, actions):
            nonlocal expansions, peak_nodes
            expansions += 1
            peak_nodes = max(peak_nodes, len(in_current_path))
            
            if peak_nodes > node_limit:
                return "NODE_LIMIT_EXCEEDED", None, None, 0.0
                
            if (mask & target) == target:
                return "SUCCESS", path, actions, cost
                
            if depth >= limit:
                return "CUTOFF", None, None, 0.0
                
            cutoff_occurred = False
            for next_pos, next_mask, step_cost, act in self.get_successors(pos, mask, avoid_terrains, blocked_cells):
                state_key = (next_pos, next_mask)
                if state_key in in_current_path:
                    continue  # cycle avoidance along current path
                    
                in_current_path.add(state_key)
                res, r_path, r_act, r_cost = recursive_dls(
                    next_pos, next_mask, cost + step_cost, depth + 1, path + [next_pos], actions + [act]
                )
                in_current_path.remove(state_key)
                
                if res == "SUCCESS":
                    return "SUCCESS", r_path, r_act, r_cost
                elif res == "CUTOFF":
                    cutoff_occurred = True
                elif res == "NODE_LIMIT_EXCEEDED":
                    return "NODE_LIMIT_EXCEEDED", None, None, 0.0
                    
            return ("CUTOFF" if cutoff_occurred else "FAILED"), None, None, 0.0

        status, path, actions, cost = recursive_dls(start_pos, 0, 0.0, 0, [start_pos], [])
        return SearchResult("DLS", path or [], actions or [], cost, expansions, peak_nodes, (time.perf_counter() - t0)*1000, status)

    # -------------------------------------------------------------
    # Iterative Deepening Search (IDS, Depth 8 to 10 for Subproblem)
    # -------------------------------------------------------------
    def ids(self, start_pos: Tuple[int, int], max_depth: int = 10, target_mask: Optional[int] = None,
            blocked_cells: Optional[Set[Tuple[int, int]]] = None,
            avoid_terrains: Optional[Set[str]] = None,
            node_limit: int = 50000) -> SearchResult:
        t0 = time.perf_counter()
        total_expansions = 0
        overall_peak_nodes = 1
        
        for depth in range(max_depth + 1):
            res = self.dls(start_pos, depth, target_mask, blocked_cells, avoid_terrains, node_limit)
            total_expansions += res.nodes_expanded
            overall_peak_nodes = max(overall_peak_nodes, res.peak_nodes)
            
            if res.status == "SUCCESS":
                return SearchResult("IDS", res.path, res.actions, res.cost, total_expansions, overall_peak_nodes, (time.perf_counter() - t0)*1000, "SUCCESS")
            elif res.status == "NODE_LIMIT_EXCEEDED":
                return SearchResult("IDS", [], [], 0.0, total_expansions, overall_peak_nodes, (time.perf_counter() - t0)*1000, "NODE_LIMIT_EXCEEDED")
            elif res.status == "FAILED":
                return SearchResult("IDS", [], [], 0.0, total_expansions, overall_peak_nodes, (time.perf_counter() - t0)*1000, "FAILED")
                
        return SearchResult("IDS", [], [], 0.0, total_expansions, overall_peak_nodes, (time.perf_counter() - t0)*1000, "CUTOFF")

    # -------------------------------------------------------------
    # Greedy Best-First Search (Priority = h(n))
    # -------------------------------------------------------------
    def greedy(self, start_pos: Tuple[int, int], target_mask: Optional[int] = None,
               blocked_cells: Optional[Set[Tuple[int, int]]] = None,
               avoid_terrains: Optional[Set[str]] = None,
               priority_stops: Optional[List[int]] = None,
               heuristic_fn: Optional[Callable] = None,
               node_limit: int = 200000) -> SearchResult:
        t0 = time.perf_counter()
        target = self.goal_mask if target_mask is None else target_mask
        h_fn = heuristic_fn or self.heuristic_engine.custom_heuristic
        
        counter = 0
        h_init = h_fn(start_pos, 0)
        pq = [(h_init, counter, start_pos, 0, 0.0, [start_pos], [])]
        visited = {(start_pos, 0)}
        expansions = 0
        peak_nodes = 1
        
        while pq:
            peak_nodes = max(peak_nodes, len(pq) + len(visited))
            if peak_nodes > node_limit:
                return SearchResult("Greedy", [], [], 0.0, expansions, peak_nodes, (time.perf_counter() - t0)*1000, "NODE_LIMIT_EXCEEDED")
                
            _, _, pos, mask, cost, path, actions = heapq.heappop(pq)
            expansions += 1
            
            if (mask & target) == target:
                return SearchResult("Greedy", path, actions, cost, expansions, peak_nodes, (time.perf_counter() - t0)*1000, "SUCCESS")
                
            for next_pos, next_mask, step_cost, act in self.get_successors(pos, mask, avoid_terrains, blocked_cells, priority_stops):
                state_key = (next_pos, next_mask)
                if state_key not in visited:
                    visited.add(state_key)
                    counter += 1
                    h_val = h_fn(next_pos, next_mask)
                    heapq.heappush(pq, (h_val, counter, next_pos, next_mask, cost + step_cost, path + [next_pos], actions + [act]))
                    
        return SearchResult("Greedy", [], [], 0.0, expansions, peak_nodes, (time.perf_counter() - t0)*1000, "FAILED")

    # -------------------------------------------------------------
    # A* Search (Priority = g(n) + h(n) - Cost-Optimal if h Admissible)
    # -------------------------------------------------------------
    def a_star(self, start_pos: Tuple[int, int], target_mask: Optional[int] = None,
               blocked_cells: Optional[Set[Tuple[int, int]]] = None,
               avoid_terrains: Optional[Set[str]] = None,
               priority_stops: Optional[List[int]] = None,
               heuristic_fn: Optional[Callable] = None,
               node_limit: int = 200000) -> SearchResult:
        t0 = time.perf_counter()
        target = self.goal_mask if target_mask is None else target_mask
        h_fn = heuristic_fn or self.heuristic_engine.custom_heuristic
        
        counter = 0
        h_init = h_fn(start_pos, 0)
        pq = [(h_init, 0.0, counter, start_pos, 0, [start_pos], [])]
        best_g = {(start_pos, 0): 0.0}
        expansions = 0
        peak_nodes = 1
        
        while pq:
            peak_nodes = max(peak_nodes, len(pq) + len(best_g))
            if peak_nodes > node_limit:
                return SearchResult("A*", [], [], 0.0, expansions, peak_nodes, (time.perf_counter() - t0)*1000, "NODE_LIMIT_EXCEEDED")
                
            f_val, g_cost, _, pos, mask, path, actions = heapq.heappop(pq)
            expansions += 1
            
            if (mask & target) == target:
                return SearchResult("A*", path, actions, g_cost, expansions, peak_nodes, (time.perf_counter() - t0)*1000, "SUCCESS")
                
            if g_cost > best_g.get((pos, mask), float('inf')):
                continue
                
            for next_pos, next_mask, step_cost, act in self.get_successors(pos, mask, avoid_terrains, blocked_cells, priority_stops):
                new_g = g_cost + step_cost
                state_key = (next_pos, next_mask)
                if new_g < best_g.get(state_key, float('inf')):
                    best_g[state_key] = new_g
                    counter += 1
                    h_val = h_fn(next_pos, next_mask)
                    new_f = new_g + h_val
                    heapq.heappush(pq, (new_f, new_g, counter, next_pos, next_mask, path + [next_pos], actions + [act]))
                    
        return SearchResult("A*", [], [], 0.0, expansions, peak_nodes, (time.perf_counter() - t0)*1000, "FAILED")

    # -------------------------------------------------------------
    # General API plan_route for LLM and Direct Calling
    # -------------------------------------------------------------
    def plan_route(self, algorithm: str = "a_star", 
                   priority_stops: Optional[List[int]] = None,
                   avoid_terrains: Optional[List[str]] = None,
                   blocked_cells: Optional[List[Tuple[int, int]]] = None,
                   start_pos: Optional[Tuple[int, int]] = None,
                   node_limit: int = 200000) -> SearchResult:
        """Unified entry point for route planning supporting all constraints."""
        start = tuple(start_pos) if start_pos is not None else (0, 0)
        avoid_set = set(avoid_terrains) if avoid_terrains else None
        blocked_set = set(blocked_cells) if blocked_cells else None
        
        algo = algorithm.lower().strip()
        if algo == "a*" or algo == "a_star":
            return self.a_star(start, blocked_cells=blocked_set, avoid_terrains=avoid_set,
                               priority_stops=priority_stops, node_limit=node_limit)
        elif algo == "ucs" or algo == "dijkstra":
            return self.ucs(start, blocked_cells=blocked_set, avoid_terrains=avoid_set,
                            priority_stops=priority_stops, node_limit=node_limit)
        elif algo == "bfs":
            return self.bfs(start, blocked_cells=blocked_set, avoid_terrains=avoid_set,
                            priority_stops=priority_stops, node_limit=node_limit)
        elif algo == "greedy":
            return self.greedy(start, blocked_cells=blocked_set, avoid_terrains=avoid_set,
                               priority_stops=priority_stops, node_limit=node_limit)
        elif algo == "ids":
            return self.ids(start, max_depth=10, blocked_cells=blocked_set, avoid_terrains=avoid_set, node_limit=node_limit)
        else:
            raise ValueError(f"Unknown algorithm: {algorithm}. Must be one of ['bfs', 'ucs', 'dls', 'ids', 'greedy', 'a_star']")
