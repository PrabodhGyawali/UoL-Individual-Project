import random

from utm.agent import Agent
from utm.airspace.grid import Grid
from utm.flightplan import FlightPlan, Path, PlanStatus
from utm.simulation.demand import DemandGenerator
from utm.simulation.engine import SimulationEngine
from utm.solvers.base import ReservationTable
from utm.solvers.prioritized import PrioritizedSolver
from utm.solvers.cbs import CBSSolver
from utm.solvers.spacetime_astar import space_time_astar

seed = 0
max_ticks = 30
spawn_chance = 0.5
max_spawn_per_tick = 2
sim_grid = Grid(width=10, height=10, layers=1)
solver = CBSSolver()
demand = DemandGenerator(
    grid=sim_grid,
    rng=random.Random(seed),
    spawn_chance=spawn_chance,
    max_spawn_per_tick=max_spawn_per_tick,
)
engine = SimulationEngine(grid=sim_grid, solver=solver, demand=demand)

print("=== sim start ===")
print(
    f"grid={sim_grid.width}x{sim_grid.height}x{sim_grid.layers} "
    f"max_ticks={max_ticks} spawn_chance={spawn_chance} "
    f"max_spawn_per_tick={max_spawn_per_tick} seed={seed} solver={solver.name}"
)

for _ in range(max_ticks):
    t = engine.time
    occupied = {
        a.current_cell
        for a in engine.agents.values()
        if not a.finished and a.flight_plan is not None
    }
    free_n = sum(
        1
        for x in range(sim_grid.width)
        for y in range(sim_grid.height)
        for z in range(sim_grid.layers)
        if sim_grid.is_free((x, y, z)) and (x, y, z) not in occupied
    )
    print(f"\n--- tick t={t} ---")
    print(f"free_cells={free_n} occupied_starts={len(occupied)}")

    result = engine.tick()

    if not result.demands:
        print("DEMAND  (none this tick)")
    for fp in result.demands:
        print(f"DEMAND  {fp.agent_id}  {fp.origin} -> {fp.destination}")

    if result.demands:
        print(
            f"PLAN    batch size={len(result.demands)} against reservations "
            f"vertex={len(engine.reservations.vertex)} edge={len(engine.reservations.edge)}"
        )
        for aid, planned in result.authorized:
            print(
                f"AUTH    {aid}  start={planned.cells[0]} "
                f"goal={planned.cells[-1]} len={len(planned.cells) - 1} "
                f"path_t=[{planned.start_time}..{planned.end_time}] "
                f"cells={planned.cells}"
            )
        for fp in result.rejected:
            print(
                f"REJECT  {fp.agent_id}  {fp.origin} -> {fp.destination} "
                f"(no path at t={t})"
            )
        print(
            f"PLAN    authorized={len(result.authorized)} "
            f"rejected={len(result.rejected)}"
        )
    else:
        print("PLAN    (no pending)")

    print("STEP")
    for aid, prev_cell, new_cell, prev_idx, new_idx in result.moves:
        print(
            f"  MOVE  {aid}  {prev_cell} -> {new_cell}  "
            f"path_index {prev_idx} -> {new_idx}"
        )
    for aid in result.completed:
        ag = engine.agents[aid]
        p = ag.flight_plan.path if ag.flight_plan else None
        plen = len(p.cells) if p else 0
        print(
            f"  DONE  {aid}  cell={ag.current_cell} path_index={ag.path_index} "
            f"path_len={plen}"
        )

    active = engine.active_agents()
    done = engine.finished_agents()
    active_ids = [a.agent_id for a in active]
    print(
        f"SUMMARY t={t} active={len(active_ids)} {active_ids} "
        f"done={len(done)} total={len(engine.agents)} "
        f"reservations vertex={len(engine.reservations.vertex)} "
        f"edge={len(engine.reservations.edge)}"
    )
    for ag in active:
        p = ag.flight_plan.path if ag.flight_plan else None
        end = p.cells[-1] if p else None
        print(
            f"  LIVE  {ag.agent_id}  cell={ag.current_cell} "
            f"path_index={ag.path_index} dest={end}"
        )

print("\n=== sim end ===")
print(f"agents_total={len(engine.agents)} time={engine.time}")
for aid, ag in engine.agents.items():
    status = ag.flight_plan.status.name if ag.flight_plan else "?"
    print(
        f"  {aid}  finished={ag.finished} status={status} "
        f"cell={ag.current_cell} path_index={ag.path_index}"
    )

assert any(a.finished for a in engine.agents.values()) or len(engine.agents) == 0
print("ok")
