import random
from statistics import mean

from utm.airspace.grid import Grid
from utm.airspace.network import SectorNetwork
from utm.simulation.demand import DemandGenerator


def _manhattan(a, b) -> int:
    return abs(a[0] - b[0]) + abs(a[1] - b[1]) + abs(a[2] - b[2])


def test_poisson_arrival_rate_matches_expectation():
    grid = Grid(width=4, height=4, layers=1)
    network = SectorNetwork.tile(grid, rows=1, cols=1)
    gen = DemandGenerator(grid=grid, network=network, arrival_rate=2.0, rng=random.Random(1))

    counts = [len(gen.generate(t)) for t in range(3000)]

    assert abs(mean(counts) - 2.0) < 0.2


def test_zero_arrival_rate_generates_nothing():
    grid = Grid(width=4, height=4, layers=1)
    network = SectorNetwork.tile(grid, rows=1, cols=1)
    gen = DemandGenerator(grid=grid, network=network, arrival_rate=0.0, rng=random.Random(1))

    for t in range(20):
        assert gen.generate(t) == []


def test_generated_plans_stay_within_bounds():
    grid = Grid(width=4, height=4, layers=2)
    network = SectorNetwork.tile(grid, rows=2, cols=2)
    gen = DemandGenerator(grid=grid, network=network, arrival_rate=1.5, rng=random.Random(2))

    for t in range(50):
        for plan in gen.generate(t):
            assert grid.is_free(plan.origin)
            assert grid.is_free(plan.destination)
            assert plan.origin != plan.destination


def test_destination_respects_distance_band():
    grid = Grid(width=12, height=12, layers=1)
    network = SectorNetwork.tile(grid, rows=1, cols=2)
    gen = DemandGenerator(
        grid=grid, network=network, arrival_rate=3.0, rng=random.Random(3),
        min_distance=5, max_distance=10,
    )

    checked = 0
    for t in range(200):
        for plan in gen.generate(t):
            distance = _manhattan(plan.origin, plan.destination)
            assert 5 <= distance <= 10
            checked += 1
    assert checked > 0


def test_zero_min_distance_and_no_max_matches_default_behaviour():
    grid = Grid(width=6, height=6, layers=1)
    network = SectorNetwork.tile(grid, rows=1, cols=1)
    gen = DemandGenerator(
        grid=grid, network=network, arrival_rate=2.0, rng=random.Random(4),
        min_distance=0, max_distance=None,
    )

    max_possible = grid.manhattan((0, 0, 0), (grid.width - 1, grid.height - 1, 0))
    seen_distances = set()
    for t in range(200):
        for plan in gen.generate(t):
            seen_distances.add(_manhattan(plan.origin, plan.destination))
    assert max(seen_distances) > max_possible / 2
