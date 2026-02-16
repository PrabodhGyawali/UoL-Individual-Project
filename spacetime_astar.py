# Cooperative Pathfinding by David Silver helped with implementation of space-time a star.
# Link to article: https://davidstarsilver.wordpress.com/wp-content/uploads/2025/05/aiw-06.pdf

import heapq
import itertools
import math


class Path:
    """Space-time path: cell at each absolute timestep from start_time."""

    def __init__(self, start_time, cells):
        self.start_time = start_time
        self.cells = list(cells)

    def cell_at(self, t):
        idx = t - self.start_time
        if 0 <= idx < len(self.cells):
            return self.cells[idx]
        return None

    @property
    def end_time(self):
        return self.start_time + len(self.cells) - 1

    def __len__(self):
        return len(self.cells)


class ReservationTable:
    """Vertex (cell, t) and edge (from, to, t) occupancy -> agent_id."""

    def __init__(self):
        self.vertex = {}  # (cell, t) -> agent_id
        self.edge = {}    # (from_cell, to_cell, t) -> agent_id

    def is_vertex_free(self, cell, t, agent_id=None):
        who = self.vertex.get((cell, t))
        return who is None or who == agent_id

    def is_edge_free(self, from_cell, to_cell, t, agent_id=None):
        # block reverse move at same t (swap / edge conflict)
        who = self.edge.get((to_cell, from_cell, t))
        return who is None or who == agent_id

    def add_path(self, agent_id, path):
        """Reserve a Path (or list of cells with start_time=0 if bare list)."""
        if isinstance(path, Path):
            start_time = path.start_time
            cells = path.cells
        else:
            start_time = 0
            cells = path
        for i, cell in enumerate(cells):
            t = start_time + i
            self.vertex[(cell, t)] = agent_id
            if i + 1 < len(cells):
                self.edge[(cell, cells[i + 1], t)] = agent_id

    def clear(self):
        self.vertex.clear()
        self.edge.clear()


reservations = ReservationTable()


def space_time_astar(
    grid,
    start,
    goal,
    start_time,
    reservations,
    agent_id,
    max_horizon=200,
):
    """Shortest space-time path avoiding `reservations`. Wait is allowed.

    Returns Path or None.
    """
    if not grid.is_free(start) or not grid.is_free(goal):
        return None
    if not reservations.is_vertex_free(start, start_time, agent_id):
        return None

    counter = itertools.count()
    max_time = start_time + max_horizon

    open_heap = []
    start_key = (start, start_time)
    heapq.heappush(
        open_heap, (grid.manhattan(start, goal), next(counter), start_key)
    )
    g_score = {start_key: 0}
    parent = {}
    closed = set()

    while open_heap:
        f, _, key = heapq.heappop(open_heap)
        if key in closed:
            continue
        closed.add(key)
        cell, t = key

        if cell == goal:
            return _reconstruct(parent, key, start_time)

        if t >= max_time:
            continue

        for nxt in grid.neighbors(cell):
            nt = t + 1
            if not reservations.is_vertex_free(nxt, nt, agent_id):
                continue
            if not reservations.is_edge_free(cell, nxt, t, agent_id):
                continue
            nkey = (nxt, nt)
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


def _reconstruct(parent, key, start_time):
    cells = []
    cur = key
    while cur is not None:
        cells.append(cur[0])
        cur = parent.get(cur)
    cells.reverse()
    return Path(start_time=start_time, cells=cells)
