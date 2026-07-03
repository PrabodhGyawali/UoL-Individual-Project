from utm.airspace.grid import Grid
from utm.solvers.base import AgentRequest, ReservationTable
from utm.solvers.prioritized import PrioritizedSolver

from conftest import paths_conflict_free


def test_prioritized_avoids_conflict_at_shared_intersection():
    grid = Grid(width=3, height=3, layers=1)
    requests = [
        AgentRequest(agent_id="a", start=(0, 1, 0), goal=(2, 1, 0), start_time=0, priority=1),
        AgentRequest(agent_id="b", start=(1, 0, 0), goal=(1, 2, 0), start_time=0, priority=0),
    ]
    result = PrioritizedSolver().plan(grid, requests, ReservationTable())
    assert set(result) == {"a", "b"}
    assert paths_conflict_free(result)


def test_higher_priority_agent_is_not_delayed():
    grid = Grid(width=3, height=3, layers=1)
    requests = [
        AgentRequest(agent_id="a", start=(0, 1, 0), goal=(2, 1, 0), start_time=0, priority=1),
        AgentRequest(agent_id="b", start=(1, 0, 0), goal=(1, 2, 0), start_time=0, priority=0),
    ]
    result = PrioritizedSolver().plan(grid, requests, ReservationTable())
    # The higher-priority agent ("a") plans first against an empty table, so it
    # should get its unobstructed shortest path.
    assert len(result["a"]) == 3


def test_respects_existing_reservations_from_other_traffic():
    grid = Grid(width=3, height=1, layers=1)
    reservations = ReservationTable()
    reservations.vertex[((1, 0, 0), 1)] = "already-active-agent"
    requests = [AgentRequest(agent_id="a", start=(0, 0, 0), goal=(2, 0, 0), start_time=0)]
    result = PrioritizedSolver().plan(grid, requests, reservations)
    assert result["a"].cell_at(1) == (0, 0, 0)
