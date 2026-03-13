"""3D grid model of the airspace: (x, y, z) cells where z is a discrete altitude layer."""

from __future__ import annotations

from dataclasses import dataclass, field

Cell = tuple[int, int, int]

# Horizontal moves (4-connected) plus climb/descend and wait-in-place.
_HORIZONTAL_MOVES: tuple[Cell, ...] = ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0))
_VERTICAL_MOVES: tuple[Cell, ...] = ((0, 0, 1), (0, 0, -1))
_WAIT: Cell = (0, 0, 0)


@dataclass
class Grid:
    """A width x height x layers lattice with optional no-fly cells."""

    width: int
    height: int
    layers: int
    no_fly: set[Cell] = field(default_factory=set)

    def in_bounds(self, cell: Cell) -> bool:
        x, y, z = cell
        return 0 <= x < self.width and 0 <= y < self.height and 0 <= z < self.layers

    def is_free(self, cell: Cell) -> bool:
        return self.in_bounds(cell) and cell not in self.no_fly

    def neighbors(self, cell: Cell, allow_vertical: bool = True) -> list[Cell]:
        """Cells reachable in one timestep, including waiting in place."""
        x, y, z = cell
        moves = _HORIZONTAL_MOVES + (_VERTICAL_MOVES if allow_vertical else ()) + (_WAIT,)
        result: list[Cell] = []
        for dx, dy, dz in moves:
            candidate = (x + dx, y + dy, z + dz)
            if self.is_free(candidate):
                result.append(candidate)
        return result

    @staticmethod
    def manhattan(a: Cell, b: Cell) -> int:
        return abs(a[0] - b[0]) + abs(a[1] - b[1]) + abs(a[2] - b[2])
