"""Step 4: the extension -> results/extension/.

1. Strategies A-D (12-month sign; 12-month strength capped at 1 and at 2; five-horizon
   strength), gross and after the Baltas-Kosowski asset-class costs: tsmom.extension.
2. The paper's own exhibits rerun on 2010-2024 (the proposal's out-of-sample test of the
   original strategy): tsmom.pipeline.run_sample, the same code as step 3.
3. Diagnostics, separate from the primary test: do the paper's findings persist?  Factor and
   cross-sectional momentum regressions and a period-by-period summary: tsmom.robustness.
4. The comparison figures (PNG, PDF and their data) and the dashboard: tsmom.exhibits.
5. Supplementary diagnostics added after Gate 2 (asset-class contributions of strategy A,
   mean-return tests, the cumulative wealth and drawdown series behind existing figures, a
   count of Fig. 5): tsmom.supplementary.  They write to their own folder and change nothing
   in parts 1 to 4.

`extension.evaluate_through` in configs/config.defaults.yaml is a gate.  While it is
2009-12-31 nothing after December 2009 is computed: parts 1, 3 and 4 cover 1985-2009 only and
part 2 is skipped (part 5 follows the same periods).  Setting it to `sample.extension_end` runs all four on 2010-2024 as well.

Usage:  uv run scripts/04_extend.py
"""
import pandas as pd

from tsmom.config import load_config
from tsmom.exhibits import run_exhibits
from tsmom.extension import run_extension
from tsmom.paths import EXTENSION_FIGURES, EXTENSION_TABLES, RESULTS_DIR, ensure_dirs
from tsmom.pipeline import run_sample
from tsmom.robustness import run_robustness
from tsmom.supplementary import run_supplementary


def main() -> None:
    ensure_dirs()
    cfg = load_config()
    s = cfg["sample"]
    extension = run_extension(cfg)
    if pd.Timestamp(cfg["extension"]["evaluate_through"]) >= pd.Timestamp(s["extension_end"]):
        run_sample(s["extension_start"], s["extension_end"], EXTENSION_TABLES, EXTENSION_FIGURES,
                   "extension (out of sample)", cfg)
    else:
        print(f"\n  gate: evaluate_through = {cfg['extension']['evaluate_through']}; nothing after it was computed")
    diagnostics = run_robustness(cfg, extension["build"])
    run_exhibits(cfg, extension["build"], extension["tables"], diagnostics)
    run_supplementary(cfg, extension["build"])
    print(f"\nwritten to {RESULTS_DIR / 'extension'}")


if __name__ == "__main__":
    main()
