# UoL-Individual-Project

A simulation of UAS Traffic Management (UTM) via a cellular network of
independent Airspace Service Providers (ASPs). Each ASP owns a rectangular
sector of a 3D grid airspace (x, y, altitude layer), authorizes flight plans
submitted within its sector using a pluggable Multi-Agent Pathfinding (MAPF)
solver, and hands off agents to neighboring ASPs as they cross sector
boundaries.

## Install

```
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Run a scenario

```
python scripts/run_simulation.py --scenario scenarios/example_2sector.yaml
python scripts/run_simulation.py --scenario scenarios/example_2sector.yaml --solver cbs --steps 100
```

## Visualize a run

```
python scripts/visualize.py --scenario scenarios/example_2sector.yaml
```

## Benchmark planners / run the full-system demand sweep

```
python scripts/benchmark_planners.py --agents 12 --grid 12x12 --trials 20
python scripts/experiment_system.py --sweep all --seeds 20 --out-dir results
```

Optional: pygame playback of the last offline benchmark trial's paths:

```
python scripts/benchmark_planners.py --agents 12 --grid 10x10 --seed 0 --playback
```
