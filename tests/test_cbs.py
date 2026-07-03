from utm.airspace.grid import Grid
from utm.solvers.base import AgentRequest, ReservationTable
from utm.solvers.cbs import CBSSolver

from conftest import paths_conflict_free


def test_cbs_resolves_vertex_conflict_at_intersection():
    grid = Grid(width=3, height=3, layers=1)
    requests = [
        AgentRequest(agent_id="a", start=(0, 1, 0), goal=(2, 1, 0), start_time=0),
        AgentRequest(agent_id="b", start=(1, 0, 0), goal=(1, 2, 0), start_time=0),
    ]
    result = CBSSolver().plan(grid, requests, ReservationTable())
    assert set(result) == {"a", "b"}
    assert paths_conflict_free(result)


def test_cbs_resolves_head_on_edge_conflict():
    # A 1-wide, 1D corridor cannot resolve this: two agents whose start/goal
    # pairs require them to reverse relative order can never do so on a path
    # graph (no vertex has degree > 2 to step aside into), regardless of the
    # algorithm - this is a topological fact, not a solver limitation. A 2x2
    # grid has a cycle, so the "long way round" resolves a direct swap.
    grid = Grid(width=2, height=2, layers=1)
    requests = [
        AgentRequest(agent_id="a", start=(0, 0, 0), goal=(1, 0, 0), start_time=0),
        AgentRequest(agent_id="b", start=(1, 0, 0), goal=(0, 0, 0), start_time=0),
    ]
    result = CBSSolver().plan(grid, requests, ReservationTable())
    assert set(result) == {"a", "b"}
    assert paths_conflict_free(result)


def test_cbs_respects_external_reservations():
    grid = Grid(width=3, height=1, layers=1)
    reservations = ReservationTable()
    reservations.vertex[((1, 0, 0), 1)] = "already-active-agent"
    requests = [AgentRequest(agent_id="a", start=(0, 0, 0), goal=(2, 0, 0), start_time=0)]
    result = CBSSolver().plan(grid, requests, reservations)
    assert result["a"].cell_at(1) == (0, 0, 0)
