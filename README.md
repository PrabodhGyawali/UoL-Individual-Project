# UoL-Individual-Project

Implemented own grid to test solvers on.

Plan:

### Planners
- [x] Code Prioritized Planner
- [x] Benchmark existing planners
- [x] Code CBS
- [ ] Code PIBT

### UTM Simulation
- [x] Multi-ASP airspace with handovers

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Tests

```bash
pytest
# or
python -m pytest tests/ -v
```

## Run a scenario

```bash
python scripts/run_simulation.py --scenario scenarios/example_2sector.yaml --steps 100
python scripts/run_simulation.py --scenario scenarios/example_2sector.yaml --solver cbs \\
  --out results/summary.csv --trajectory-out results/traj.csv
```

YAML sets grid, sector tiling, demand, solver, and duration. CLI can override solver and steps.

## Trajectory plot (matplotlib)

Static top-down plot of sector bounds and agent paths after a run:

```bash
python scripts/visualize.py --scenario scenarios/example_2sector.yaml --steps 60 --out results/run.png
```

Without `--out`, opens an interactive window (`plt.show()`).

## Benchmarks

Compare Independent A*, Prioritised, and CBS (runtime, success, conflicts, path length, makespan):

```bash
python scripts/benchmark_planners.py --agents 20 --grid 10x10 --layers 1 --trials 10 --seed 0
python scripts/benchmark_planners.py --agents 20 --grid 10x10 --trials 10 --out results.csv
```

## Simulation sweep

```bash
python scripts/experiment_system.py --grid 12x12 --sectors 1x2 --ticks 50 --seeds 5 \\
  --arrival-rate 0.2 --out results/sweep.csv
```

Compares registry solvers (`astar`, `prioritized`, `cbs`) over seeds. Demand is Poisson per sector.

Metrics: submitted, completed, rejected, mean delay, rejection rate, handovers, solver time.

## Path playback (pygame)

Visualizer is **`scripts/playback.py`** (`run_playback(grid, requests, plans)`) — separate from the benchmark. Use `--playback` to open it on the last trial.

```bash
python scripts/benchmark_planners.py --agents 12 --grid 10x10 --seed 0 --playback
```

Controls: `SPACE` pause, `←`/`→` step, `N` next planner, `H` hide/hold finished, `R` reset, `ESC` quit.
