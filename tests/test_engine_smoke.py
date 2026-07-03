from pathlib import Path

import pytest

from utm.config import ScenarioConfig
from utm.metrics.collector import summarize
from utm.simulation.builder import build_engine

SCENARIOS = Path(__file__).resolve().parent.parent / "scenarios"


@pytest.mark.parametrize("solver", ["prioritized", "cbs"])
def test_2sector_scenario_runs_end_to_end(solver):
    config = ScenarioConfig.from_yaml(SCENARIOS / "example_2sector.yaml")
    config.duration = 50
    config.solver = solver
    config.solver_overrides = {}

    engine = build_engine(config)
    engine.run(config.duration)

    summary = summarize(engine.asps, engine.event_log)
    assert summary.submitted > 0
    assert summary.completed + summary.rejected + summary.active_at_end <= summary.submitted
    assert 0.0 <= summary.rejection_rate <= 1.0


def test_4sector_scenario_with_mixed_solvers_runs():
    config = ScenarioConfig.from_yaml(SCENARIOS / "example_4sector.yaml")
    config.duration = 40

    engine = build_engine(config)
    engine.run(config.duration)

    summary = summarize(engine.asps, engine.event_log)
    assert summary.submitted > 0
