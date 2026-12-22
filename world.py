"""Part A: World Model, NumPy Vectorized Cost Mapping, and Simulation Engine.

CS-370 Open Ended Lab.
"""
import time
import json
import os
import numpy as np
from typing import Dict, List, Tuple, Optional, Any
from config.team_config import stamp, MEMBERS

TERRAIN_NAMES = ["road", "grass", "mud", "ford"]
DIRECTIONS = {
    "N": (-1, 0),
    "S": (1, 0),
    "E": (0, 1),
    "W": (0, -1)
}
ORTHOGONAL_SLIPS = {
    "N": [("W", (0, -1)), ("E", (0, 1))],
    "S": [("W", (0, -1)), ("E", (0, 1))],
    "E": [("N", (-1, 0)), ("S", (1, 0))],
    "W": [("N", (-1, 0)), ("S", (1, 0))]
}

class GridCity:
    """Represents the city grid with terrain, obstacle masking, and cost lookup."""
    
    def __init__(self, grid: np.ndarray, terrain_costs: Dict[str, int], instance_meta: Optional[Dict[str, Any]] = None):
        self.grid = np.array(grid, dtype=int)
        self.rows = self.grid.shape[0]
        self.cols = self.grid.shape[1]
        self.size = self.rows
        self.terrain_costs = terrain_costs
        self.meta = instance_meta or {}
        
        # Build 1D cost table indexed by terrain int (0: road, 1: grass, 2: mud, 3: ford)
        self.cost_table = np.array([terrain_costs[name] for name in TERRAIN_NAMES], dtype=float)
        self.min_terrain_cost = float(min(self.terrain_costs.values()))
        self.max_terrain_cost = float(max(self.terrain_costs.values()))
        
        # Compute vectorized cost map
        self.cost_map = self.build_cost_map_vectorized()

    def build_cost_map_vectorized(self) -> np.ndarray:
        """Vectorized cost map using NumPy lookup table and conditional mask for blocked cells (-1)."""
        return np.where(self.grid < 0, np.inf, self.cost_table[self.grid])

    def build_cost_map_python_loop(self) -> List[List[float]]:
        """Pure-Python loop version of cost map construction for benchmarking."""
        cost_grid = [[np.inf] * self.cols for _ in range(self.rows)]
        costs = [self.terrain_costs[name] for name in TERRAIN_NAMES]
        for r in range(self.rows):
            for c in range(self.cols):
                val = int(self.grid[r, c])
                if val >= 0:
                    cost_grid[r][c] = float(costs[val])
                else:
                    cost_grid[r][c] = float('inf')
        return cost_grid

    def benchmark_vectorization(self, iterations: int = 100) -> Dict[str, float]:
        """Benchmark NumPy vectorized cost map vs pure-Python loop.
        
        Returns runtime in milliseconds and the measured speedup factor.
        """
        # Warmup
        _ = self.build_cost_map_vectorized()
        _ = self.build_cost_map_python_loop()
        
        # Benchmark Python loop
        t0 = time.perf_counter()
        for _ in range(iterations):
            _ = self.build_cost_map_python_loop()
        t_loop = (time.perf_counter() - t0) / iterations * 1000.0  # ms
        
        # Benchmark NumPy vectorized
        t0 = time.perf_counter()
        for _ in range(iterations):
            _ = self.build_cost_map_vectorized()
        t_vec = (time.perf_counter() - t0) / iterations * 1000.0  # ms
        
        speedup = t_loop / t_vec if t_vec > 0 else 0.0
        return {
            "loop_ms": round(t_loop, 4),
            "vectorized_ms": round(t_vec, 4),
            "speedup_factor": round(speedup, 2)
        }

    def is_valid_cell(self, r: int, c: int) -> bool:
        """Check if coordinates lie within grid boundaries and are not blocked."""
        return 0 <= r < self.rows and 0 <= c < self.cols and self.grid[r, c] >= 0

    def get_step_cost(self, r: int, c: int) -> float:
        """Get traversal cost of cell (r, c)."""
        if not (0 <= r < self.rows and 0 <= c < self.cols):
            return np.inf
        val = self.grid[r, c]
        if val < 0:
            return np.inf
        return float(self.cost_table[val])

class DeliverySimulator:
    """Stochastic environment simulator with slip probability and twist dynamics."""
    
    def __init__(self, city: GridCity, slip_probability: float, rng_seed: Optional[int] = 42):
        self.city = city
        self.slip_probability = slip_probability
        self.rng = np.random.default_rng(rng_seed)
        
    def step(self, current_pos: Tuple[int, int], action: str) -> Tuple[Tuple[int, int], float, bool]:
        """Execute action with stochastic slipping.
        
        Returns:
            next_pos: Tuple[int, int]
            cost: float (energy/traversal cost of destination cell)
            slipped: bool (True if slip occurred)
        """
        if action not in DIRECTIONS:
            raise ValueError(f"Invalid action '{action}'. Must be one of {list(DIRECTIONS.keys())}")
        
        slipped = False
        intended_dr, intended_dc = DIRECTIONS[action]
        
        # Check if slip occurs
        if self.rng.random() < self.slip_probability:
            slipped = True
            # Choose one of the two orthogonal slip directions
            slip_choices = ORTHOGONAL_SLIPS[action]
            slip_act, (dr, dc) = slip_choices[self.rng.choice(len(slip_choices))]
        else:
            dr, dc = intended_dr, intended_dc
            
        nr, nc = current_pos[0] + dr, current_pos[1] + dc
        
        # If move lands on valid cell, update position
        if self.city.is_valid_cell(nr, nc):
            return (nr, nc), self.city.get_step_cost(nr, nc), slipped
        else:
            # Bump into wall/obstacle: remain in place, pay terrain cost of current cell
            return current_pos, self.city.get_step_cost(current_pos[0], current_pos[1]), slipped

def load_instance(json_path: str = "instance.json") -> Tuple[GridCity, Dict[str, Any]]:
    """Load instance data from json and corresponding npy grid."""
    if not os.path.exists(json_path):
        raise FileNotFoundError(f"Instance file '{json_path}' not found. Run 'python oel_instance.py ID1 ID2 ID3 > instance.json' first.")
    
    with open(json_path, "r") as f:
        meta = json.load(f)
        
    instance_id = meta.get("instance_id", "")
    npy_path = f"grid_{instance_id}.npy"
    if not os.path.exists(npy_path):
        # Fallback to search any .npy grid
        npy_files = [f for f in os.listdir(".") if f.startswith("grid_") and f.endswith(".npy")]
        if npy_files:
            npy_path = npy_files[0]
        else:
            raise FileNotFoundError(f"Grid npy file 'grid_{instance_id}.npy' not found.")
            
    grid = np.load(npy_path)
    city = GridCity(grid, meta["terrain_cost"], meta)
    return city, meta

def peas_description(meta: Dict[str, Any], third_twist: str) -> Dict[str, str]:
    """Generate formal PEAS specification for the report and logs."""
    assigned_twists = ", ".join(meta.get("twists", []))
    rival = meta.get("adversary", "unknown")
    slip = meta.get("slip_probability", 0.2)
    
    return {
        "Performance Measure": "Minimize total traversal cost and time steps, successfully deliver all parcels to designated stops, avoid rival interception, and minimize penalties from slips and terrain friction.",
        "Environment": f"{meta.get('grid_size', 30)}x30 Grid city with heterogeneous terrain (road, grass, mud, ford) and obstacle blocks; non-deterministic slip (p={slip}); active adversary ({rival}); assigned twists ({assigned_twists}); custom twist ({third_twist}).",
        "Actuators": "Discrete orthogonal locomotion: Move North, Move South, Move East, Move West.",
        "Sensors": "GPS coordinate sensor (row, col), terrain composition analyzer, slip accelerometer, proximity radar detecting rival position, and delivered parcel inventory bitmask."
    }
