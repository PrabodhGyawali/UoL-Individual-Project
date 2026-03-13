from utm.airspace.grid import Grid


def test_neighbors_basic():
    grid = Grid(width=3, height=3, layers=1)
    neighbors = set(grid.neighbors((1, 1, 0), allow_vertical=False))
    assert neighbors == {(0, 1, 0), (2, 1, 0), (1, 0, 0), (1, 2, 0), (1, 1, 0)}


def test_no_fly_blocks_neighbor():
    grid = Grid(width=3, height=1, layers=1, no_fly={(1, 0, 0)})
    neighbors = grid.neighbors((0, 0, 0), allow_vertical=False)
    assert (1, 0, 0) not in neighbors


def test_altitude_layer_transition():
    grid = Grid(width=1, height=1, layers=2)
    neighbors = grid.neighbors((0, 0, 0), allow_vertical=True)
    assert (0, 0, 1) in neighbors


def test_vertical_moves_excluded_when_disallowed():
    grid = Grid(width=1, height=1, layers=2)
    neighbors = grid.neighbors((0, 0, 0), allow_vertical=False)
    assert (0, 0, 1) not in neighbors


def test_bounds_and_free_checks():
    grid = Grid(width=2, height=2, layers=1)
    assert not grid.in_bounds((2, 0, 0))
    assert not grid.is_free((-1, 0, 0))
    assert grid.is_free((0, 0, 0))
