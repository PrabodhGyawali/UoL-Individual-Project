# UoL-Individual-Project

Implemented own grid to test solvers on.

Plan:

### Planners
- [x] Code Prioritized Planner
- [x] Benchmark existing planners
- [x] Code CBS
- [ ] Code PIBT

### UTM Simulation
- [ ] Simulate UTM Airspace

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

## Benchmarks

Compare Independent A*, Prioritised, and CBS (runtime, success, conflicts, path length, makespan):

```bash
python scripts/benchmark_planners.py --agents 20 --grid 10x10 --layers 1 --trials 10 --seed 0
python scripts/benchmark_planners.py --agents 20 --grid 10x10 --trials 10 --out results.csv
```

## Simulation sweep

```bash
python scripts/experiment_system.py --ticks 50 --seeds 5 --arrival-rate 0.5 --out results/sweep.csv
```

Compares A*, Prioritised, and CBS over seeds. Demand is Poisson (`arrival_rate` = expected plans per tick), optional OD distance band.

Metrics: submitted, completed, rejected, mean delay, rejection rate, mean path length.

- Failed authorizations are deferred (`requested_departure = now+1`) until `max_wait` then rejected.

## Path playback (pygame)

Visualizer is **`scripts/playback.py`** (`run_playback(grid, requests, plans)`) — separate from the benchmark. Use `--playback` to open it on the last trial.

```bash
python scripts/benchmark_planners.py --agents 12 --grid 10x10 --seed 0 --playback
```

Controls: `SPACE` pause, `←`/`→` step, `N` next planner, `H` hide/hold finished, `R` reset, `ESC` quit.
