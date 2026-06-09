import random

from utm.airspace.grid import Grid
from utm.airspace.network import SectorNetwork
from utm.asp.asp import ASP
from utm.flightplan import FlightPlan, PlanStatus
from utm.metrics.collector import summarize
from utm.simulation.demand import DemandGenerator
from utm.simulation.engine import SimulationEngine
from utm.simulation.events import EventLog
from utm.solvers.cbs import CBSSolver
from utm.solvers.prioritized import PrioritizedSolver

seed = 0
max_ticks = 30
arrival_rate = 0.4
max_wait_ticks = 5
sector_rows = 1
sector_cols = 2
sim_grid = Grid(width=8, height=6, layers=1)
network = SectorNetwork.tile(sim_grid, rows=sector_rows, cols=sector_cols)
solver_cls = CBSSolver
asps = {
    sid: ASP(
        sector=sector,
        network=network,
        grid=sim_grid,
        solver=solver_cls(),
        max_wait_ticks=max_wait_ticks,
    )
    for sid, sector in network.sectors.items()
}
demand = DemandGenerator(
    grid=sim_grid,
    network=network,
    arrival_rate=arrival_rate,
    rng=random.Random(seed),
)
engine = SimulationEngine(network=network, asps=asps, demand=demand)

print("=== sim start (SimulationEngine + ASP) ===")
print(
    f"grid={sim_grid.width}x{sim_grid.height}x{sim_grid.layers} "
    f"sectors={sector_rows}x{sector_cols} max_ticks={max_ticks} "
    f"arrival_rate={arrival_rate}/sector max_wait={max_wait_ticks} "
    f"seed={seed} solver={solver_cls().name}"
)
print(f"sector_ids={list(asps.keys())}")

for _ in range(max_ticks):
    t = engine.time
    active_before = {
        aid: (ag.current_cell, ag.path_index, ag.current_sector_id)
        for asp in engine.asps.values()
        for aid, ag in asp.agents.items()
    }
    engine.tick()
    new_submits = [
        e
        for e in engine.event_log.of_kind("plan_submitted")
        if e.time == t
    ]
    n_active = sum(len(a.agents) for a in engine.asps.values())
    n_pending = sum(len(a._pending_submissions) for a in engine.asps.values())
    n_completed = sum(len(a.completed) for a in engine.asps.values())
    n_rejected = sum(len(a.rejected) for a in engine.asps.values())

    print(f"\n--- tick t={t} ---")
    print(
        f"active={n_active} pending={n_pending} completed={n_completed} "
        f"rejected={n_rejected} submitted={len(engine.event_log.of_kind('plan_submitted'))}"
    )
    if not new_submits:
        print("DEMAND  (none this tick)")
    for e in new_submits:
        print(f"DEMAND  {e.agent_id}  sector={e.sector} plan={e.plan_id}")

    for e in engine.event_log.events:
        if e.time != t:
            continue
        if e.kind == "plan_authorized":
            print(f"AUTH    {e.agent_id}  sector={e.sector}")
        elif e.kind == "plan_rejected":
            print(f"REJECT  {e.agent_id}  sector={e.sector} reason={e.reason}")
        elif e.kind == "plan_completed":
            print(f"DONE    {e.agent_id}  sector={e.sector}")
        elif e.kind == "handover_ack":
            print(f"H-ACK   {e.agent_id}  sector={e.sector}")
        elif e.kind == "handover_nack":
            print(f"H-NACK  {e.agent_id}  sector={e.sector}")
        elif e.kind == "handover_completed":
            print(
                f"H-DONE  {e.agent_id}  from={e.sector} "
                f"to={e.detail.get('to_sector')}"
            )

    for asp in engine.asps.values():
        for aid, ag in asp.agents.items():
            prev = active_before.get(aid)
            if prev is None:
                print(
                    f"LIVE    {aid}  cell={ag.current_cell} "
                    f"path_index={ag.path_index} sector={ag.current_sector_id}"
                )
            elif prev[0] != ag.current_cell or prev[1] != ag.path_index:
                print(
                    f"MOVE    {aid}  {prev[0]} -> {ag.current_cell}  "
                    f"path_index {prev[1]} -> {ag.path_index} "
                    f"sector={ag.current_sector_id}"
                )
            else:
                print(
                    f"HOLD    {aid}  cell={ag.current_cell} "
                    f"path_index={ag.path_index} sector={ag.current_sector_id}"
                )

print("\n=== sim end ===")
summary = summarize(engine.asps, engine.event_log)
print(
    f"submitted={summary.submitted} completed={summary.completed} "
    f"rejected={summary.rejected} active={summary.active_at_end} "
    f"rej_rate={summary.rejection_rate:.2%} mean_delay={summary.mean_delay:.2f} "
    f"handovers={summary.total_handover_completions} "
    f"nacks={summary.total_handover_nacks} "
    f"solver_ms={summary.avg_solver_time_ms:.2f}"
)
print(f"trajectory_points={len(engine.trajectory.records)}")
print("ok")
