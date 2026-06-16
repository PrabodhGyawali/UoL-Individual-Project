from __future__ import annotations

from utm.solvers.base import Solver
from utm.solvers.cbs import CBSSolver
from utm.solvers.independent_astar import IndependentAstarSolver
from utm.solvers.prioritized import PrioritizedSolver

_REGISTRY: dict[str, type[Solver]] = {
    "astar": IndependentAstarSolver,
    "prioritized": PrioritizedSolver,
    "cbs": CBSSolver,
}


def build_solver(name: str, **kwargs) -> Solver:
    try:
        solver_cls = _REGISTRY[name]
    except KeyError:
        raise ValueError(f"unknown solver '{name}'; options: {sorted(_REGISTRY)}") from None
    return solver_cls(**kwargs)
