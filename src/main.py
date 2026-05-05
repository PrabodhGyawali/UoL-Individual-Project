from utm.agent import Agent
from utm.airspace.grid import Grid
from utm.flightplan import FlightPlan, Path, PlanStatus
from utm.solvers.base import ReservationTable
from utm.solvers.spacetime_astar import space_time_astar

path = Path(start_time=2, cells=[(0, 0, 0), (1, 0, 0), (2, 0, 0)])
assert path.cell_at(2) == (0, 0, 0)
assert path.cell_at(4) == (2, 0, 0)
assert path.cell_at(5) is None
assert path.end_time == 4
assert len(path) == 3

fp = FlightPlan(
    plan_id="p1",
    agent_id="a0",
    origin=(0, 0, 0),
    destination=(2, 0, 0),
)
assert fp.status is PlanStatus.SUBMITTED
assert fp.path is None
fp.path = Path(start_time=0, cells=[(0, 0, 0), (1, 0, 0), (2, 0, 0)])
fp.status = PlanStatus.AUTHORIZED
assert fp.path.cells[-1] == fp.destination

fp_active = FlightPlan(
    plan_id="p1",
    agent_id="a0",
    origin=(0, 0, 0),
    destination=(1, 0, 0),
    path=Path(start_time=0, cells=[(0, 0, 0), (1, 0, 0)]),
    status=PlanStatus.ACTIVE,
)
agent = Agent(agent_id="a0", current_cell=(0, 0, 0), flight_plan=fp_active, path_index=0)
agent.advance_to((1, 0, 0), path_index=1)
assert agent.current_cell == (1, 0, 0)
assert agent.path_index == 1
assert agent.flight_plan is fp_active

grid = Grid(width=3, height=1, layers=1)
blocked_path = space_time_astar(
    grid,
    (0, 0, 0),
    (2, 0, 0),
    0,
    ReservationTable(),
    "a",
    blocked_vertices=frozenset({((1, 0, 0), 1)}),
)
assert blocked_path is not None
assert blocked_path.cell_at(1) == (0, 0, 0)
assert (1, 0, 0) in blocked_path.cells

print("ok")
