from utm.airspace.grid import Grid
from utm.solvers.base import ReservationTable
from utm.solvers.spacetime_astar import space_time_astar


def test_simple_straight_path():
    grid = Grid(width=5, height=1, layers=1)
    path = space_time_astar(grid, (0, 0, 0), (4, 0, 0), 0, ReservationTable(), "a")
    assert path is not None
    assert path.cells[0] == (0, 0, 0)
    assert path.cells[-1] == (4, 0, 0)
    assert len(path) == 5


def test_waits_out_a_reservation():
    grid = Grid(width=3, height=1, layers=1)
    reservations = ReservationTable()
    reservations.vertex[((1, 0, 0), 1)] = "blocker"
    path = space_time_astar(grid, (0, 0, 0), (2, 0, 0), 0, reservations, "a")
    assert path is not None
    assert path.cell_at(1) == (0, 0, 0)  # waited instead of colliding at t=1
    assert (1, 0, 0) in path.cells


def test_unreachable_goal_returns_none():
    grid = Grid(width=3, height=1, layers=1, no_fly={(1, 0, 0)})
    path = space_time_astar(
        grid, (0, 0, 0), (2, 0, 0), 0, ReservationTable(), "a", max_horizon=10
    )
    assert path is None


def test_start_equals_goal():
    grid = Grid(width=3, height=1, layers=1)
    path = space_time_astar(grid, (1, 0, 0), (1, 0, 0), 5, ReservationTable(), "a")
    assert path is not None
    assert path.cells == [(1, 0, 0)]
    assert path.start_time == 5


def test_blocked_vertex_forces_wait():
    grid = Grid(width=3, height=1, layers=1)
    path = space_time_astar(
        grid,
        (0, 0, 0),
        (2, 0, 0),
        0,
        ReservationTable(),
        "a",
        blocked_vertices=frozenset({((1, 0, 0), 1)}),
    )
    assert path is not None
    assert path.cell_at(1) == (0, 0, 0)
    assert (1, 0, 0) in path.cells
