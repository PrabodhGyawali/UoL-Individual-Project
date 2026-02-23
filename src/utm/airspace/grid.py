# Discrete 2D grid for multi-agent pathfinding.


class Grid:
    def __init__(self, width, height, obstacles=None):
        self.width = width
        self.height = height
        self.obstacles = set(obstacles or [])

    def in_bounds(self, cell):
        x, y = cell
        return 0 <= x < self.width and 0 <= y < self.height

    def is_obstacle(self, cell):
        return cell in self.obstacles

    def is_free(self, cell):
        return self.in_bounds(cell) and not self.is_obstacle(cell)

    def neighbors(self, cell):
        """4-connected moves plus wait (0, 0). Skips out-of-bounds and obstacles."""
        x, y = cell
        result = []
        for dx, dy in [(1, 0), (-1, 0), (0, 1), (0, -1), (0, 0)]:
            n = (x + dx, y + dy)
            if not self.in_bounds(n):
                continue
            if self.is_obstacle(n):
                continue
            result.append(n)
        return result

    @staticmethod
    def manhattan(a, b):
        return abs(a[0] - b[0]) + abs(a[1] - b[1])
