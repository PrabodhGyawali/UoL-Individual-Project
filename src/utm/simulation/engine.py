"""Discrete-time simulation loop tying the sector network, ASPs, demand and metrics together."""

from __future__ import annotations

from dataclasses import dataclass, field

from utm.airspace.network import SectorNetwork
from utm.asp.asp import ASP
from utm.metrics.collector import TrajectoryRecorder
from utm.simulation.demand import DemandGenerator
from utm.simulation.events import EventLog


@dataclass
class SimulationEngine:
    network: SectorNetwork
    asps: dict[str, ASP]
    demand: DemandGenerator
    event_log: EventLog = field(default_factory=EventLog)
    trajectory: TrajectoryRecorder = field(default_factory=TrajectoryRecorder)
    time: int = 0

    def run(self, duration: int) -> EventLog:
        for _ in range(duration):
            self.tick()
        return self.event_log

    def tick(self) -> None:
        now = self.time

        for plan in self.demand.generate(now):
            origin_sector = self.network.sector_for_cell(plan.origin)
            if origin_sector is None:
                continue
            self.asps[origin_sector].submit(plan)
            self.event_log.log(
                now,
                "plan_submitted",
                sector=origin_sector,
                plan_id=plan.plan_id,
                agent_id=plan.agent_id,
            )

        replies = []
        for asp in self.asps.values():
            replies.extend(asp.process_inbox(now, self.event_log))
        for origin_sector, reply in replies:
            self.asps[origin_sector].handle_handover_reply(reply, now, self.event_log)

        outgoing = []
        for asp in self.asps.values():
            outgoing.extend(asp.step(now, self.event_log))
        for request in outgoing:
            self.asps[request.to_sector].receive_handover(request)

        self.trajectory.capture(now, self.asps)
        self.time += 1
