"""A Sector is the rectangular (x, y) region of the grid an ASP is responsible for.

A sector spans all altitude layers of the grid within its horizontal bounds.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass

from utm.airspace.grid import Cell, Grid


@dataclass(frozen=True)
class Sector:
    sector_id: str
    x_min: int
    x_max: int
    y_min: int
    y_max: int

    def contains_xy(self, x: int, y: int) -> bool:
        return self.x_min <= x < self.x_max and self.y_min <= y < self.y_max

    def contains(self, cell: Cell) -> bool:
        x, y, _z = cell
        return self.contains_xy(x, y)

    def cells(self, grid: Grid) -> Iterator[Cell]:
        for x in range(self.x_min, self.x_max):
            for y in range(self.y_min, self.y_max):
                for z in range(grid.layers):
                    cell = (x, y, z)
                    if grid.is_free(cell):
                        yield cell
