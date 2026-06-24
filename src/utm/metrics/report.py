"""Text and CSV reporting for a simulation run."""

from __future__ import annotations

import csv
import dataclasses

from utm.metrics.collector import RunSummary, TrajectoryRecorder


def print_summary(summary: RunSummary) -> None:
    print(f"submitted:             {summary.submitted}")
    print(f"completed:             {summary.completed}")
    print(f"rejected:              {summary.rejected}")
    print(f"active at end:         {summary.active_at_end}")
    print(f"rejection rate:        {summary.rejection_rate:.2%}")
    print(f"mean delay (ticks):    {summary.mean_delay:.2f}")
    print(f"handover completions:  {summary.total_handover_completions}")
    print(f"handover nacks:        {summary.total_handover_nacks}")


def write_summary_csv(summary: RunSummary, path: str) -> None:
    with open(path, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["metric", "value"])
        for field_ in dataclasses.fields(summary):
            writer.writerow([field_.name, getattr(summary, field_.name)])


def write_trajectory_csv(trajectory: TrajectoryRecorder, path: str) -> None:
    with open(path, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["time", "sector", "agent_id", "x", "y", "z"])
        for time, sector, agent_id, (x, y, z) in trajectory.records:
            writer.writerow([time, sector, agent_id, x, y, z])
