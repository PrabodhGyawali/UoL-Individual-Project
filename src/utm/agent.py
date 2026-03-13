"""Runtime state of a UAS in the discrete simulator."""

from __future__ import annotations

from dataclasses import dataclass

from utm.airspace.grid import Cell


@dataclass
class Agent:
    agent_id: str
    current_cell: Cell
    finished: bool = False

    def advance_to(self, cell: Cell) -> None:
        self.current_cell = cell