"""Scenario configuration, loaded from YAML."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import yaml

from utm.airspace.grid import Cell


@dataclass
class GridConfig:
    width: int
    height: int
    layers: int = 1
    no_fly: list[Cell] = field(default_factory=list)


@dataclass
class SectorGridConfig:
    rows: int
    cols: int


@dataclass
class DemandConfig:
    arrival_rate: float = 0.2
    """Expected new flight plans per sector per tick."""
    seed: int = 0
    min_priority: int = 0
    max_priority: int = 0
    min_distance: int = 0
    """Minimum Manhattan origin-destination distance (controls requested flight length)."""
    max_distance: int | None = None
    """Maximum Manhattan origin-destination distance, or None for no upper bound."""


@dataclass
class ScenarioConfig:
    grid: GridConfig
    sectors: SectorGridConfig
    demand: DemandConfig
    duration: int
    solver: str = "prioritized"
    solver_overrides: dict[str, str] = field(default_factory=dict)
    max_wait_ticks: int = 20

    def solver_for(self, sector_id: str) -> str:
        return self.solver_overrides.get(sector_id, self.solver)

    @classmethod
    def from_yaml(cls, path: str | Path) -> ScenarioConfig:
        data = yaml.safe_load(Path(path).read_text())

        grid_data = dict(data["grid"])
        no_fly = [tuple(cell) for cell in grid_data.pop("no_fly", [])]
        grid = GridConfig(no_fly=no_fly, **grid_data)

        sectors = SectorGridConfig(**data["sectors"])
        demand = DemandConfig(**data.get("demand", {}))

        return cls(
            grid=grid,
            sectors=sectors,
            demand=demand,
            duration=data["duration"],
            solver=data.get("solver", "prioritized"),
            solver_overrides=data.get("solver_overrides", {}),
            max_wait_ticks=data.get("max_wait_ticks", 20),
        )
