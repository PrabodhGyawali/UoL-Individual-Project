#!/usr/bin/env python3
"""Render sector boundaries and agent trajectories from a simulation run (top-down, altitude ignored).

Example:
    python scripts/visualize.py --scenario scenarios/example_2sector.yaml --steps 60
    python scripts/visualize.py --scenario scenarios/example_2sector.yaml --out run.png
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

from utm.config import ScenarioConfig
from utm.simulation.builder import build_engine
from utm.simulation.engine import SimulationEngine


def plot_run(engine: SimulationEngine, ax=None):
    ax = ax or plt.gca()
    network = engine.network

    for sector in network.sectors.values():
        ax.add_patch(
            Rectangle(
                (sector.x_min - 0.5, sector.y_min - 0.5),
                sector.x_max - sector.x_min,
                sector.y_max - sector.y_min,
                fill=False,
                edgecolor="black",
                linewidth=1.5,
            )
        )
        ax.text(
            (sector.x_min + sector.x_max) / 2 - 0.5,
            sector.y_max - 0.2,
            sector.sector_id,
            ha="center",
            va="top",
            fontsize=8,
            color="gray",
        )

    by_agent: dict[str, list[tuple[int, int, int]]] = {}
    for _time, _sector, agent_id, cell in engine.trajectory.records:
        by_agent.setdefault(agent_id, []).append(cell)

    cmap = plt.get_cmap("tab20")
    for i, (_agent_id, cells) in enumerate(by_agent.items()):
        xs = [c[0] for c in cells]
        ys = [c[1] for c in cells]
        ax.plot(xs, ys, "-o", markersize=2, linewidth=0.8, color=cmap(i % 20), alpha=0.8)

    ax.set_xlim(-1, network.grid.width)
    ax.set_ylim(-1, network.grid.height)
    ax.set_aspect("equal")
    ax.set_title(
        f"{len(by_agent)} agent trajectories over {engine.time} ticks "
        f"(top-down, altitude ignored)"
    )
    return ax


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scenario", required=True, help="path to a scenario YAML file")
    parser.add_argument(
        "--solver",
        choices=["astar", "prioritized", "cbs"],
        help="override the scenario's default solver",
    )
    parser.add_argument("--steps", type=int, help="override the scenario's duration (ticks)")
    parser.add_argument("--out", help="save the plot to this path instead of showing it")
    args = parser.parse_args()

    config = ScenarioConfig.from_yaml(args.scenario)
    if args.solver:
        config.solver = args.solver
        config.solver_overrides = {}
    duration = args.steps if args.steps is not None else config.duration

    engine = build_engine(config)
    engine.run(duration)

    plot_run(engine)
    if args.out:
        plt.savefig(args.out, dpi=150, bbox_inches="tight")
        print(f"plot written to {args.out}")
    else:
        plt.show()


if __name__ == "__main__":
    main()
