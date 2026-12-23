"""Entry point alias (`python -m evals.run_phase2`) for Phase 2 evaluations."""

from __future__ import annotations

from evals.phase2_evals import run_phase2_evals

if __name__ == "__main__":
    print(run_phase2_evals())
