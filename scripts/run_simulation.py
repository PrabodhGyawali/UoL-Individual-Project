"""Run a UTM/ASP simulation scenario and print (or export) its metrics.

Example:
    python scripts/run_simulation.py --scenario scenarios/example_2sector.yaml \\
        --solver cbs --steps 100 --out results/cbs_run.csv
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from utm.config import ScenarioConfig
from utm.metrics.collector import summarize
from utm.metrics.report import print_summary, write_summary_csv, write_trajectory_csv
from utm.simulation.builder import build_engine


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scenario", required=True, help="path to a scenario YAML file")
    parser.add_argument("--solver", choices=["prioritized", "cbs"], help="override the scenario's default solver")
    parser.add_argument("--steps", type=int, help="override the scenario's duration (ticks)")
    parser.add_argument("--out", help="write the metrics summary to this CSV path")
    parser.add_argument("--trajectory-out", help="write per-tick agent positions to this CSV path")
    args = parser.parse_args()

    config = ScenarioConfig.from_yaml(args.scenario)
    if args.solver:
        config.solver = args.solver
        config.solver_overrides = {}
    duration = args.steps if args.steps is not None else config.duration

    engine = build_engine(config)
    engine.run(duration)

    summary = summarize(engine.asps, engine.event_log)
    print_summary(summary)

    if args.out:
        write_summary_csv(summary, args.out)
        print(f"\nsummary written to {args.out}")
    if args.trajectory_out:
        write_trajectory_csv(engine.trajectory, args.trajectory_out)
        print(f"trajectory written to {args.trajectory_out}")


if __name__ == "__main__":
    main()
