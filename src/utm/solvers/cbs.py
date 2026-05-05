"""Conflict-Based Search: jointly plan a batch of agents.

Classic two-level CBS (Sharon et al.). The high level searches a tree of
constraint sets; the low level is `space_time_astar` re-run per agent with
that branch's constraints applied.
"""

from __future__ import annotations

import heapq
import itertools
from dataclasses import dataclass, field

from utm.airspace.grid import Cell, Grid
from utm.solvers.base import AgentRequest, ReservationTable, Solver
from utm.solvers.spacetime_astar import space_time_astar
from utm.flightplan import Path

@dataclass(frozen=True)
class VertexConstraint:
    agent_id: str
    cell: Cell
    time: int


@dataclass(frozen=True)
class EdgeConstraint:
    agent_id: str
    from_cell: Cell
    to_cell: Cell
    time: int


@dataclass
class Conflict:
    kind: str  # "vertex" or "edge"
    agent_a: str
    agent_b: str
    cell_a: Cell
    cell_b: Cell | None
    time: int


@dataclass
class CTNode:
    vertex_constraints: tuple[VertexConstraint, ...] = ()
    edge_constraints: tuple[EdgeConstraint, ...] = ()
    paths: dict[str, Path] = field(default_factory=dict)
    cost: int = 0


def _cost(paths: dict[str, Path]) -> int:
    return sum(len(p.cells) for p in paths.values())


def _find_conflict(paths: dict[str, Path]) -> Conflict | None:
    ids = list(paths.keys())
    if not ids:
        return None
    min_t = min(p.start_time for p in paths.values())
    max_t = max(p.end_time for p in paths.values())

    for t in range(min_t, max_t + 1):
        occupant: dict[Cell, str] = {}
        for aid in ids:
            cell = paths[aid].cell_at(t)
            if cell is None:
                continue
            if cell in occupant:
                return Conflict("vertex", occupant[cell], aid, cell, None, t)
            occupant[cell] = aid

    for t in range(min_t, max_t):
        pos_t = {aid: paths[aid].cell_at(t) for aid in ids}
        pos_t1 = {aid: paths[aid].cell_at(t + 1) for aid in ids}
        for i in range(len(ids)):
            for j in range(i + 1, len(ids)):
                a, b = ids[i], ids[j]
                if None in (pos_t[a], pos_t[b], pos_t1[a], pos_t1[b]):
                    continue
                if pos_t[a] == pos_t1[b] and pos_t[b] == pos_t1[a] and pos_t[a] != pos_t[b]:
                    return Conflict("edge", a, b, pos_t[a], pos_t[b], t)

    return None


def _branch_constraints(
    conflict: Conflict,
) -> list[tuple[str, VertexConstraint | None, EdgeConstraint | None]]:
    if conflict.kind == "vertex":
        return [
            (conflict.agent_a, VertexConstraint(conflict.agent_a, conflict.cell_a, conflict.time), None),
            (conflict.agent_b, VertexConstraint(conflict.agent_b, conflict.cell_a, conflict.time), None),
        ]
    # edge conflict: agent_a moves cell_a->cell_b, agent_b moves cell_b->cell_a, both during `time`
    assert conflict.cell_b is not None
    return [
        (
            conflict.agent_a,
            None,
            EdgeConstraint(conflict.agent_a, conflict.cell_a, conflict.cell_b, conflict.time),
        ),
        (
            conflict.agent_b,
            None,
            EdgeConstraint(conflict.agent_b, conflict.cell_b, conflict.cell_a, conflict.time),
        ),
    ]


class CBSSolver(Solver):
    name = "cbs"

    def __init__(self, max_horizon: int = 200, max_expansions: int = 2000):
        self.max_horizon = max_horizon
        self.max_expansions = max_expansions

    def plan(
        self,
        grid: Grid,
        requests: list[AgentRequest],
        reservations: ReservationTable,
    ) -> dict[str, Path]:
        by_agent = {r.agent_id: r for r in requests}

        root = CTNode()
        for req in requests:
            path = space_time_astar(
                grid,
                req.start,
                req.goal,
                req.start_time,
                reservations,
                req.agent_id,
                max_horizon=self.max_horizon,
            )
            if path is not None:
                root.paths[req.agent_id] = path
        solvable_ids = set(root.paths)
        root.cost = _cost(root.paths)

        counter = itertools.count()
        open_heap: list[tuple[int, int, CTNode]] = [
            (root.cost, next(counter), root)
        ]
        expansions = 0

        while open_heap and expansions < self.max_expansions:
            expansions += 1
            _cost_val, _, node = heapq.heappop(open_heap)
            conflict = _find_conflict(node.paths)
            if conflict is None:
                return node.paths

            for agent_id, new_vc, new_ec in _branch_constraints(conflict):
                req = by_agent.get(agent_id)
                if req is None or agent_id not in solvable_ids:
                    continue
                child = CTNode(
                    vertex_constraints=node.vertex_constraints
                    + ((new_vc,) if new_vc else ()),
                    edge_constraints=node.edge_constraints
                    + ((new_ec,) if new_ec else ()),
                    paths=dict(node.paths),
                )
                blocked_vertices = frozenset(
                    (c.cell, c.time)
                    for c in child.vertex_constraints
                    if c.agent_id == agent_id
                )
                blocked_edges = frozenset(
                    (c.from_cell, c.to_cell, c.time)
                    for c in child.edge_constraints
                    if c.agent_id == agent_id
                )
                new_path = space_time_astar(
                    grid,
                    req.start,
                    req.goal,
                    req.start_time,
                    reservations,
                    agent_id,
                    max_horizon=self.max_horizon,
                    blocked_vertices=blocked_vertices,
                    blocked_edges=blocked_edges,
                )
                if new_path is None:
                    continue
                child.paths[agent_id] = new_path
                child.cost = _cost(child.paths)
                heapq.heappush(open_heap, (child.cost, next(counter), child))

        return {}
