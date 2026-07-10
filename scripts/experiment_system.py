"""Full-system (multi-ASP network) evaluation: controlled one-factor-at-a-time
sweeps of arrival rate, requested flight length (origin-destination distance),
and sector layout, each crossed with solver policy (prioritized vs CBS) and
run over multiple seeds, reporting mean +/- standard deviation.

Unlike scripts/benchmark_planners.py (which compares planners on one isolated
batch of requests), this exercises the full SimulationEngine - Poisson demand,
per-ASP authorization, and the cross-sector handover protocol - so it captures
handover delay/failure and network-wide contention that a single-batch
benchmark cannot.

Each configuration holds every factor except the one being swept at a fixed
baseline value, which isolates that factor's effect and keeps the experiment
tractable (a full factorial across all four factors x many seeds would be
combinatorially large without adding interpretive value for this project).

Example:
    python scripts/experiment_system.py --sweep arrival_rate --seeds 20
    python scripts/experiment_system.py --sweep flight_length --seeds 20
    python scripts/experiment_system.py --sweep sectors --seeds 20
    python scripts/experiment_system.py --sweep all --seeds 20 --out-dir results
"""

from __future__ import annotations

import argparse
import csv
import random
import statistics
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import matplotlib.pyplot as plt

from utm.airspace.grid import Grid
from utm.airspace.network import SectorNetwork
from utm.asp.asp import ASP
from utm.metrics.collector import RunSummary, summarize
from utm.simulation.demand import DemandGenerator
from utm.simulation.engine import SimulationEngine
from utm.solvers.registry import build_solver

GRID_WIDTH = 12
GRID_HEIGHT = 12
LAYERS = 1
DURATION = 400
WARMUP = 100
"""Ticks 0..WARMUP-1 are discarded from every reported metric (see
utm.metrics.collector.summarize), since the network starts empty and traffic
has not reached steady state immediately."""

SOLVERS = ["prioritized", "cbs"]

BASELINE = dict(arrival_rate=0.2, min_distance=0, max_distance=None, rows=1, cols=2)

ARRIVAL_RATES = [0.1, 0.2, 0.3, 0.4, 0.5]

# (min_distance, max_distance) Manhattan-distance bands on a 12x12 grid
# (max possible Manhattan distance on this grid is 22).
FLIGHT_LENGTH_BANDS = {
    "short [1,6]": (1, 6),
    "medium [7,14]": (7, 14),
    "long [15,22]": (15, None),
}

# (rows, cols) tilings of the fixed 12x12 grid (12 is divisible by 1, 2, 3, 4, 6).
SECTOR_LAYOUTS = {
    "1x1 (1 sector)": (1, 1),
    "1x2 (2 sectors)": (1, 2),
    "2x2 (4 sectors)": (2, 2),
    "3x3 (9 sectors)": (3, 3),
}

METRICS = ["rejection_rate", "mean_delay", "completed", "handover_nack_rate", "avg_solver_time_ms"]
METRIC_LABELS = {
    "rejection_rate": "Rejection rate (%)",
    "mean_delay": "Mean delay (ticks)",
    "completed": "Completed flights",
    "handover_nack_rate": "Handover NACK rate (%)",
    "avg_solver_time_ms": "Avg solver time (ms)",
}


def build_experiment_engine(
    rows: int, cols: int, arrival_rate: float, min_distance: int, max_distance: int | None,
    solver_name: str, seed: int, max_wait_ticks: int = 20,
) -> SimulationEngine:
    grid = Grid(width=GRID_WIDTH, height=GRID_HEIGHT, layers=LAYERS)
    network = SectorNetwork.tile(grid, rows=rows, cols=cols)
    asps = {
        sid: ASP(
            sector=sector, network=network, grid=grid,
            solver=build_solver(solver_name), max_wait_ticks=max_wait_ticks,
        )
        for sid, sector in network.sectors.items()
    }
    demand = DemandGenerator(
        grid=grid, network=network, arrival_rate=arrival_rate,
        rng=random.Random(seed), min_distance=min_distance, max_distance=max_distance,
    )
    return SimulationEngine(network=network, asps=asps, demand=demand)


def run_once(params: dict, solver_name: str, seed: int) -> RunSummary:
    engine = build_experiment_engine(
        rows=params["rows"], cols=params["cols"], arrival_rate=params["arrival_rate"],
        min_distance=params["min_distance"], max_distance=params["max_distance"],
        solver_name=solver_name, seed=seed,
    )
    engine.run(DURATION)
    return summarize(engine.asps, engine.event_log, warmup=WARMUP)


def aggregate(summaries: list[RunSummary]) -> dict[str, tuple[float, float]]:
    out = {}
    for metric in METRICS:
        values = [getattr(s, metric) for s in summaries]
        mean = statistics.mean(values)
        std = statistics.pstdev(values) if len(values) > 1 else 0.0
        out[metric] = (mean, std)
    return out


def run_sweep(name: str, values: dict[str, dict], seeds: int) -> list[dict]:
    print(f"\n=== Sweep: {name} ({seeds} seeds per point) ===")
    rows_out = []
    for value_label, overrides in values.items():
        for solver_name in SOLVERS:
            params = dict(BASELINE)
            params.update(overrides)
            summaries = [run_once(params, solver_name, seed) for seed in range(seeds)]
            agg = aggregate(summaries)
            row = {"sweep": name, "value": value_label, "solver": solver_name, "n_seeds": seeds}
            for metric in METRICS:
                mean, std = agg[metric]
                row[f"{metric}_mean"] = mean
                row[f"{metric}_std"] = std
            rows_out.append(row)
            print(
                f"  {value_label:<16} {solver_name:<12} "
                f"reject={row['rejection_rate_mean']*100:5.1f}%(sd{row['rejection_rate_std']*100:4.1f}) "
                f"delay={row['mean_delay_mean']:5.2f}(sd{row['mean_delay_std']:4.2f}) "
                f"completed={row['completed_mean']:5.1f}(sd{row['completed_std']:4.1f}) "
                f"nack={row['handover_nack_rate_mean']*100:5.1f}%(sd{row['handover_nack_rate_std']*100:4.1f}) "
                f"solver_ms={row['avg_solver_time_ms_mean']:6.2f}(sd{row['avg_solver_time_ms_std']:5.2f})"
            )
    return rows_out


def plot_sweep(name: str, rows: list[dict], value_order: list[str], out_path: Path) -> None:
    fig, axes = plt.subplots(1, 3, figsize=(15, 4))
    panels = [("rejection_rate", 100.0), ("mean_delay", 1.0), ("completed", 1.0)]
    x = list(range(len(value_order)))

    for ax, (metric, scale) in zip(axes, panels):
        for solver_name in SOLVERS:
            means, stds = [], []
            for value_label in value_order:
                match = next(r for r in rows if r["value"] == value_label and r["solver"] == solver_name)
                means.append(match[f"{metric}_mean"] * scale)
                stds.append(match[f"{metric}_std"] * scale)
            ax.errorbar(x, means, yerr=stds, marker="o", capsize=4, label=solver_name)
        ax.set_xticks(x)
        ax.set_xticklabels(value_order, rotation=20, ha="right")
        ax.set_title(METRIC_LABELS[metric])
        ax.grid(alpha=0.3)
    axes[0].legend()
    fig.suptitle(f"System-level sweep: {name}  (mean +/- std, n seeds per point)")
    fig.tight_layout()
    fig.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"  figure written to {out_path}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--sweep",
        choices=["arrival_rate", "flight_length", "sectors", "all"],
        default="all",
    )
    parser.add_argument("--seeds", type=int, default=20)
    parser.add_argument("--out-dir", default="results")
    args = parser.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    fig_dir = out_dir / "figures"
    fig_dir.mkdir(parents=True, exist_ok=True)

    sweeps_to_run = []
    if args.sweep in ("arrival_rate", "all"):
        sweeps_to_run.append((
            "arrival_rate",
            {f"{r}": {"arrival_rate": r} for r in ARRIVAL_RATES},
        ))
    if args.sweep in ("flight_length", "all"):
        sweeps_to_run.append((
            "flight_length",
            {
                label: {"min_distance": lo, "max_distance": hi}
                for label, (lo, hi) in FLIGHT_LENGTH_BANDS.items()
            },
        ))
    if args.sweep in ("sectors", "all"):
        sweeps_to_run.append((
            "sectors",
            {label: {"rows": r, "cols": c} for label, (r, c) in SECTOR_LAYOUTS.items()},
        ))

    all_rows = []
    t0 = time.perf_counter()
    for name, values in sweeps_to_run:
        rows = run_sweep(name, values, args.seeds)
        all_rows.extend(rows)
        plot_sweep(name, rows, list(values.keys()), fig_dir / f"sweep_{name}.png")

    elapsed = time.perf_counter() - t0
    print(f"\ntotal wall-clock time: {elapsed:.1f}s")

    out_csv = out_dir / "system_sweeps.csv"
    fieldnames = ["sweep", "value", "solver", "n_seeds"] + [
        f"{m}_{stat}" for m in METRICS for stat in ("mean", "std")
    ]
    write_header = not out_csv.exists() or args.sweep == "all"
    mode = "w" if write_header else "a"
    with open(out_csv, mode, newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        if write_header:
            writer.writeheader()
        writer.writerows(all_rows)
    print(f"results written to {out_csv}")


if __name__ == "__main__":
    main()
