# Cooperative Pathfinding by David Silver helped with implementation of space-time a star.
# Link to article: https://davidstarsilver.wordpress.com/wp-content/uploads/2025/05/aiw-06.pdf

from __future__ import annotations

import heapq
import itertools
import math
from dataclasses import dataclass

from utm.airspace.grid import Cell, Grid
from utm.solvers.base import ReservationTable

StateKey = tuple[Cell, int]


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


reservations: ReservationTable = ReservationTable()


def space_time_astar(
    grid: Grid,
    start: Cell,
    goal: Cell,
    start_time: int,
    reservations: ReservationTable,
    agent_id: str,
    max_horizon: int = 200,
    allow_vertical: bool = True,
    blocked_vertices: frozenset[tuple[Cell, int]] = frozenset(),
    blocked_edges: frozenset[tuple[Cell, Cell, int]] = frozenset(),
) -> Path | None:
    """Shortest space-time path avoiding reservations and optional CBS blocks."""
    if not grid.is_free(start) or not grid.is_free(goal):
        return None
    if not reservations.is_vertex_free(start, start_time, agent_id):
        return None
    if (start, start_time) in blocked_vertices:
        return None

    counter = itertools.count()
    max_time = start_time + max_horizon

    open_heap: list[tuple[int, int, StateKey]] = []
    start_key: StateKey = (start, start_time)
    heapq.heappush(
        open_heap, (grid.manhattan(start, goal), next(counter), start_key)
    )
    g_score: dict[StateKey, int] = {start_key: 0}
    parent: dict[StateKey, StateKey] = {}
    closed: set[StateKey] = set()

    while open_heap:
        _f, _, key = heapq.heappop(open_heap)
        if key in closed:
            continue
        closed.add(key)
        cell, t = key

        if cell == goal:
            return _reconstruct(parent, key, start_time)

        if t >= max_time:
            continue

        for nxt in grid.neighbors(cell, allow_vertical=allow_vertical):
            nt = t + 1
            if not reservations.is_vertex_free(nxt, nt, agent_id):
                continue
            if not reservations.is_edge_free(cell, nxt, t, agent_id):
                continue
            if (nxt, nt) in blocked_vertices:
                continue
            if (cell, nxt, t) in blocked_edges:
                continue
            nkey: StateKey = (nxt, nt)
            tent = g_score[key] + 1
            if tent >= g_score.get(nkey, math.inf):
                continue
            g_score[nkey] = tent
            parent[nkey] = key
            heapq.heappush(
                open_heap,
                (tent + grid.manhattan(nxt, goal), next(counter), nkey),
            )

    return None


def _reconstruct(
    parent: dict[StateKey, StateKey], key: StateKey, start_time: int
) -> Path:
    cells: list[Cell] = []
    cur: StateKey | None = key
    while cur is not None:
        cells.append(cur[0])
        cur = parent.get(cur)
    cells.reverse()
    return Path(start_time=start_time, cells=cells)
