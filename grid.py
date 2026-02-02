# Discrete 2D grid helpers for multi-agent pathfinding.

WIDTH = 20
HEIGHT = 20

# blocked cells as (x, y)
obstacles = set()


def in_bounds(cell):
    x, y = cell
    return 0 <= x < WIDTH and 0 <= y < HEIGHT


def is_free(cell):
    return in_bounds(cell) and cell not in obstacles


def neighbors(cell):
    """4-connected moves plus wait (0, 0)."""
    x, y = cell
    result = []
    for dx, dy in [(1, 0), (-1, 0), (0, 1), (0, -1), (0, 0)]:
        n = (x + dx, y + dy)
        if is_free(n):
            result.append(n)
    return result


def manhattan(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])
