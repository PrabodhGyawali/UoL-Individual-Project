"""Builds a SimulationEngine (grid, sector network, ASPs, demand) from a ScenarioConfig."""

from __future__ import annotations

import random

from utm.airspace.grid import Grid
from utm.airspace.network import SectorNetwork
from utm.asp.asp import ASP
from utm.config import ScenarioConfig
from utm.simulation.demand import DemandGenerator
from utm.simulation.engine import SimulationEngine
from utm.solvers.registry import build_solver


def build_engine(config: ScenarioConfig) -> SimulationEngine:
    grid = Grid(
        width=config.grid.width,
        height=config.grid.height,
        layers=config.grid.layers,
        no_fly=set(config.grid.no_fly),
    )
    network = SectorNetwork.tile(grid, rows=config.sectors.rows, cols=config.sectors.cols)

    asps = {
        sector_id: ASP(
            sector=sector,
            network=network,
            grid=grid,
            solver=build_solver(config.solver_for(sector_id)),
            max_wait_ticks=config.max_wait_ticks,
        )
        for sector_id, sector in network.sectors.items()
    }

    demand = DemandGenerator(
        grid=grid,
        network=network,
        arrival_rate=config.demand.arrival_rate,
        rng=random.Random(config.demand.seed),
        min_priority=config.demand.min_priority,
        max_priority=config.demand.max_priority,
        min_distance=config.demand.min_distance,
        max_distance=config.demand.max_distance,
    )

    return SimulationEngine(network=network, asps=asps, demand=demand)
