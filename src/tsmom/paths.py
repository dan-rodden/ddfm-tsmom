"""Project-relative paths.  Nothing in the package uses an absolute path.

ROOT is the folder that holds pyproject.toml, found by walking up from this file, so the
same paths resolve from a script, a test, or a notebook started in any sub-folder.
"""
from pathlib import Path

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "pyproject.toml").exists())

CONFIG_DIR = ROOT / "configs"
CONFIG_FILE = CONFIG_DIR / "config.yaml"

DATA_DIR = ROOT / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
INTERIM_DATA_DIR = DATA_DIR / "interim"
PROCESSED_DATA_DIR = DATA_DIR / "processed"

RAW_CONTRACTS_DIR = RAW_DATA_DIR / "datastream"      # one parquet per contrcode, straight from WRDS
RAW_BENCHMARKS_DIR = RAW_DATA_DIR / "benchmarks"     # AQR TSMOM factors, Ken French factors

RESULTS_DIR = ROOT / "results"
REPLICATION_TABLES = RESULTS_DIR / "replication" / "tables"
REPLICATION_FIGURES = RESULTS_DIR / "replication" / "figures"
EXTENSION_TABLES = RESULTS_DIR / "extension" / "tables"
EXTENSION_FIGURES = RESULTS_DIR / "extension" / "figures"


def ensure_dirs() -> None:
    """Create every output folder the pipeline writes to (data/ and results/ are git-ignored)."""
    for d in (RAW_CONTRACTS_DIR, RAW_BENCHMARKS_DIR, INTERIM_DATA_DIR, PROCESSED_DATA_DIR,
              REPLICATION_TABLES, REPLICATION_FIGURES, EXTENSION_TABLES, EXTENSION_FIGURES):
        d.mkdir(parents=True, exist_ok=True)
