"""Flight plan and space-time path used when executing agents on the grid."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum, auto

from utm.airspace.grid import Cell


class PlanStatus(Enum):
    SUBMITTED = auto()
    AUTHORIZED = auto()
    ACTIVE = auto()
    COMPLETED = auto()
    REJECTED = auto()


@dataclass
class Path:
    """Space-time path: cell at each absolute timestep from start_time."""
    start_time: int
    cells: list[Cell]

    def cell_at(self, t: int) -> Cell | None:
        idx = t - self.start_time
        if 0 <= idx < len(self.cells):
            return self.cells[idx]
        return None

    @property
    def end_time(self) -> int:
        return self.start_time + len(self.cells) - 1

    def __len__(self) -> int:
        return len(self.cells)


@dataclass
class FlightPlan:
    plan_id: str
    agent_id: str
    origin: Cell
    destination: Cell
    requested_departure: int = 0
    priority: int = 0
    path: Path | None = None
    status: PlanStatus = PlanStatus.SUBMITTED
    delay: int = 0
