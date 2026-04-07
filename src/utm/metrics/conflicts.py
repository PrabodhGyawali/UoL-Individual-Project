"""Pairwise conflict counting across a batch of paths (benchmarking).

Solvers that coordinate (PrioritizedSolver, CBSSolver) should always produce zero
conflicts among the paths they return; this is mainly useful to quantify how many
conflicts a *naive*, uncoordinated planner (IndependentAstarSolver) leaves behind.
"""

from __future__ import annotations

from utm.airspace.grid import Cell
from utm.solvers.spacetime_astar import Path


def count_conflicts(paths: dict[str, Path]) -> int:
    ids = list(paths.keys())
    if len(ids) < 2:
        return 0
    min_t = min(p.start_time for p in paths.values())
    max_t = max(p.end_time for p in paths.values())

    conflicts = 0

    for t in range(min_t, max_t + 1):
        occupants: dict[Cell, list[str]] = {}
        for aid in ids:
            cell = paths[aid].cell_at(t)
            if cell is None:
                continue
            occupants.setdefault(cell, []).append(aid)
        for occs in occupants.values():
            n = len(occs)
            if n > 1:
                conflicts += n * (n - 1) // 2

    for t in range(min_t, max_t):
        pos_t = {aid: paths[aid].cell_at(t) for aid in ids}
        pos_t1 = {aid: paths[aid].cell_at(t + 1) for aid in ids}
        for i in range(len(ids)):
            for j in range(i + 1, len(ids)):
                a, b = ids[i], ids[j]
                if None in (pos_t[a], pos_t[b], pos_t1[a], pos_t1[b]):
                    continue
                if (pos_t[a] == pos_t1[b] and pos_t[b] == pos_t1[a] and pos_t[a] != pos_t[b]):
                    conflicts += 1

    return conflicts
