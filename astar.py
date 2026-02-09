# Classic A* using Manhattan distance.
# Returns a list of (x, y) cells from start to goal, or None

import heapq

from grid import is_free, manhattan, neighbors


def astar(start, goal):
    if not is_free(start) or not is_free(goal):
        return None

    # open: (f, g, cell)
    open_heap = []
    heapq.heappush(open_heap, (manhattan(start, goal), 0, start))
    came_from = {}
    g_score = {start: 0}
    closed = set()

    while open_heap:
        f, g, cell = heapq.heappop(open_heap)
        if cell in closed:
            continue
        if cell == goal:
            return _reconstruct(came_from, cell)

        closed.add(cell)
        for nxt in neighbors(cell):
            if nxt in closed:
                continue

            if nxt == cell:
                continue
            tentative_g = g + 1
            if tentative_g >= g_score.get(nxt, 1e18):
                continue
            came_from[nxt] = cell
            g_score[nxt] = tentative_g
            heapq.heappush(open_heap, (tentative_g + manhattan(nxt, goal), tentative_g, nxt))

    return None


def _reconstruct(came_from, cell):
    path = [cell]
    while cell in came_from:
        cell = came_from[cell]
        path.append(cell)
    path.reverse()
    return path
