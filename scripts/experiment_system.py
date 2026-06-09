"""Multi-ASP simulation sweeps: solvers x seeds -> CSV.

Example:
    python scripts/experiment_system.py --ticks 50 --seeds 5 --sectors 1x2 --out results/sweep.csv
"""

from __future__ import annotations

import argparse
import csv
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from utm.airspace.grid import Grid
from utm.airspace.network import SectorNetwork
from utm.asp.asp import ASP
from utm.metrics.collector import RunSummary, summarize
from utm.simulation.demand import DemandGenerator
from utm.simulation.engine import SimulationEngine
from utm.solvers.base import Solver
from utm.solvers.cbs import CBSSolver
from utm.solvers.independent_astar import IndependentAstarSolver
from utm.solvers.prioritized import PrioritizedSolver

SOLVERS: list[tuple[str, type[Solver]]] = [
    ("A*", IndependentAstarSolver),
    ("Prioritised", PrioritizedSolver),
    ("CBS", CBSSolver),
]


def run_once(
    solver_cls: type[Solver],
    grid: Grid,
    network: SectorNetwork,
    seed: int,
    ticks: int,
    arrival_rate: float,
    max_wait: int,
    min_distance: int,
    max_distance: int | None,
    warmup: int,
) -> RunSummary:
    asps = {
        sid: ASP(
            sector=sector,
            network=network,
            grid=grid,
            solver=solver_cls(),
            max_wait_ticks=max_wait,
        )
        for sid, sector in network.sectors.items()
    }
    demand = DemandGenerator(
        grid=grid,
        network=network,
        arrival_rate=arrival_rate,
        rng=random.Random(seed),
        min_distance=min_distance,
        max_distance=max_distance,
    )
    engine = SimulationEngine(network=network, asps=asps, demand=demand)
    engine.run(ticks)
    return summarize(engine.asps, engine.event_log, warmup=warmup)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--grid", default="12x12")
    parser.add_argument("--layers", type=int, default=1)
    parser.add_argument("--sectors", default="1x2", help="rows x cols sector tiling")
    parser.add_argument("--ticks", type=int, default=50)
    parser.add_argument("--warmup", type=int, default=0)
    parser.add_argument("--seeds", type=int, default=5)
    parser.add_argument("--seed0", type=int, default=0)
    parser.add_argument(
        "--arrival-rate",
        type=float,
        default=0.2,
        help="expected new flight plans per sector per tick (Poisson λ)",
    )
    parser.add_argument("--min-distance", type=int, default=0)
    parser.add_argument("--max-distance", type=int, default=None)
    parser.add_argument("--max-wait", type=int, default=20)
    parser.add_argument("--out", help="write per-run rows to CSV")
    args = parser.parse_args()

    width, height = (int(v) for v in args.grid.lower().split("x"))
    s_rows, s_cols = (int(v) for v in args.sectors.lower().split("x"))
    grid = Grid(width=width, height=height, layers=args.layers)
    network = SectorNetwork.tile(grid, rows=s_rows, cols=s_cols)

    rows: list[dict] = []
    for s in range(args.seeds):
        seed = args.seed0 + s
        for label, cls in SOLVERS:
            summary = run_once(
                cls,
                grid,
                network,
                seed=seed,
                ticks=args.ticks,
                arrival_rate=args.arrival_rate,
                max_wait=args.max_wait,
                min_distance=args.min_distance,
                max_distance=args.max_distance,
                warmup=args.warmup,
            )
            row = {
                "seed": seed,
                "solver": label,
                "arrival_rate": args.arrival_rate,
                "sectors": args.sectors,
                "submitted": summary.submitted,
                "completed": summary.completed,
                "rejected": summary.rejected,
                "active": summary.active_at_end,
                "rejection_rate": summary.rejection_rate,
                "mean_delay": summary.mean_delay,
                "handover_completions": summary.total_handover_completions,
                "handover_nacks": summary.total_handover_nacks,
                "handover_nack_rate": summary.handover_nack_rate,
                "avg_solver_time_ms": summary.avg_solver_time_ms,
            }
            rows.append(row)
            print(
                f"seed={seed} solver={label:<12} "
                f"sub={summary.submitted} done={summary.completed} "
                f"rej={summary.rejected} delay={summary.mean_delay:.2f} "
                f"ho={summary.total_handover_completions} "
                f"rej_rate={summary.rejection_rate:.2%}"
            )

    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        fieldnames = list(rows[0].keys()) if rows else []
        with open(out, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)
        print(f"\nresults written to {out}")


if __name__ == "__main__":
    main()
