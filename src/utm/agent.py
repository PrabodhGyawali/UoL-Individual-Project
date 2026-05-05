"""Runtime state of a UAS executing an authorized flight plan."""

from __future__ import annotations

from dataclasses import dataclass

from utm.airspace.grid import Cell
from utm.flightplan import FlightPlan


@dataclass
class Agent:
    agent_id: str
    current_cell: Cell
    flight_plan: FlightPlan | None = None
    path_index: int = 0
    finished: bool = False

    def advance_to(self, cell: Cell, path_index: int) -> None:
        self.current_cell = cell
        self.path_index = path_index
