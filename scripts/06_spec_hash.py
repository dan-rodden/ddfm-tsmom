"""Step 6: record exactly what was run -> report/extension_manifest_through_<gate>.txt.

Writes the SHA-256 of every source, test and settings file, of the extension specification,
of the extension settings as the code reads them (so a local override in config.yaml would
show), and of the extension result tables.  Commit the manifest with the code before opening
the gate: it shows the method was fixed before the 2010-2024 results existed.

Usage:  uv run scripts/06_spec_hash.py [label]     # a label is added to the file name, so an
                                                    # earlier manifest for the same gate is kept
"""
import hashlib
import json
import sys

from tsmom.config import load_config
from tsmom.extension import OUT
from tsmom.paths import ROOT
from tsmom.robustness import OUT as DIAGNOSTICS

CODE = ("src/tsmom/*.py", "scripts/*.py", "tests/*.py", "tests/reference/*.csv", "configs/config.defaults.yaml",
        "configs/*.csv", "Makefile", "pyproject.toml", "uv.lock", "report/extension_specification.md")
SETTINGS = ("sample", "universe_rules", "volatility", "signal", "roll", "extension", "costs")


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main() -> None:
    cfg = load_config()
    gate = cfg["extension"]["evaluate_through"][:7]
    code = [(p.relative_to(ROOT).as_posix(), sha(p.read_bytes())) for pattern in CODE for p in sorted(ROOT.glob(pattern))]
    settings = json.dumps({k: cfg[k] for k in SETTINGS}, sort_keys=True)
    results = [(p.relative_to(ROOT).as_posix(), sha(p.read_bytes()))
               for p in sorted([*OUT.glob("*/*.csv"), *DIAGNOSTICS.glob("*.csv")])]
    combined = sha("\n".join(f"{h}  {name}" for name, h in code).encode() + settings.encode())
    lines = [f"Extension manifest, evaluated through {gate}", "",
             f"combined hash of code, specification and settings: {combined}", "",
             f"settings as read by the code ({sha(settings.encode())}):", settings, "",
             "code, tests, settings files and specification:", *[f"{h}  {name}" for name, h in code], "",
             "result tables and series (text files; the last digit can differ on another machine):",
             *[f"{h}  {name}" for name, h in results], ""]
    label = f"_{sys.argv[1]}" if len(sys.argv) > 1 else ""
    out = ROOT / "report" / f"extension_manifest_through_{gate}{label}.txt"
    out.write_text("\n".join(lines), encoding="utf-8")
    print(f"combined hash {combined}\nwritten to {out}")


if __name__ == "__main__":
    main()
