"""Naive baseline: plan every agent independently, ignoring others in the batch.

Useful as an evaluation baseline to quantify conflicts when there is no
coordination - not safe for real traffic (no separation guarantee).
"""

from utm.solvers.base import Solver
from utm.solvers.spacetime_astar import space_time_astar


class IndependentAstarSolver(Solver):
    name = "astar"

    def __init__(self, max_horizon=200):
        self.max_horizon = max_horizon

    def plan(self, grid, requests, reservations):
        result = {}
        for req in requests:
            path = space_time_astar(
                grid,
                req.start,
                req.goal,
                req.start_time,
                reservations,
                req.agent_id,
                max_horizon=self.max_horizon,
            )
            if path is not None:
                result[req.agent_id] = path
        return result
