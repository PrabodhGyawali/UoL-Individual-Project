"""Shared solver interface and space-time reservation table used by all planners."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field


@dataclass
class AgentRequest:
    """A single agent's routing request handed to a Solver."""

    agent_id: str
    start: tuple
    goal: tuple
    start_time: int
    priority: int = 0


@dataclass
class ReservationTable:
    """Space-time occupancy of cells (vertex) and directed moves (edge/swap)."""

    vertex: dict = field(default_factory=dict)  # (cell, t) -> agent_id
    edge: dict = field(default_factory=dict)    # (from, to, t) -> agent_id

    def is_vertex_free(self, cell, t, agent_id=None):
        occupant = self.vertex.get((cell, t))
        return occupant is None or occupant == agent_id

    def is_edge_free(self, from_cell, to_cell, t, agent_id=None):
        """True unless some other agent is making the reverse move (swap)."""
        occupant = self.edge.get((to_cell, from_cell, t))
        return occupant is None or occupant == agent_id

    def add_path(self, agent_id, path):
        for i, cell in enumerate(path.cells):
            t = path.start_time + i
            self.vertex[(cell, t)] = agent_id
            if i + 1 < len(path.cells):
                self.edge[(cell, path.cells[i + 1], t)] = agent_id

    def remove_path(self, agent_id, path):
        for i, cell in enumerate(path.cells):
            t = path.start_time + i
            if self.vertex.get((cell, t)) == agent_id:
                del self.vertex[(cell, t)]
            if i + 1 < len(path.cells):
                key = (cell, path.cells[i + 1], t)
                if self.edge.get(key) == agent_id:
                    del self.edge[key]

    def copy(self):
        return ReservationTable(vertex=dict(self.vertex), edge=dict(self.edge))

    def clear(self):
        self.vertex.clear()
        self.edge.clear()


class Solver(ABC):
    """Given a batch of routing requests and existing traffic, produce paths.

    Returns agent_id -> Path only for requests that could be scheduled.
    """

    name: str

    @abstractmethod
    def plan(self, grid, requests, reservations):
        raise NotImplementedError
