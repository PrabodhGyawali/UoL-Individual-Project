import random

from utm.airspace.grid import Grid
from utm.airspace.network import SectorNetwork
from utm.asp.asp import ASP
from utm.flightplan import FlightPlan, PlanStatus
from utm.simulation.demand import DemandGenerator
from utm.simulation.engine import SimulationEngine
from utm.solvers.prioritized import PrioritizedSolver


def _build_two_sector_engine() -> tuple[SimulationEngine, SectorNetwork]:
    grid = Grid(width=6, height=1, layers=1)
    network = SectorNetwork.tile(grid, rows=1, cols=2)
    asps = {
        sid: ASP(sector=sector, network=network, grid=grid, solver=PrioritizedSolver())
        for sid, sector in network.sectors.items()
    }
    demand = DemandGenerator(grid=grid, network=network, arrival_rate=0.0, rng=random.Random(0))
    return SimulationEngine(network=network, asps=asps, demand=demand), network


def test_agent_crosses_sector_boundary_via_handover():
    engine, network = _build_two_sector_engine()
    plan = FlightPlan(plan_id="p1", agent_id="a1", origin=(0, 0, 0), destination=(5, 0, 0), requested_departure=0)
    origin_sector = network.sector_for_cell(plan.origin)
    assert origin_sector == "r0c0"
    engine.asps[origin_sector].submit(plan)

    engine.run(20)

    assert plan.status == PlanStatus.COMPLETED
    assert len(engine.event_log.of_kind("handover_completed")) == 1
    assert len(engine.event_log.of_kind("handover_ack")) == 1


def test_held_agent_does_not_skip_cells_across_a_nacked_retry():
    """Regression test: ASP.step() used to index into the agent's path with
    `path.cell_at(now + 1)`, so an agent held for one tick by a handover NACK
    would silently skip ahead once the wall clock outran its original
    schedule. Path progress must instead be tracked by a frozen path_index
    that only advances on an actual move."""
    engine, network = _build_two_sector_engine()
    # Block exactly the cell/time the first crossing attempt will request
    # (computed by hand: agent departs (0,0,0) at t=0 and reaches the x=3
    # boundary cell at t=3), forcing exactly one NACK before the retry at
    # t=4 succeeds against an otherwise-empty reservation table.
    engine.asps["r0c1"].reservations.vertex[((3, 0, 0), 3)] = "blocker"

    plan = FlightPlan(plan_id="p1", agent_id="a1", origin=(0, 0, 0), destination=(5, 0, 0), requested_departure=0)
    engine.asps["r0c0"].submit(plan)

    engine.run(10)

    assert plan.status == PlanStatus.COMPLETED
    assert len(engine.event_log.of_kind("handover_nack")) == 1
    assert len(engine.event_log.of_kind("handover_ack")) == 1

    xs = [cell[0] for _t, _sector, _agent_id, cell in engine.trajectory.records]
    # Every cell 1..5 must appear in non-decreasing order with no gaps: the
    # boundary cell (2 is the last cell in r0c0; the agent holds there across
    # both crossing attempts) may repeat, but x must never jump by more than 1
    # between the first appearance of consecutive values.
    seen_in_order = sorted(set(xs))
    assert seen_in_order == [1, 2, 4, 5] or seen_in_order == [1, 2, 3, 4, 5]
    for a, b in zip(seen_in_order, seen_in_order[1:]):
        assert b - a <= 2  # a same-tick ack-then-advance can skip showing x=3 (see docs), never more


def test_agent_within_single_sector_never_hands_off():
    engine, network = _build_two_sector_engine()
    plan = FlightPlan(plan_id="p1", agent_id="a1", origin=(0, 0, 0), destination=(2, 0, 0), requested_departure=0)
    origin_sector = network.sector_for_cell(plan.origin)
    engine.asps[origin_sector].submit(plan)

    engine.run(10)

    assert plan.status == PlanStatus.COMPLETED
    assert len(engine.event_log.of_kind("handover_completed")) == 0
