"""Step 6 of LINK_RULES.md: open the sealed values once and score the frozen forecasts. No refit.

`--dry` runs the whole thing on made-up values and opens no sealed file. The check-era file is
never read (its bytes are hashed with the rest, nothing more).

The verdict (METHOD.md): on final links that are not excluded and not near-copies, ridge's
weighted squared error beats zero, the average and the smart rule, each with its 95% interval
clear of zero (families drawn at both ends, 2,000 times), and no shuffled copy of ridge gains as
much over the smart rule. Everything else written here is a reading."""
from __future__ import annotations

import hashlib
import io
import subprocess
import sys
from pathlib import Path

import numpy as np
import polars as pl

import link_models as M
import link_spec
from link_tune import family_interval

c = pl.col
HERE = Path(__file__).resolve().parent
SEALED = HERE / "sealed"
FROZEN = "e19bed35:pcf/projects/maps/chains/link_model/forecasts.parquet"
KEYS = M.KEYS
CHOSEN = "ridge"
RIVALS = ["zero", "average", "smart"]
COPIES = 19


def check_hashes() -> None:
    for line in (SEALED / "SHA256.txt").read_text(encoding="utf-8").split("\n"):
        if line:
            digest, name = line.split()
            assert hashlib.sha256((SEALED / name).read_bytes()).hexdigest() == digest, name
    print("sealed hashes match")


def frozen() -> pl.DataFrame:
    raw = subprocess.run(["git", "show", FROZEN], cwd=HERE, capture_output=True,
                         check=True).stdout
    return pl.read_parquet(io.BytesIO(raw))


def joined(forecasts: pl.DataFrame, part: str, dry: bool) -> pl.DataFrame:
    """The part's counted links (not excluded, not a near-copy, not a claim) with their values;
    for part "ceo", the claims."""
    flag = "claim" if part == "ceo" else ""
    want = forecasts.filter((c("part") == part) & (c("ceo") == flag))
    if dry:
        rng = np.random.default_rng(1)
        values = want.select(*KEYS, "excluded").with_columns(
            r=pl.Series(rng.normal(0, 0.1, want.height)),
            se=pl.Series(rng.uniform(0.02, 0.1, want.height)), n=pl.lit(100))
    else:
        values = pl.read_parquet(SEALED / f"{part}_values.parquet").filter(
            c("ceo") == flag).select(*KEYS, "excluded", "r", "se", "n")
    out = want.join(values, on=KEYS, how="inner", suffix="_v", maintain_order="left")
    assert out.height == want.height == values.height, (part, out.height, want.height,
                                                        values.height)
    assert (out["excluded"] == out["excluded_v"]).all()
    return out if part == "ceo" else out.filter(c("excluded") == 0)


def error(rows: pl.DataFrame, column: str) -> float:
    return M.score(rows[column].to_numpy(), rows["r"].to_numpy(), rows["se"].to_numpy())


def floor(rows: pl.DataFrame) -> float:
    se = rows["se"].to_numpy()
    return float(np.sum(M.weights(se) * se**2) / np.sum(M.weights(se)))


def gain(rows: pl.DataFrame, rival: str, model: str) -> tuple[float, float, float]:
    """Rival's error less the model's: positive means the model is better."""
    return family_interval(rows[rival].to_numpy(), rows[model].to_numpy(), rows)


def score_set(part: str, rows: pl.DataFrame) -> tuple[list[dict], list[dict], list[dict]]:
    noise = floor(rows)
    removable = error(rows, "zero") - noise
    models = [*RIVALS, *M.LADDER]
    errors = [dict(set=part, model=m, links=rows.height, error=error(rows, m), noise_floor=noise,
                   share_removed=(error(rows, "zero") - error(rows, m)) / removable)
              for m in models]
    pairs = [(rival, CHOSEN) for rival in RIVALS]
    pairs += [("smart", m) for m in M.LADDER if m != CHOSEN]
    pairs += [("zero", "smart"), ("average", "smart")]
    gains = []
    for rival, model in pairs:
        g, lo, hi = gain(rows, rival, model)
        row = dict(set=part, model=model, against=rival, gain=g, lo=lo, hi=hi,
                   copies_gaining_as_much=None, copies_mean_gain=None, copies_best_gain=None)
        if rival == "smart" and model in M.LADDER:
            base = error(rows, "smart")
            copies = [base - error(rows, f"{model}_shuffle{s:02d}")
                      for s in range(1, COPIES + 1)]
            row.update(copies_gaining_as_much=sum(x >= g for x in copies),
                       copies_mean_gain=float(np.mean(copies)),
                       copies_best_gain=float(np.max(copies)))
        gains.append(row)
    positions = []
    for pos in M.POSITIONS:
        at = rows.filter(c("position") == pos)
        if at.height:
            positions.append(dict(set=part, position=pos, links=at.height, noise_floor=floor(at),
                                  **{m: error(at, m) for m in models}))
    return errors, gains, positions


def refits(part: str, rows: pl.DataFrame) -> list[dict]:
    out = []
    for share in (10, 30, 100):
        for model in (CHOSEN, "smart"):
            cols = [model] if share == 100 else [f"{model}_share{share}_draw{d}"
                                                 for d in range(5)]
            errs = [error(rows, k) for k in cols]
            out.append(dict(set=part, share=share, model=model, draws=len(cols),
                            error=float(np.mean(errs)), lowest=float(np.min(errs)),
                            highest=float(np.max(errs))))
    return out


def claims(rows: pl.DataFrame) -> pl.DataFrame:
    names = {(a, b): h for h, a, b in link_spec.CLAIMS}
    return pl.DataFrame([dict(
        claim=names[(x["a"], x["b"])], position=x["position"], pairs=x["n"],
        measured=x["r"], lo=x["r"] - 1.96 * x["se"], hi=x["r"] + 1.96 * x["se"],
        smart=x["smart"], ridge=x["ridge"]) for x in rows.iter_rows(named=True)]
    ).sort("claim", "position")


def main(dry: bool) -> None:
    out = HERE / "_cache" / "dry" if dry else HERE
    out.mkdir(parents=True, exist_ok=True)
    assert dry or not (HERE / "score_gains.csv").exists(), "already scored: open once"
    check_hashes()
    forecasts = frozen()
    errors, gains, positions, shares = [], [], [], []
    sets = {part: joined(forecasts, part, dry) for part in ("final", "half")}
    ceo = joined(forecasts, "ceo", dry)
    for part, rows in sets.items():
        e, g, p = score_set(part, rows)
        errors += e
        gains += g
        positions += p
        shares += refits(part, rows)

    tables = {"score_errors": pl.DataFrame(errors), "score_gains": pl.DataFrame(
        gains, infer_schema_length=None), "score_positions": pl.DataFrame(positions),
        "score_refits": pl.DataFrame(shares), "score_claims": claims(ceo)}
    for name, t in tables.items():
        t.write_csv(out / f"{name}.csv", float_precision=6)
        print(f"\n== {name}{' (DRY, made-up values)' if dry else ''}")
        with pl.Config(tbl_rows=40, tbl_cols=20, tbl_width_chars=220, fmt_str_lengths=40,
                       float_precision=5):
            print(t)

    final = [g for g in gains if g["set"] == "final" and g["model"] == CHOSEN]
    beats = {g["against"]: g["lo"] > 0 for g in final}
    copies = next(g["copies_gaining_as_much"] for g in final if g["against"] == "smart")
    print("\nVERDICT: beats", beats, "| copies gaining as much:", copies, "of", COPIES, "|",
          "PASS" if all(beats.values()) and copies == 0 else "FAIL")


if __name__ == "__main__":
    main("--dry" in sys.argv[1:])
