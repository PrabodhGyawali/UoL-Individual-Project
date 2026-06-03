from __future__ import annotations

import time

from utm.agent import Agent
from utm.airspace.grid import Grid
from utm.airspace.network import SectorNetwork
from utm.airspace.sector import Sector
from utm.asp.protocol import HandoverAck, HandoverNack, HandoverRequest
from utm.flightplan import FlightPlan, Path, PlanStatus
from utm.simulation.events import EventLog
from utm.solvers.base import AgentRequest, ReservationTable, Solver


class ASP:
    def __init__(
        self,
        sector: Sector,
        network: SectorNetwork,
        grid: Grid,
        solver: Solver,
        max_wait_ticks: int = 20,
    ):
        self.sector = sector
        self.network = network
        self.grid = grid
        self.solver = solver
        self.max_wait_ticks = max_wait_ticks

        self.reservations = ReservationTable()
        self.agents: dict[str, Agent] = {}
        self.completed: list[FlightPlan] = []
        self.rejected: list[FlightPlan] = []

        self.total_solver_time_ms: float = 0.0
        self.solver_invocations: int = 0

        self._pending_submissions: list[FlightPlan] = []
        self._pending_handovers: list[HandoverRequest] = []
        self._retry_counts: dict[str, int] = {}

    @property
    def sector_id(self) -> str:
        return self.sector.sector_id

    def submit(self, flight_plan: FlightPlan) -> None:
        self._pending_submissions.append(flight_plan)

    def receive_handover(self, request: HandoverRequest) -> None:
        self._pending_handovers.append(request)

    def process_inbox(
        self, now: int, event_log: EventLog
    ) -> list[tuple[str, HandoverAck | HandoverNack]]:
        replies = self._process_handover_requests(now, event_log)
        self._process_submissions(now, event_log)
        return replies

    def step(self, now: int, event_log: EventLog) -> list[HandoverRequest]:
        outgoing: list[HandoverRequest] = []
        for agent_id, agent in list(self.agents.items()):
            path = agent.flight_plan.path
            assert path is not None
            next_index = agent.path_index + 1
            if next_index >= len(path.cells):
                self._complete(agent, now, event_log)
                continue
            next_cell = path.cells[next_index]

            next_sector = self.network.sector_for_cell(next_cell)
            if next_sector == self.sector_id:
                agent.advance_to(next_cell, self.sector_id, next_index)
                continue

            retries = self._retry_counts.get(agent_id, 0)
            if retries >= self.max_wait_ticks:
                self._reject(agent, now, event_log, "handover_exhausted")
                continue

            remaining_cells = path.cells[next_index:]
            request = HandoverRequest(
                plan_id=agent.flight_plan.plan_id,
                agent_id=agent_id,
                from_sector=self.sector_id,
                to_sector=next_sector,
                entry_time=now + 1,
                remaining_path=Path(start_time=now + 1, cells=remaining_cells),
                path_index=next_index,
                flight_plan=agent.flight_plan,
            )
            self._retry_counts[agent_id] = retries + 1
            outgoing.append(request)

        return outgoing

    def handle_handover_reply(
        self, reply: HandoverAck | HandoverNack, now: int, event_log: EventLog
    ) -> None:
        agent = self.agents.get(reply.agent_id)
        if agent is None:
            return
        if isinstance(reply, HandoverAck):
            del self.agents[reply.agent_id]
            self._retry_counts.pop(reply.agent_id, None)
            event_log.log(
                now,
                "handover_completed",
                sector=self.sector_id,
                plan_id=reply.plan_id,
                agent_id=reply.agent_id,
                detail={"to_sector": reply.responding_sector},
            )
        else:
            event_log.log(
                now,
                "handover_nacked",
                sector=self.sector_id,
                plan_id=reply.plan_id,
                agent_id=reply.agent_id,
                reason=reply.reason,
            )

    def _local_subpath(self, path: Path, from_time: int) -> Path | None:
        cells = []
        t = from_time
        while True:
            cell = path.cell_at(t)
            if cell is None or self.network.sector_for_cell(cell) != self.sector_id:
                break
            cells.append(cell)
            t += 1
        return Path(start_time=from_time, cells=cells) if cells else None

    def _path_is_free(self, path: Path, agent_id: str) -> bool:
        for i, cell in enumerate(path.cells):
            t = path.start_time + i
            if not self.reservations.is_vertex_free(cell, t, agent_id):
                return False
            if i + 1 < len(path.cells):
                nxt = path.cells[i + 1]
                if not self.reservations.is_edge_free(cell, nxt, t, agent_id):
                    return False
        return True

    def _process_handover_requests(
        self, now: int, event_log: EventLog
    ) -> list[tuple[str, HandoverAck | HandoverNack]]:
        requests, self._pending_handovers = self._pending_handovers, []
        replies: list[tuple[str, HandoverAck | HandoverNack]] = []

        for req in requests:
            local_path = self._local_subpath(req.remaining_path, req.entry_time)
            if local_path is None or not self._path_is_free(local_path, req.agent_id):
                replies.append((
                    req.from_sector,
                    HandoverNack(
                        req.plan_id,
                        req.agent_id,
                        self.sector_id,
                        "conflict_or_no_local_path",
                    ),
                ))
                event_log.log(
                    now,
                    "handover_nack",
                    sector=self.sector_id,
                    plan_id=req.plan_id,
                    agent_id=req.agent_id,
                )
                continue

            self.reservations.add_path(req.agent_id, local_path)
            entry_cell = req.remaining_path.cell_at(req.entry_time)
            assert entry_cell is not None
            self.agents[req.agent_id] = Agent(
                agent_id=req.agent_id,
                flight_plan=req.flight_plan,
                current_cell=entry_cell,
                current_sector_id=self.sector_id,
                path_index=req.path_index,
            )
            replies.append((
                req.from_sector,
                HandoverAck(req.plan_id, req.agent_id, self.sector_id),
            ))
            event_log.log(
                now,
                "handover_ack",
                sector=self.sector_id,
                plan_id=req.plan_id,
                agent_id=req.agent_id,
            )

        return replies

    def _process_submissions(self, now: int, event_log: EventLog) -> None:
        submissions, self._pending_submissions = self._pending_submissions, []
        if not submissions:
            return

        requests = [
            AgentRequest(
                agent_id=fp.agent_id,
                start=fp.origin,
                goal=fp.destination,
                start_time=max(fp.requested_departure, now),
                priority=fp.priority,
            )
            for fp in submissions
        ]
        t0 = time.perf_counter()
        solved = self.solver.plan(self.grid, requests, self.reservations)
        self.total_solver_time_ms += (time.perf_counter() - t0) * 1000
        self.solver_invocations += 1

        for fp in submissions:
            path = solved.get(fp.agent_id)
            if path is None:
                fp.delay += 1
                if fp.delay > self.max_wait_ticks:
                    fp.status = PlanStatus.REJECTED
                    self.rejected.append(fp)
                    event_log.log(
                        now,
                        "plan_rejected",
                        sector=self.sector_id,
                        plan_id=fp.plan_id,
                        agent_id=fp.agent_id,
                        reason="no_path_found",
                    )
                else:
                    fp.requested_departure = now + 1
                    self._pending_submissions.append(fp)
                continue

            fp.status = PlanStatus.ACTIVE
            fp.path = path
            local_path = self._local_subpath(path, path.start_time)
            assert local_path is not None
            self.reservations.add_path(fp.agent_id, local_path)
            self.agents[fp.agent_id] = Agent(
                agent_id=fp.agent_id,
                flight_plan=fp,
                current_cell=fp.origin,
                current_sector_id=self.sector_id,
                path_index=0,
            )
            event_log.log(
                now,
                "plan_authorized",
                sector=self.sector_id,
                plan_id=fp.plan_id,
                agent_id=fp.agent_id,
            )

    def _complete(self, agent: Agent, now: int, event_log: EventLog) -> None:
        agent.flight_plan.status = PlanStatus.COMPLETED
        self.completed.append(agent.flight_plan)
        del self.agents[agent.agent_id]
        self._retry_counts.pop(agent.agent_id, None)
        event_log.log(
            now,
            "plan_completed",
            sector=self.sector_id,
            plan_id=agent.flight_plan.plan_id,
            agent_id=agent.agent_id,
        )

    def _reject(self, agent: Agent, now: int, event_log: EventLog, reason: str) -> None:
        agent.flight_plan.status = PlanStatus.REJECTED
        self.rejected.append(agent.flight_plan)
        del self.agents[agent.agent_id]
        self._retry_counts.pop(agent.agent_id, None)
        event_log.log(
            now,
            "plan_rejected",
            sector=self.sector_id,
            plan_id=agent.flight_plan.plan_id,
            agent_id=agent.agent_id,
            reason=reason,
        )
