"""Checkpoint 1 audit: what can be measured on two builds of the repository with one definition.

`build_diagnostics` reads only files that `make build` writes (data/processed and
data/interim) and the WRDS contract dates in data/raw, so the same function measures the
Checkpoint 1 submission's own build and the current one.  `baseline_files` lists a tree with
its SHA-256 and the object id Git would give each file.

Used by scripts/09_checkpoint1_audit.py; nothing here is part of `make reproduce`.
"""
from __future__ import annotations

import hashlib
from pathlib import Path

import pandas as pd

from tsmom import futures
from tsmom.config import load_config, load_contrcodes

SKIP_PARTS = {".venv", "__pycache__", ".pytest_cache", ".ruff_cache", ".git", "__MACOSX"}


def listed(root: Path) -> list[Path]:
    """Files of a repository tree, without caches, virtual environments and macOS metadata."""
    keep = []
    for p in sorted(root.rglob("*")):
        rel = p.relative_to(root)
        if p.is_file() and not (SKIP_PARTS & set(rel.parts)) and not any(part.endswith(".egg-info") for part in rel.parts) and p.name != ".DS_Store":
            keep.append(rel)
    return keep


def git_blob_sha1(data: bytes) -> str:
    """The object id Git assigns to a file with these bytes."""
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def baseline_files(root: Path) -> pd.DataFrame:
    rows = []
    for rel in listed(root):
        data = (root / rel).read_bytes()
        rows.append({"path": rel.as_posix(), "bytes": len(data), "git_blob_sha1": git_blob_sha1(data), "sha256": hashlib.sha256(data).hexdigest()})
    return pd.DataFrame(rows)


def ignored_by_gitignore(path: str) -> bool:
    """The repository's .gitignore, for the paths an inventory lists: everything under results/
    and under data/raw, data/interim and data/processed except .gitkeep files."""
    parts = path.split("/")
    if parts[-1] == ".gitkeep":
        return False
    return parts[0] == "results" and len(parts) > 2 or parts[0] == "data" and len(parts) > 2 and parts[1] in ("raw", "interim", "processed")


def wrds_contract_dates(cfg: dict | None = None) -> pd.DataFrame:
    """futcode -> delivery month (as a month count), last trading day and first notice day exactly
    as WRDS gives them (no override, no fill), for every contract code in contrcodes.csv."""
    codes = load_contrcodes(cfg or load_config())["ContrCode"].dropna().astype(int).unique()
    info = pd.concat([futures.load_contract_info(int(c))[["futcode", "contrdate", "lasttrddate", "firstnoticedate"]] for c in codes])
    info["futcode"] = info["futcode"].astype(int)
    info["firstnoticedate"] = pd.to_datetime(info["firstnoticedate"])
    info["delivery"] = [y * 12 + m for y, m in info["contrdate"].map(futures.parse_contrdate)]
    return info.drop_duplicates("futcode").set_index("futcode")


def build_diagnostics(processed: Path, dates: pd.DataFrame, start: str = "1985-01-01", end: str = "2009-12-31", common: list[str] | None = None) -> dict:
    """Counts on one build over [start, end], from the contract behind each daily return
    (held_contract.parquet where daily_returns.parquet has a return).  `common` restricts the
    counts to a fixed list of instruments so that builds with different universes compare.

    A roll is two consecutive returns of an instrument that come from different contracts; it
    is backward when the new contract delivers earlier, and a jump when it delivers more than
    12 months later.  A one-day substitution is a contract that supplies one return between
    two returns of the same other contract."""
    daily = pd.read_parquet(processed / "daily_returns.parquet").loc[start:end]
    monthly = pd.read_parquet(processed / "monthly_returns.parquet").loc[start:end]
    held = pd.read_parquet(processed / "held_contract.parquet").loc[start:end]
    names = list(daily.columns) if common is None else [c for c in common if c in daily.columns]
    rolls = backward = jumps = one_day = past_expiry = on_notice = with_notice = 0
    for name in names:
        h = held[name][daily[name].notna()].dropna().astype(int)          # the contract behind each return
        v = h.to_numpy()
        change = v[1:] != v[:-1]
        step = dates["delivery"].reindex(v[1:][change]).to_numpy() - dates["delivery"].reindex(v[:-1][change]).to_numpy()
        rolls, backward, jumps = rolls + int(change.sum()), backward + int((step < 0).sum()), jumps + int((step > 12).sum())
        one_day += int(((v[1:-1] != v[:-2]) & (v[:-2] == v[2:])).sum())
        last_day = h.groupby(h).apply(lambda s: s.index.max())
        d = dates.reindex(last_day.index)
        past_expiry += int((last_day > d["lasttrddate"]).sum())
        deliverable = d["firstnoticedate"] < d["lasttrddate"]
        with_notice += int(deliverable.sum())
        on_notice += int((last_day[deliverable] >= d.loc[deliverable, "firstnoticedate"]).sum())
    return {"instruments": daily.shape[1], "return_days": int(daily[names].notna().sum().sum()), "instrument_months": int(monthly[names].notna().sum().sum()),
            "rolls": rolls, "rolls_backward": backward, "rolls_over_12_months": jumps, "one_day_substitutions": one_day,
            "returns_at_or_below_minus_50pct": int((daily <= -0.5).sum().sum()), "contracts_with_first_notice_day": with_notice,
            "contracts_held_on_or_after_first_notice": on_notice, "contracts_held_past_wrds_last_trading_day": past_expiry}


def archive_record(archive: Path, baseline: pd.DataFrame) -> dict:
    """One ZIP of the submission: its own SHA-256, and whether its files are the baseline's (same paths, same contents)."""
    import zipfile

    want = baseline.set_index("path")["sha256"]
    with zipfile.ZipFile(archive) as z:
        members = [i for i in z.infolist() if not i.is_dir() and not i.filename.startswith("__MACOSX") and not i.filename.endswith(".DS_Store")
                   and "__pycache__" not in i.filename and ".egg-info" not in i.filename]
        got = {i.filename.split("/", 1)[1]: hashlib.sha256(z.read(i)).hexdigest() for i in members}
        dates = sorted(f"{i.date_time[0]:04d}-{i.date_time[1]:02d}-{i.date_time[2]:02d}" for i in members)
    return {"archive": archive.name, "bytes": archive.stat().st_size, "sha256": hashlib.sha256(archive.read_bytes()).hexdigest(), "files": len(got),
            "files_identical_to_baseline": sum(got.get(p) == h for p, h in want.items()), "files_not_in_baseline": len(set(got) - set(want.index)),
            "earliest_file_date": dates[0], "latest_file_date": dates[-1]}
