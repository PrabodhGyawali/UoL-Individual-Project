from __future__ import annotations

import itertools
import math
import random
from dataclasses import dataclass, field

from utm.airspace.grid import Cell, Grid
from utm.flightplan import FlightPlan, PlanStatus


@dataclass
class DemandGenerator:
    grid: Grid
    arrival_rate: float
    rng: random.Random
    min_distance: int = 0
    """Minimum Manhattan origin-destination distance (controls requested flight length)."""
    max_distance: int | None = None
    _counter: itertools.count = field(default_factory=itertools.count, repr=False)
    """Maximum Manhattan origin-destination distance, or None for no upper bound."""

    def generate(self, now: int) -> list[FlightPlan]:
        plans: list[FlightPlan] = []
        for _ in range(self._sample_poisson(self.arrival_rate)):
            origin = self._random_free_cell()
            destination = self._random_cell_at_distance(origin)
            n = next(self._counter)
            plan_id = f"fp{n}"
            plans.append(
                FlightPlan(
                    plan_id=plan_id,
                    agent_id=f"uas-{plan_id}",
                    origin=origin,
                    destination=destination,
                    requested_departure=now,
                    status=PlanStatus.SUBMITTED,
                )
            )
        return plans

    def _sample_poisson(self, lam: float) -> int:
        """Knuth's algorithm; avoids a numpy dep for a simple arrival process."""
        if lam <= 0:
            return 0
        threshold = math.exp(-lam)
        k = 0
        p = 1.0
        while True:
            k += 1
            p *= self.rng.random()
            if p <= threshold:
                return k - 1

    def _random_free_cell(self, attempts: int = 200) -> Cell:
        for _ in range(attempts):
            cell = (
                self.rng.randrange(self.grid.width),
                self.rng.randrange(self.grid.height),
                self.rng.randrange(self.grid.layers),
            )
            if self.grid.is_free(cell):
                return cell
        raise RuntimeError("could not find a free origin cell")

    def _random_cell_at_distance(self, origin: Cell, attempts: int = 200) -> Cell:
        """A free cell whose Manhattan distance from `origin` falls within
        [min_distance, max_distance]. Falls back to any free cell != origin if
        no cell satisfying the distance band is found within `attempts` tries
        (e.g. a distance band that does not fit on a small grid)."""
        for _ in range(attempts):
            cell = (
                self.rng.randrange(self.grid.width),
                self.rng.randrange(self.grid.height),
                self.rng.randrange(self.grid.layers),
            )
            if cell == origin or not self.grid.is_free(cell):
                continue
            distance = Grid.manhattan(origin, cell)
            if distance < self.min_distance:
                continue
            if self.max_distance is not None and distance > self.max_distance:
                continue
            return cell

        for _ in range(attempts):
            cell = (
                self.rng.randrange(self.grid.width),
                self.rng.randrange(self.grid.height),
                self.rng.randrange(self.grid.layers),
            )
            if cell != origin and self.grid.is_free(cell):
                return cell
        raise RuntimeError("could not find a free destination cell")
