"""Messages exchanged between UAS agents and ASPs, and between neighboring ASPs."""

from __future__ import annotations

from dataclasses import dataclass

from utm.flightplan import FlightPlan, Path


@dataclass
class PlanSubmission:
    """A UAS submitting a flight plan request to the ASP owning its origin sector."""

    flight_plan: FlightPlan


@dataclass
class PlanAuthorization:
    plan_id: str
    path: Path


@dataclass
class PlanRejection:
    plan_id: str
    reason: str


@dataclass
class HandoverRequest:
    """Sent by the owning ASP to a neighbor when an agent's path crosses into it."""

    plan_id: str
    agent_id: str
    from_sector: str
    to_sector: str
    entry_time: int
    remaining_path: Path
    """The agent's remaining cells, re-anchored to start at entry_time (the real
    tick this attempt is proposed for) - re-sent with a fresh entry_time on
    every retry, but always the same frozen cell sequence (see path_index)."""
    path_index: int
    """Index into flight_plan.path.cells of remaining_path.cells[0]. Frozen
    across retries of the same crossing so a held agent's route never skips
    or repeats cells regardless of how many ticks the handover takes."""
    flight_plan: FlightPlan
    """Full flight plan, so the receiving ASP can create its own Agent record."""


@dataclass
class HandoverAck:
    plan_id: str
    agent_id: str
    responding_sector: str


@dataclass
class HandoverNack:
    plan_id: str
    agent_id: str
    responding_sector: str
    reason: str
