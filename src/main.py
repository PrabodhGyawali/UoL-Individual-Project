import random

from utm.agent import Agent
from utm.airspace.grid import Grid
from utm.flightplan import FlightPlan, Path, PlanStatus
from utm.solvers.base import AgentRequest, ReservationTable
from utm.solvers.prioritized import PrioritizedSolver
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

rng = random.Random(0)
sim_grid = Grid(width=10, height=10, layers=1)
solver = PrioritizedSolver()
reservations = ReservationTable()
agents: dict[str, Agent] = {}
pending: list[FlightPlan] = []
next_agent_i = 0
t = 0
max_ticks = 30
spawn_chance = 0.5
max_spawn_per_tick = 2

print("=== sim start ===")
print(
    f"grid={sim_grid.width}x{sim_grid.height}x{sim_grid.layers} "
    f"max_ticks={max_ticks} spawn_chance={spawn_chance} "
    f"max_spawn_per_tick={max_spawn_per_tick} seed=0 solver={solver.name}"
)

while t < max_ticks:
    print(f"\n--- tick t={t} ---")
    occupied = {
        a.current_cell
        for a in agents.values()
        if not a.finished and a.flight_plan is not None
    }
    free = [
        (x, y, z)
        for x in range(sim_grid.width)
        for y in range(sim_grid.height)
        for z in range(sim_grid.layers)
        if sim_grid.is_free((x, y, z)) and (x, y, z) not in occupied
    ]
    print(f"free_cells={len(free)} occupied_starts={len(occupied)}")

    spawned = 0
    while (
        spawned < max_spawn_per_tick
        and len(free) >= 2
        and rng.random() < spawn_chance
    ):
        start = rng.choice(free)
        goals = [c for c in free if c != start]
        if not goals:
            break
        goal = rng.choice(goals)
        free = [c for c in free if c != start]
        aid = f"a{next_agent_i}"
        next_agent_i += 1
        pending.append(
            FlightPlan(
                plan_id=f"fp-{aid}",
                agent_id=aid,
                origin=start,
                destination=goal,
                status=PlanStatus.SUBMITTED,
            )
        )
        print(f"DEMAND  {aid}  {start} -> {goal}")
        spawned += 1
    if spawned == 0:
        print("DEMAND  (none this tick)")

    if pending:
        print(f"PLAN    batch size={len(pending)} against reservations "
              f"vertex={len(reservations.vertex)} edge={len(reservations.edge)}")
        requests = [
            AgentRequest(
                agent_id=fp.agent_id,
                start=fp.origin,
                goal=fp.destination,
                start_time=t,
            )
            for fp in pending
        ]
        paths = solver.plan(sim_grid, requests, reservations)
        authorized = 0
        rejected = 0
        for fp in pending:
            planned = paths.get(fp.agent_id)
            if planned is None:
                print(
                    f"REJECT  {fp.agent_id}  {fp.origin} -> {fp.destination} "
                    f"(no path at t={t})"
                )
                rejected += 1
                continue
            fp.path = planned
            fp.status = PlanStatus.ACTIVE
            reservations.add_path(fp.agent_id, planned)
            agents[fp.agent_id] = Agent(
                agent_id=fp.agent_id,
                current_cell=planned.cells[0],
                flight_plan=fp,
                path_index=0,
            )
            authorized += 1
            print(
                f"AUTH    {fp.agent_id}  start={planned.cells[0]} "
                f"goal={planned.cells[-1]} len={len(planned.cells) - 1} "
                f"path_t=[{planned.start_time}..{planned.end_time}] "
                f"cells={planned.cells}"
            )
        print(f"PLAN    authorized={authorized} rejected={rejected}")
        pending.clear()
    else:
        print("PLAN    (no pending)")

    print("STEP")
    for aid, ag in list(agents.items()):
        if ag.finished or ag.flight_plan is None or ag.flight_plan.path is None:
            continue
        p = ag.flight_plan.path
        prev_cell = ag.current_cell
        prev_idx = ag.path_index
        next_index = ag.path_index + 1
        if next_index >= len(p.cells):
            ag.finished = True
            ag.flight_plan.status = PlanStatus.COMPLETED
            reservations.remove_path(aid, p)
            print(
                f"  DONE  {aid}  cell={prev_cell} path_index={prev_idx} "
                f"path_len={len(p.cells)}"
            )
            continue
        ag.advance_to(p.cells[next_index], next_index)
        print(
            f"  MOVE  {aid}  {prev_cell} -> {ag.current_cell}  "
            f"path_index {prev_idx} -> {ag.path_index}"
        )

    active_ids = [a.agent_id for a in agents.values() if not a.finished]
    done_ids = [a.agent_id for a in agents.values() if a.finished]
    print(
        f"SUMMARY t={t} active={len(active_ids)} {active_ids} "
        f"done={len(done_ids)} total={len(agents)} "
        f"reservations vertex={len(reservations.vertex)} edge={len(reservations.edge)}"
    )
    for aid in active_ids:
        ag = agents[aid]
        p = ag.flight_plan.path if ag.flight_plan else None
        end = p.cells[-1] if p else None
        print(
            f"  LIVE  {aid}  cell={ag.current_cell} path_index={ag.path_index} "
            f"dest={end}"
        )
    t += 1

print("\n=== sim end ===")
print(f"agents_total={len(agents)}")
for aid, ag in agents.items():
    status = ag.flight_plan.status.name if ag.flight_plan else "?"
    print(
        f"  {aid}  finished={ag.finished} status={status} "
        f"cell={ag.current_cell} path_index={ag.path_index}"
    )

assert any(a.finished for a in agents.values()) or len(agents) == 0
print("ok")
