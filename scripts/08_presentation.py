"""Step 6: the presentation's numbers, tables and figure list, each traced to a result file
-> results/presentation/ and report/checkpoint1_evolution.md.

Run after `make replicate` and `make extend`.  It reads result files only, so it also runs on
the submission copy without the licensed data.

Usage:  uv run scripts/08_presentation.py
"""
from tsmom.presentation import run_presentation

if __name__ == "__main__":
    run_presentation()
