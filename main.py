from agent import Agent
from astar import astar
from grid import manhattan

# Three agents with crossing paths (useful later for multi-agent conflicts).
# 0: horizontal strip through the middle
# 1: vertical strip through the middle
# 2: diagonal corner-to-corner
agents = [
    Agent((2, 10), (17, 10)),   # straight (horizontal)
    Agent((10, 2), (10, 17)),   # vertical
    Agent((2, 2), (17, 17)),    # diagonal
]

for a in agents:
    path = astar(a.start_xy, a.goal_xy)
    assert path is not None, "no path for %s -> %s" % (a.start_xy, a.goal_xy)
    assert path[0] == a.start_xy
    assert path[-1] == a.goal_xy
    # optimal length = manhattan (no obstacles)
    need = abs(a.goal_xy[0] - a.start_xy[0]) + abs(a.goal_xy[1] - a.start_xy[1])
    assert len(path) - 1 == need, "path len %s, expected %s" % (len(path) - 1, need)

    # consecutive cells must be adjacent (manhattan distance 1)
    for i in range(len(path) - 1):
        d = manhattan(path[i], path[i + 1])
        assert d == 1, "path step %s -> %s has dist %s, expected 1" % (
            path[i], path[i + 1], d
        )

    print("agent", a.start_xy, "->", a.goal_xy)
    print("  steps", len(path) - 1, "path", path)

print("paths checked and are valid: goes from start to finish in optimal path length")

# TODO: check for conflicts between paths (shared cells)
