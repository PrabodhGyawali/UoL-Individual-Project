from __future__ import annotations

from dataclasses import dataclass

from utm.airspace.grid import Cell
from utm.flightplan import FlightPlan


@dataclass
class Agent:
    agent_id: str
    current_cell: Cell
    flight_plan: FlightPlan | None = None
    current_sector_id: str = ""
    path_index: int = 0
    finished: bool = False

    def advance_to(self, cell: Cell, sector_id: str, path_index: int) -> None:
        self.current_cell = cell
        self.current_sector_id = sector_id
        self.path_index = path_index
