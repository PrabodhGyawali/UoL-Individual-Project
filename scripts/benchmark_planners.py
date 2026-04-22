"""Compare planners on an identical batch of routing requests.

Reports the standard MAPF benchmarking metrics: planning time, success rate,
number of conflicts, average path length, and makespan.

Optional --playback: open scripts/playback.py on the last trial's plans.

Example:
    python scripts/benchmark_planners.py --agents 20 --grid 10x10 --trials 10
    python scripts/benchmark_planners.py --agents 12 --grid 10x10 --playback
    python scripts/benchmark_planners.py --agents 20 --grid 10x10 --trials 10 --out results.csv
"""

from __future__ import annotations

import argparse
import csv
import random
import sys
import time
from pathlib import Path
from statistics import mean

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from utm.airspace.grid import Cell, Grid
from utm.metrics.conflicts import count_conflicts
from utm.solvers.base import AgentRequest, ReservationTable, Solver
from utm.solvers.cbs import CBSSolver
from utm.solvers.independent_astar import IndependentAstarSolver
from utm.solvers.prioritized import PrioritizedSolver
from utm.solvers.spacetime_astar import Path as AgentPath

PLANNERS: list[tuple[str, type[Solver]]] = [
    ("A*", IndependentAstarSolver),
    ("Prioritised", PrioritizedSolver),
    ("CBS", CBSSolver),
]


def make_requests(grid: Grid, n: int, rng: random.Random) -> list[AgentRequest]:
    """Sample n requests with distinct start cells and independently sampled goals."""
    cells: list[Cell] = [
        (x, y, z)
        for x in range(grid.width)
        for y in range(grid.height)
        for z in range(grid.layers)
        if grid.is_free((x, y, z))
    ]
    starts = rng.sample(cells, n)
    requests = []
    for i, start in enumerate(starts):
        goal = rng.choice([c for c in cells if c != start])
        requests.append(
            AgentRequest(agent_id=f"a{i}", start=start, goal=goal, start_time=0)
        )
    return requests


def evaluate(
    solver: Solver, grid: Grid, requests: list[AgentRequest]
) -> tuple[dict, dict[str, AgentPath]]:
    t0 = time.perf_counter()
    paths = solver.plan(grid, requests, ReservationTable())
    elapsed_ms = (time.perf_counter() - t0) * 1000

    n_requests = len(requests)
    n_success = len(paths)
    success_pct = 100.0 * n_success / n_requests if n_requests else 0.0
    avg_len = mean(len(p.cells) - 1 for p in paths.values()) if paths else 0.0
    makespan = max((p.end_time for p in paths.values()), default=0)
    conflicts = count_conflicts(paths)

    metrics = {
        "runtime_ms": elapsed_ms,
        "success_pct": success_pct,
        "conflicts": conflicts,
        "avg_path_length": avg_len,
        "makespan": makespan,
    }
    return metrics, paths


def run_trials(
    grid: Grid, n_agents: int, seed: int, trials: int
) -> tuple[
    dict[str, list[dict]],
    list[AgentRequest],
    dict[str, dict[str, AgentPath]],
]:
    """Average metrics over trials; always returns the last trial's requests+plans."""
    results: dict[str, list[dict]] = {name: [] for name, _ in PLANNERS}
    requests: list[AgentRequest] = []
    plans: dict[str, dict[str, AgentPath]] = {}

    for trial in range(trials):
        rng = random.Random(seed + trial)
        requests = make_requests(grid, n_agents, rng)
        plans = {}
        for name, cls in PLANNERS:
            metrics, paths = evaluate(cls(), grid, requests)
            results[name].append(metrics)
            plans[name] = paths
    return results, requests, plans


def print_table(results: dict[str, list[dict]]) -> list[dict]:
    header = (
        f"{'Planner':<14}{'Avg Runtime (ms)':>18}{'Success (%)':>13}"
        f"{'Conflicts':>11}{'Avg Path Len':>14}{'Makespan':>10}"
    )
    print(header)
    print("-" * len(header))

    rows = []
    for name, runs in results.items():
        row = {
            "planner": name,
            "runtime_ms": mean(r["runtime_ms"] for r in runs),
            "success_pct": mean(r["success_pct"] for r in runs),
            "conflicts": mean(r["conflicts"] for r in runs),
            "avg_path_length": mean(r["avg_path_length"] for r in runs),
            "makespan": mean(r["makespan"] for r in runs),
        }
        rows.append(row)
        print(
            f"{row['planner']:<14}{row['runtime_ms']:>18.1f}{row['success_pct']:>13.0f}"
            f"{row['conflicts']:>11.1f}{row['avg_path_length']:>14.1f}"
            f"{row['makespan']:>10.1f}"
        )
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--agents", type=int, default=20)
    parser.add_argument("--grid", default="10x10", help="WIDTHxHEIGHT")
    parser.add_argument("--layers", type=int, default=1)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument(
        "--trials", type=int, default=1, help="average over this many random instances"
    )
    parser.add_argument("--out", help="write the averaged results to this CSV path")
    parser.add_argument(
        "--playback",
        action="store_true",
        help="open scripts/playback.py on the last trial",
    )
    args = parser.parse_args()

    width, height = (int(v) for v in args.grid.lower().split("x"))
    grid = Grid(width=width, height=height, layers=args.layers)

    results, requests, plans = run_trials(
        grid, args.agents, args.seed, args.trials
    )
    rows = print_table(results)

    if args.out:
        with open(args.out, "w", newline="") as f:
            writer = csv.DictWriter(
                f,
                fieldnames=[
                    "planner",
                    "runtime_ms",
                    "success_pct",
                    "conflicts",
                    "avg_path_length",
                    "makespan",
                ],
            )
            writer.writeheader()
            writer.writerows(rows)
        print(f"\nresults written to {args.out}")

    if args.playback:
        from playback import run_playback

        run_playback(grid, requests, plans)


if __name__ == "__main__":
    main()
