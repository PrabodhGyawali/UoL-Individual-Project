from __future__ import annotations

from utm.solvers.spacetime_astar import Path


def paths_conflict_free(paths: dict[str, Path]) -> bool:
    """True if no two paths share a cell at the same time, and none swap cells."""
    ids = list(paths.keys())
    if not ids:
        return True
    min_t = min(p.start_time for p in paths.values())
    max_t = max(p.end_time for p in paths.values())

    for t in range(min_t, max_t + 1):
        seen: dict[tuple[int, int, int], str] = {}
        for aid in ids:
            cell = paths[aid].cell_at(t)
            if cell is None:
                continue
            if cell in seen:
                return False
            seen[cell] = aid

    for t in range(min_t, max_t):
        pos_t = {aid: paths[aid].cell_at(t) for aid in ids}
        pos_t1 = {aid: paths[aid].cell_at(t + 1) for aid in ids}
        for i in range(len(ids)):
            for j in range(i + 1, len(ids)):
                a, b = ids[i], ids[j]
                if None in (pos_t[a], pos_t[b], pos_t1[a], pos_t1[b]):
                    continue
                if (
                    pos_t[a] == pos_t1[b]
                    and pos_t[b] == pos_t1[a]
                    and pos_t[a] != pos_t[b]
                ):
                    return False
    return True
