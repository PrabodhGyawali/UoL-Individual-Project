import random

from utm.airspace.grid import Grid
from utm.airspace.network import SectorNetwork
from utm.asp.asp import ASP
from utm.flightplan import FlightPlan, PlanStatus
from utm.simulation.demand import DemandGenerator
from utm.simulation.events import EventLog
from utm.solvers.cbs import CBSSolver
from utm.solvers.prioritized import PrioritizedSolver

grid1 = Grid(width=6, height=1, layers=1)
net1 = SectorNetwork.tile(grid1, rows=1, cols=1)
asp1 = ASP(
    sector=net1.sectors["r0c0"],
    network=net1,
    grid=grid1,
    solver=PrioritizedSolver(),
    max_wait_ticks=5,
)
log1 = EventLog()
plan1 = FlightPlan(
    plan_id="p1",
    agent_id="a1",
    origin=(0, 0, 0),
    destination=(5, 0, 0),
    requested_departure=0,
)
asp1.submit(plan1)
for t in range(12):
    asp1.process_inbox(t, log1)
    asp1.step(t, log1)
assert plan1.status == PlanStatus.COMPLETED
assert len(log1.of_kind("plan_authorized")) == 1
assert len(log1.of_kind("plan_completed")) == 1
assert len(asp1.completed) == 1
assert not asp1.agents

grid_r = Grid(width=6, height=1, layers=1)
net_r = SectorNetwork.tile(grid_r, rows=1, cols=1)
asp_r = ASP(
    sector=net_r.sectors["r0c0"],
    network=net_r,
    grid=grid_r,
    solver=PrioritizedSolver(),
    max_wait_ticks=2,
)
log_r = EventLog()
for tt in range(4):
    asp_r.reservations.vertex[((0, 0, 0), tt)] = "blocker"
plan_r = FlightPlan(
    plan_id="p1",
    agent_id="a1",
    origin=(0, 0, 0),
    destination=(5, 0, 0),
    requested_departure=0,
)
asp_r.submit(plan_r)
for t in range(6):
    asp_r.process_inbox(t, log_r)
    asp_r.step(t, log_r)
assert plan_r.status == PlanStatus.REJECTED
assert plan_r.delay > 2
assert len(log_r.of_kind("plan_rejected")) == 1

grid2 = Grid(width=6, height=1, layers=1)
net2 = SectorNetwork.tile(grid2, rows=1, cols=2)
asps_h = {
    sid: ASP(
        sector=sector,
        network=net2,
        grid=grid2,
        solver=PrioritizedSolver(),
        max_wait_ticks=10,
    )
    for sid, sector in net2.sectors.items()
}
log2 = EventLog()
plan2 = FlightPlan(
    plan_id="p1",
    agent_id="a1",
    origin=(0, 0, 0),
    destination=(5, 0, 0),
    requested_departure=0,
)
assert net2.sector_for_cell(plan2.origin) == "r0c0"
asps_h["r0c0"].submit(plan2)
for t in range(20):
    for asp in asps_h.values():
        for dest_id, reply in asp.process_inbox(t, log2):
            asps_h[dest_id].handle_handover_reply(reply, t, log2)
    outgoing = []
    for asp in asps_h.values():
        outgoing.extend(asp.step(t, log2))
    for req in outgoing:
        asps_h[req.to_sector].receive_handover(req)
assert plan2.status == PlanStatus.COMPLETED
assert len(log2.of_kind("handover_completed")) == 1
assert len(log2.of_kind("handover_ack")) == 1
assert sum(len(a.completed) for a in asps_h.values()) == 1

asps3 = {
    sid: ASP(
        sector=sector,
        network=net2,
        grid=grid2,
        solver=PrioritizedSolver(),
        max_wait_ticks=10,
    )
    for sid, sector in net2.sectors.items()
}
log3 = EventLog()
asps3["r0c1"].reservations.vertex[((3, 0, 0), 3)] = "blocker"
plan3 = FlightPlan(
    plan_id="p1",
    agent_id="a1",
    origin=(0, 0, 0),
    destination=(5, 0, 0),
    requested_departure=0,
)
asps3["r0c0"].submit(plan3)
for t in range(15):
    for asp in asps3.values():
        for dest_id, reply in asp.process_inbox(t, log3):
            asps3[dest_id].handle_handover_reply(reply, t, log3)
    outgoing = []
    for asp in asps3.values():
        outgoing.extend(asp.step(t, log3))
    for req in outgoing:
        asps3[req.to_sector].receive_handover(req)
assert plan3.status == PlanStatus.COMPLETED
assert len(log3.of_kind("handover_nack")) >= 1
assert len(log3.of_kind("handover_ack")) == 1

print("asp smoke ok")

seed = 0
max_ticks = 30
arrival_rate = 1.5
max_wait_ticks = 5
sector_rows = 1
sector_cols = 2
sim_grid = Grid(width=8, height=6, layers=1)
network = SectorNetwork.tile(sim_grid, rows=sector_rows, cols=sector_cols)
solver = CBSSolver()
asps = {
    sid: ASP(
        sector=sector,
        network=network,
        grid=sim_grid,
        solver=solver,
        max_wait_ticks=max_wait_ticks,
    )
    for sid, sector in network.sectors.items()
}
demand = DemandGenerator(
    grid=sim_grid,
    arrival_rate=arrival_rate,
    rng=random.Random(seed),
)
event_log = EventLog()
submitted = 0

print("=== sim start ===")
print(
    f"grid={sim_grid.width}x{sim_grid.height}x{sim_grid.layers} "
    f"sectors={sector_rows}x{sector_cols} max_ticks={max_ticks} "
    f"arrival_rate={arrival_rate} max_wait={max_wait_ticks} "
    f"seed={seed} solver={solver.name}"
)
print(f"sector_ids={list(asps.keys())}")

for t in range(max_ticks):
    new_plans = demand.generate(t)
    submitted += len(new_plans)
    for fp in new_plans:
        sid = network.sector_for_cell(fp.origin)
        assert sid is not None
        asps[sid].submit(fp)

    active_before = {
        aid: (ag.current_cell, ag.path_index, ag.current_sector_id)
        for asp in asps.values()
        for aid, ag in asp.agents.items()
    }

    for asp in asps.values():
        for dest_id, reply in asp.process_inbox(t, event_log):
            asps[dest_id].handle_handover_reply(reply, t, event_log)

    outgoing = []
    for asp in asps.values():
        outgoing.extend(asp.step(t, event_log))
    for req in outgoing:
        asps[req.to_sector].receive_handover(req)

    n_active = sum(len(a.agents) for a in asps.values())
    n_pending = sum(len(a._pending_submissions) for a in asps.values())
    n_rejected = sum(len(a.rejected) for a in asps.values())
    n_completed = sum(len(a.completed) for a in asps.values())
    n_vertex = sum(len(a.reservations.vertex) for a in asps.values())

    print(f"\n--- tick t={t} ---")
    print(
        f"active={n_active} pending={n_pending} completed={n_completed} "
        f"rejected={n_rejected} submitted={submitted} "
        f"reservations_vertex={n_vertex}"
    )

    if not new_plans:
        print("DEMAND  (none this tick)")
    for fp in new_plans:
        sid = network.sector_for_cell(fp.origin)
        print(
            f"DEMAND  {fp.agent_id}  {fp.origin} -> {fp.destination} "
            f"dep={fp.requested_departure} sector={sid}"
        )

    for e in event_log.events:
        if e.time != t:
            continue
        if e.kind == "plan_authorized":
            print(f"AUTH    {e.agent_id}  sector={e.sector} plan={e.plan_id}")
        elif e.kind == "plan_rejected":
            print(
                f"REJECT  {e.agent_id}  sector={e.sector} reason={e.reason}"
            )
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
        elif e.kind == "handover_nacked":
            print(f"H-HOLD  {e.agent_id}  sector={e.sector} reason={e.reason}")

    for req in outgoing:
        print(
            f"H-REQ   {req.agent_id}  {req.from_sector} -> {req.to_sector} "
            f"entry_t={req.entry_time} path_index={req.path_index}"
        )

    for asp in asps.values():
        for aid, ag in asp.agents.items():
            prev = active_before.get(aid)
            if prev is None:
                print(
                    f"LIVE    {aid}  cell={ag.current_cell} "
                    f"path_index={ag.path_index} sector={ag.current_sector_id} "
                    f"(new/handover-in)"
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
n_completed = sum(len(a.completed) for a in asps.values())
n_rejected = sum(len(a.rejected) for a in asps.values())
n_active = sum(len(a.agents) for a in asps.values())
n_pending = sum(len(a._pending_submissions) for a in asps.values())
resolved = n_completed + n_rejected
rej_rate = (n_rejected / resolved) if resolved else 0.0
print(
    f"submitted={submitted} completed={n_completed} rejected={n_rejected} "
    f"pending={n_pending} active={n_active} rej_rate={rej_rate:.2%}"
)
print(
    f"events auth={len(event_log.of_kind('plan_authorized'))} "
    f"done={len(event_log.of_kind('plan_completed'))} "
    f"handover_ack={len(event_log.of_kind('handover_ack'))} "
    f"handover_nack={len(event_log.of_kind('handover_nack'))} "
    f"handover_done={len(event_log.of_kind('handover_completed'))}"
)
for asp in asps.values():
    for fp in asp.completed:
        plen = len(fp.path.cells) if fp.path else 0
        print(
            f"  DONE {fp.agent_id} delay={fp.delay} path_len={plen} "
            f"{fp.origin} -> {fp.destination}"
        )
    for fp in asp.rejected:
        print(
            f"  REJECTED {fp.agent_id} delay={fp.delay} "
            f"{fp.origin} -> {fp.destination}"
        )
    for aid, ag in asp.agents.items():
        print(
            f"  ACTIVE {aid} sector={ag.current_sector_id} "
            f"cell={ag.current_cell} path_index={ag.path_index}"
        )
