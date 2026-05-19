from __future__ import annotations

import itertools
import random
from dataclasses import dataclass, field

from utm.airspace.grid import Cell, Grid
from utm.flightplan import FlightPlan, PlanStatus


@dataclass
class DemandGenerator:
    grid: Grid
    rng: random.Random
    spawn_chance: float = 0.5
    max_spawn_per_tick: int = 2
    _counter: itertools.count = field(default_factory=itertools.count, repr=False)

    def generate(self, now: int, occupied: set[Cell]) -> list[FlightPlan]:
        free = [
            (x, y, z)
            for x in range(self.grid.width)
            for y in range(self.grid.height)
            for z in range(self.grid.layers)
            if self.grid.is_free((x, y, z)) and (x, y, z) not in occupied
        ]
        plans: list[FlightPlan] = []
        while (
            len(plans) < self.max_spawn_per_tick
            and len(free) >= 2
            and self.rng.random() < self.spawn_chance
        ):
            start = self.rng.choice(free)
            goals = [c for c in free if c != start]
            if not goals:
                break
            goal = self.rng.choice(goals)
            free = [c for c in free if c != start]
            n = next(self._counter)
            aid = f"a{n}"
            plans.append(
                FlightPlan(
                    plan_id=f"fp-{aid}",
                    agent_id=aid,
                    origin=start,
                    destination=goal,
                    requested_departure=now,
                    status=PlanStatus.SUBMITTED,
                )
            )
        return plans
