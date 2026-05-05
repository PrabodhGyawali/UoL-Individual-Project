"""Order agents by priority, plan each sequentially against a working table
that accumulates previously planned agents in the batch.
"""

from __future__ import annotations

from utm.airspace.grid import Grid
from utm.solvers.base import AgentRequest, ReservationTable, Solver
from utm.solvers.spacetime_astar import space_time_astar
from utm.flightplan import Path

class PrioritizedSolver(Solver):
    name = "prioritized"

    def __init__(self, max_horizon: int = 200):
        self.max_horizon = max_horizon

    def plan(
        self,
        grid: Grid,
        requests: list[AgentRequest],
        reservations: ReservationTable,
    ) -> dict[str, Path]:
        working = reservations.copy()
        result: dict[str, Path] = {}

        ordered = sorted(
            requests, key=lambda r: (-r.priority, r.start_time, r.agent_id)
        )
        for req in ordered:
            path = space_time_astar(
                grid,
                req.start,
                req.goal,
                req.start_time,
                working,
                req.agent_id,
                max_horizon=self.max_horizon,
            )
            if path is None:
                continue
            working.add_path(req.agent_id, path)
            result[req.agent_id] = path

        return result
