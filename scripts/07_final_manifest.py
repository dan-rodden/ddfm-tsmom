"""Step 7: record the submitted state -> report/final_submission_manifest.txt.

SHA-256 of the final code, tests, settings, reference files (the published numbers in
configs/paper_reference.csv and the frozen series in tests/reference), the specification, the
paper-vs-replication files and every numerical result (all CSV files under results/).  The
Gate 1 and Gate 2 manifests (report/extension_manifest_*.txt) are separate files and are not
touched; their own hashes are listed here so that a later change to them would show.

Usage:  uv run scripts/07_final_manifest.py        (after `make reproduce`)
"""
import hashlib
import json

from tsmom.config import load_config
from tsmom.paths import ROOT

CODE = ("src/tsmom/*.py", "scripts/*.py", "tests/*.py", "Makefile", "pyproject.toml", "uv.lock")
SETTINGS_FILES = ("configs/config.defaults.yaml", "configs/*.csv")
REFERENCE = ("configs/paper_reference.csv", "tests/reference/*.csv")
DOCUMENTS = ("report/extension_specification.md", "report/paper_vs_replication.csv", "report/paper_vs_replication.md",
             "report/checkpoint1_response.md", "report/presentation_sources.md", "report/checkpoint1_evolution.md",
             "report/presentation_equations.tex", "report/checkpoint1_file_inventory.csv", "report/chart_inventory.csv",
             "report/deck_number_trace.csv", "report/deck_chart_data.csv", "report/slide_values.csv")
DELIVERED = ("report/TSMOM_Repository_Guide.pdf", "report/TSMOM_Repository_Guide_Appendix.pdf", "report/Time_Series_Momentum_Replication_and_Extension.pptx", "report/dashboard.html", "report/slides/*.jpg")
EARLIER = ("report/extension_manifest_through_*.txt",)
SETTINGS = ("sample", "universe_rules", "volatility", "signal", "roll", "extension", "costs")


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def hashed(patterns) -> list[str]:
    files = sorted({p for pattern in patterns for p in ROOT.glob(pattern) if p.is_file()})
    return [f"{sha(p.read_bytes())}  {p.relative_to(ROOT).as_posix()}" for p in files]


def main() -> None:
    cfg = load_config()
    settings = json.dumps({k: cfg[k] for k in SETTINGS}, sort_keys=True)
    code, config, reference, documents = hashed(CODE), hashed(SETTINGS_FILES), hashed(REFERENCE), hashed(DOCUMENTS)
    results = hashed(("results/**/*.csv",))
    combined = sha("\n".join(code + config + reference + documents + results).encode() + settings.encode())
    lines = ["Final submission manifest", "",
             f"strategies evaluated through {cfg['extension']['evaluate_through'][:7]}",
             f"combined hash of code, settings, reference files, documents and numerical results: {combined}", "",
             f"settings as read by the code ({sha(settings.encode())}):", settings, "",
             "code and tests:", *code, "",
             "settings files:", *config, "",
             "reference files (published numbers; frozen replication series):", *reference, "",
             "specification, paper-vs-replication files, Checkpoint 1 response, presentation sources, guide companion tables:", *documents, "",
             f"numerical results ({len(results)} CSV files; the last digit can differ on another machine):", *results, "",
             "earlier manifests, kept unchanged (not part of the combined hash):", *hashed(EARLIER), "",
             "the guide and its appendix, the final deck as presented, the dashboard copy and the slide pictures (not part of the combined hash):", *hashed(DELIVERED), "",
             "README.md, the walkthrough, the run log and the verification report are not part of the combined hash:",
             "they describe this manifest.  The guide PDFs are listed above but kept out of the combined hash because a",
             "reprint changes its bytes without changing its content.", ""]
    out = ROOT / "report" / "final_submission_manifest.txt"
    out.write_text("\n".join(lines), encoding="utf-8")
    print(f"combined hash {combined}\n{len(code)} code files, {len(results)} result files\nwritten to {out}")


if __name__ == "__main__":
    main()
