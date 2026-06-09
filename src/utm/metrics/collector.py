from __future__ import annotations

from dataclasses import dataclass, field

from utm.airspace.grid import Cell
from utm.simulation.events import EventLog


@dataclass
class TrajectoryRecorder:
    records: list[tuple[int, str, str, Cell]] = field(default_factory=list)

    def capture(self, now: int, asps: dict) -> None:
        for sector_id, asp in asps.items():
            for agent_id, agent in asp.agents.items():
                self.records.append((now, sector_id, agent_id, agent.current_cell))


@dataclass
class RunSummary:
    submitted: int
    completed: int
    rejected: int
    active_at_end: int
    rejection_rate: float
    mean_delay: float
    total_handover_completions: int
    total_handover_nacks: int
    handover_nack_rate: float
    avg_solver_time_ms: float


def summarize(asps: dict, event_log: EventLog, warmup: int = 0) -> RunSummary:
    submitted_events = event_log.of_kind("plan_submitted")
    eligible_ids = {e.plan_id for e in submitted_events if e.time >= warmup}
    submitted = len(eligible_ids)

    completed_plans = [
        fp for asp in asps.values() for fp in asp.completed if fp.plan_id in eligible_ids
    ]
    rejected_plans = [
        fp for asp in asps.values() for fp in asp.rejected if fp.plan_id in eligible_ids
    ]
    active = sum(
        1
        for asp in asps.values()
        for agent in asp.agents.values()
        if agent.flight_plan is not None and agent.flight_plan.plan_id in eligible_ids
    )

    resolved = len(completed_plans) + len(rejected_plans)
    rejection_rate = len(rejected_plans) / resolved if resolved else 0.0

    delays = [fp.delay for fp in completed_plans]
    mean_delay = sum(delays) / len(delays) if delays else 0.0

    handover_completions = len(
        [e for e in event_log.of_kind("handover_completed") if e.plan_id in eligible_ids]
    )
    handover_nacks = len(
        [e for e in event_log.of_kind("handover_nack") if e.plan_id in eligible_ids]
    )
    handover_attempts = handover_completions + handover_nacks
    handover_nack_rate = handover_nacks / handover_attempts if handover_attempts else 0.0

    total_ms = sum(asp.total_solver_time_ms for asp in asps.values())
    total_inv = sum(asp.solver_invocations for asp in asps.values())
    avg_solver_time_ms = total_ms / total_inv if total_inv else 0.0

    return RunSummary(
        submitted=submitted,
        completed=len(completed_plans),
        rejected=len(rejected_plans),
        active_at_end=active,
        rejection_rate=rejection_rate,
        mean_delay=mean_delay,
        total_handover_completions=handover_completions,
        total_handover_nacks=handover_nacks,
        handover_nack_rate=handover_nack_rate,
        avg_solver_time_ms=avg_solver_time_ms,
    )
