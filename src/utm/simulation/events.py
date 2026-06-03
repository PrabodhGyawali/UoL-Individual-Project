from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Event:
    time: int
    kind: str
    sector: str | None = None
    plan_id: str | None = None
    agent_id: str | None = None
    reason: str | None = None
    detail: dict = field(default_factory=dict)


@dataclass
class EventLog:
    events: list[Event] = field(default_factory=list)

    def log(self, time: int, kind: str, **kwargs) -> None:
        self.events.append(Event(time=time, kind=kind, **kwargs))

    def of_kind(self, kind: str) -> list[Event]:
        return [e for e in self.events if e.kind == kind]
