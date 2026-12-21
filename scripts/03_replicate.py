"""Step 3: reproduce Moskowitz-Ooi-Pedersen (2012) over the paper's sample -> results/replication/.

Reads data/processed/ (step 02) and data/raw/benchmarks/ (step 01).  Every exhibit is written
by tsmom.pipeline.run_sample; this script only picks the window from configs/config.yaml.

Usage:  uv run scripts/03_replicate.py
"""
from tsmom import comparison
from tsmom.config import load_config
from tsmom.paths import REPLICATION_FIGURES, REPLICATION_TABLES, ensure_dirs
from tsmom.pipeline import run_sample


def main() -> None:
    ensure_dirs()
    cfg = load_config()
    s = cfg["sample"]
    run_sample(s["replication_start"], s["replication_end"], REPLICATION_TABLES, REPLICATION_FIGURES,
               "replication", cfg)
    comparison.write(REPLICATION_TABLES)          # report/paper_vs_replication.csv and .md
    print(f"\nwritten to {REPLICATION_TABLES.parent}")


if __name__ == "__main__":
    main()
