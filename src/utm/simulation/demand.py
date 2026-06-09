"""Generates new flight-plan submissions over time (a Poisson arrival process per sector)."""

from __future__ import annotations

import itertools
import math
import random
from dataclasses import dataclass, field

from utm.airspace.grid import Cell, Grid
from utm.airspace.network import SectorNetwork
from utm.airspace.sector import Sector
from utm.flightplan import FlightPlan


@dataclass
class DemandGenerator:
    grid: Grid
    network: SectorNetwork
    arrival_rate: float
    rng: random.Random
    min_priority: int = 0
    max_priority: int = 0
    min_distance: int = 0
    """Minimum Manhattan origin-destination distance (controls requested flight length)."""
    max_distance: int | None = None
    """Maximum Manhattan origin-destination distance, or None for no upper bound."""

    _counter: itertools.count = field(default_factory=itertools.count, repr=False)

    def generate(self, now: int) -> list[FlightPlan]:
        plans: list[FlightPlan] = []
        for sector in self.network.sectors.values():
            for _ in range(self._sample_poisson(self.arrival_rate)):
                origin = self._random_cell_in_sector(sector)
                destination = self._random_cell_at_distance(origin)
                plan_id = f"fp{next(self._counter)}"
                priority = (
                    self.rng.randint(self.min_priority, self.max_priority)
                    if self.max_priority > self.min_priority
                    else self.min_priority
                )
                plans.append(
                    FlightPlan(
                        plan_id=plan_id,
                        agent_id=f"uas-{plan_id}",
                        origin=origin,
                        destination=destination,
                        requested_departure=now,
                        priority=priority,
                    )
                )
        return plans

    def _sample_poisson(self, lam: float) -> int:
        """Knuth's algorithm; avoids a numpy dependency for a simple arrival process."""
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

    def _random_cell_in_sector(self, sector: Sector, attempts: int = 25) -> Cell:
        for _ in range(attempts):
            cell = (
                self.rng.randrange(sector.x_min, sector.x_max),
                self.rng.randrange(sector.y_min, sector.y_max),
                self.rng.randrange(self.grid.layers),
            )
            if self.grid.is_free(cell):
                return cell
        raise RuntimeError(f"could not find a free cell in sector {sector.sector_id}")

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
