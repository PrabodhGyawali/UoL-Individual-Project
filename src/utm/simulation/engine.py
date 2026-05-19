from __future__ import annotations

from dataclasses import dataclass, field
from statistics import mean

from utm.agent import Agent
from utm.airspace.grid import Cell, Grid
from utm.flightplan import FlightPlan, Path, PlanStatus
from utm.simulation.demand import DemandGenerator
from utm.solvers.base import AgentRequest, ReservationTable, Solver


@dataclass
class TickResult:
    demands: list[FlightPlan] = field(default_factory=list)
    authorized: list[tuple[str, Path]] = field(default_factory=list)
    deferred: list[FlightPlan] = field(default_factory=list)
    rejected: list[FlightPlan] = field(default_factory=list)
    moves: list[tuple[str, Cell, Cell, int, int]] = field(default_factory=list)
    completed: list[str] = field(default_factory=list)


@dataclass
class RunSummary:
    solver: str
    duration: int
    submitted: int
    completed: int
    rejected: int
    pending: int
    active: int
    rejection_rate: float
    mean_delay: float
    mean_path_length: float


@dataclass
class SimulationEngine:
    grid: Grid
    solver: Solver
    demand: DemandGenerator
    max_wait_ticks: int = 5
    reservations: ReservationTable = field(default_factory=ReservationTable)
    agents: dict[str, Agent] = field(default_factory=dict)
    pending: list[FlightPlan] = field(default_factory=list)
    rejected: list[FlightPlan] = field(default_factory=list)
    time: int = 0
    submitted_count: int = 0

    def run(self, duration: int) -> list[TickResult]:
        results: list[TickResult] = []
        for _ in range(duration):
            results.append(self.tick())
        return results

    def tick(self) -> TickResult:
        result = TickResult()
        occupied = {
            a.current_cell
            for a in self.agents.values()
            if not a.finished and a.flight_plan is not None
        }
        new_plans = self.demand.generate(self.time, occupied)
        result.demands = list(new_plans)
        self.pending.extend(new_plans)
        self.submitted_count += len(new_plans)

        ready = [fp for fp in self.pending if fp.requested_departure <= self.time]
        carry = [fp for fp in self.pending if fp.requested_departure > self.time]
        self._authorize(ready, result, carry)
        self.pending = carry

        self._step(result)
        self.time += 1
        return result

    def _authorize(
        self,
        plans: list[FlightPlan],
        result: TickResult,
        still_pending: list[FlightPlan],
    ) -> None:
        if not plans:
            return
        now = self.time
        requests = [
            AgentRequest(
                agent_id=fp.agent_id,
                start=fp.origin,
                goal=fp.destination,
                start_time=max(fp.requested_departure, now),
            )
            for fp in plans
        ]
        paths = self.solver.plan(self.grid, requests, self.reservations)
        for fp in plans:
            planned = paths.get(fp.agent_id)
            if planned is None:
                fp.delay += 1
                if fp.delay > self.max_wait_ticks:
                    fp.status = PlanStatus.REJECTED
                    self.rejected.append(fp)
                    result.rejected.append(fp)
                else:
                    fp.requested_departure = now + 1
                    still_pending.append(fp)
                    result.deferred.append(fp)
                continue
            fp.path = planned
            fp.status = PlanStatus.ACTIVE
            self.reservations.add_path(fp.agent_id, planned)
            self.agents[fp.agent_id] = Agent(
                agent_id=fp.agent_id,
                current_cell=planned.cells[0],
                flight_plan=fp,
                path_index=0,
            )
            result.authorized.append((fp.agent_id, planned))

    def _step(self, result: TickResult) -> None:
        for aid, ag in list(self.agents.items()):
            if ag.finished or ag.flight_plan is None or ag.flight_plan.path is None:
                continue
            p = ag.flight_plan.path
            prev_cell = ag.current_cell
            prev_idx = ag.path_index
            next_index = ag.path_index + 1
            if next_index >= len(p.cells):
                ag.finished = True
                ag.flight_plan.status = PlanStatus.COMPLETED
                self.reservations.remove_path(aid, p)
                result.completed.append(aid)
                continue
            ag.advance_to(p.cells[next_index], next_index)
            result.moves.append(
                (aid, prev_cell, ag.current_cell, prev_idx, ag.path_index)
            )

    def active_agents(self) -> list[Agent]:
        return [a for a in self.agents.values() if not a.finished]

    def finished_agents(self) -> list[Agent]:
        return [a for a in self.agents.values() if a.finished]

    def summary(self) -> RunSummary:
        completed_fps = [
            a.flight_plan
            for a in self.agents.values()
            if a.finished and a.flight_plan is not None
        ]
        delays = [fp.delay for fp in completed_fps]
        path_lens = [
            len(fp.path.cells) - 1
            for fp in completed_fps
            if fp.path is not None and fp.path.cells
        ]
        n_completed = len(completed_fps)
        n_rejected = len(self.rejected)
        resolved = n_completed + n_rejected
        return RunSummary(
            solver=self.solver.name,
            duration=self.time,
            submitted=self.submitted_count,
            completed=n_completed,
            rejected=n_rejected,
            pending=len(self.pending),
            active=len(self.active_agents()),
            rejection_rate=(n_rejected / resolved) if resolved else 0.0,
            mean_delay=mean(delays) if delays else 0.0,
            mean_path_length=mean(path_lens) if path_lens else 0.0,
        )
