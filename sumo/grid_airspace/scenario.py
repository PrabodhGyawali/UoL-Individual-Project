# 2D airspace grid for free-space SUMO / TraCI

CELL_SIZE = 20.0
GRID_WIDTH = 20
GRID_HEIGHT = 20

AIRSPACE_X_MAX = GRID_WIDTH * CELL_SIZE
AIRSPACE_Y_MAX = GRID_HEIGHT * CELL_SIZE

STEP_LENGTH = 1.0

COLORS = [
    (0, 100, 255, 255),
    (255, 80, 0, 255),
    (0, 180, 80, 255),
    (200, 0, 200, 255),
    (255, 200, 0, 255),
]


def cell_to_xy(i, j):
    return (i + 0.5) * CELL_SIZE, (j + 0.5) * CELL_SIZE


def default_agents():
    trips = [
        (1, 1, 18, 18),
        (18, 1, 1, 18),
        (1, 10, 18, 10),
        (10, 1, 10, 18),
        (5, 5, 14, 14),
    ]
    agents = []
    for n, (si, sj, gi, gj) in enumerate(trips):
        agents.append({
            "id": "uav_%d" % n,
            "start": (si, sj),
            "goal": (gi, gj),
            "start_xy": cell_to_xy(si, sj),
            "goal_xy": cell_to_xy(gi, gj),
            "color": COLORS[n],
        })
    return agents
