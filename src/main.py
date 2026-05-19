import random

from utm.airspace.grid import Grid
from utm.simulation.demand import DemandGenerator
from utm.simulation.engine import SimulationEngine
from utm.solvers.cbs import CBSSolver

seed = 0
max_ticks = 30
spawn_chance = 1
max_spawn_per_tick = 10
max_wait_ticks = 5
sim_grid = Grid(width=7, height=7, layers=1)
solver = CBSSolver()
demand = DemandGenerator(
    grid=sim_grid,
    rng=random.Random(seed),
    spawn_chance=spawn_chance,
    max_spawn_per_tick=max_spawn_per_tick,
)
engine = SimulationEngine(
    grid=sim_grid,
    solver=solver,
    demand=demand,
    max_wait_ticks=max_wait_ticks,
)

print("=== sim start ===")
print(
    f"grid={sim_grid.width}x{sim_grid.height}x{sim_grid.layers} "
    f"max_ticks={max_ticks} spawn_chance={spawn_chance} "
    f"max_spawn_per_tick={max_spawn_per_tick} max_wait={max_wait_ticks} "
    f"seed={seed} solver={solver.name}"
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
    print(
        f"free_cells={free_n} occupied={len(occupied)} "
        f"pending={len(engine.pending)}"
    )

    result = engine.tick()

    if not result.demands:
        print("DEMAND  (none this tick)")
    for fp in result.demands:
        print(
            f"DEMAND  {fp.agent_id}  {fp.origin} -> {fp.destination} "
            f"dep={fp.requested_departure}"
        )

    batch = len(result.authorized) + len(result.deferred) + len(result.rejected)
    if batch:
        print(
            f"PLAN    tried={batch} "
            f"reservations vertex={len(engine.reservations.vertex)} "
            f"edge={len(engine.reservations.edge)}"
        )
        for aid, planned in result.authorized:
            print(
                f"AUTH    {aid}  start={planned.cells[0]} "
                f"goal={planned.cells[-1]} len={len(planned.cells) - 1} "
                f"path_t=[{planned.start_time}..{planned.end_time}]"
            )
        for fp in result.deferred:
            print(
                f"DEFER   {fp.agent_id}  delay={fp.delay} "
                f"next_dep={fp.requested_departure}"
            )
        for fp in result.rejected:
            print(
                f"REJECT  {fp.agent_id}  delay={fp.delay} "
                f"(max_wait={max_wait_ticks})"
            )
        print(
            f"PLAN    authorized={len(result.authorized)} "
            f"deferred={len(result.deferred)} rejected={len(result.rejected)} "
            f"pending_left={len(engine.pending)}"
        )
    else:
        print("PLAN    (nothing ready)")

    print("STEP")
    for aid, prev_cell, new_cell, prev_idx, new_idx in result.moves:
        print(
            f"  MOVE  {aid}  {prev_cell} -> {new_cell}  "
            f"path_index {prev_idx} -> {new_idx}"
        )
    for aid in result.completed:
        ag = engine.agents[aid]
        p = ag.flight_plan.path if ag.flight_plan else None
        delay = ag.flight_plan.delay if ag.flight_plan else 0
        plen = len(p.cells) if p else 0
        print(
            f"  DONE  {aid}  cell={ag.current_cell} path_index={ag.path_index} "
            f"path_len={plen} delay={delay}"
        )

    active = engine.active_agents()
    done = engine.finished_agents()
    active_ids = [a.agent_id for a in active]
    print(
        f"SUMMARY t={t} active={len(active_ids)} done={len(done)} "
        f"rejected={len(engine.rejected)} pending={len(engine.pending)} "
        f"submitted={engine.submitted_count}"
    )
    for ag in active:
        p = ag.flight_plan.path if ag.flight_plan else None
        end = p.cells[-1] if p else None
        print(
            f"  LIVE  {ag.agent_id}  cell={ag.current_cell} "
            f"path_index={ag.path_index} dest={end}"
        )

print("\n=== sim end ===")
s = engine.summary()
print(
    f"solver={s.solver} duration={s.duration} submitted={s.submitted} "
    f"completed={s.completed} rejected={s.rejected} pending={s.pending} "
    f"active={s.active} rej_rate={s.rejection_rate:.2%} "
    f"mean_delay={s.mean_delay:.2f} mean_path_len={s.mean_path_length:.2f}"
)
for aid, ag in engine.agents.items():
    status = ag.flight_plan.status.name if ag.flight_plan else "?"
    delay = ag.flight_plan.delay if ag.flight_plan else 0
    print(
        f"  {aid}  finished={ag.finished} status={status} delay={delay} "
        f"cell={ag.current_cell} path_index={ag.path_index}"
    )
for fp in engine.rejected:
    print(
        f"  REJECTED {fp.agent_id} delay={fp.delay} "
        f"{fp.origin} -> {fp.destination}"
    )

print("ok")
