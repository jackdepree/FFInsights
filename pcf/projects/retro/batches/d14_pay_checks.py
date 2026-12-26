"""D14: I1076 leak checks, added after the first result (not in the bets file): the contract table has
no signing date, so an extension signed in-season, after a good start, would leak the answer."""

# ruff: noqa: E501, I001

from __future__ import annotations

import polars as pl

from d14_common import Out, c, data_root
from d14_pay import coefs, contracts, sample

m, _, _ = sample()
R = Out("d14_pay_checks")


def show(label: str, x: pl.DataFrame) -> None:
    z = ((x["left"] - x["left"].mean()) / x["left"].std()).to_numpy()
    d = coefs(x, z, x["new_share"].to_numpy())
    R(f"  {label} (n {x.height}): {100*d[0]:+.2f} points a sd (90% {100*d[1]:+.2f} to {100*d[2]:+.2f})")


f = next((data_root() / "raw" / "nflverse" / "contracts").rglob("*.parquet"))
h = pl.scan_parquet(f).filter(c("gsis_id").is_in(m["gsis_id"].unique().implode())).select("gsis_id", "contract_history").collect()
h = h.explode("contract_history").unnest("contract_history").filter(c("year_signed") <= 2024).unique()
fa = h.filter(c("contract_type").is_in(["UFA", "SFA"])).select("gsis_id", season="year_signed", happ=c("apy"))
free = m.join(fa, on=["gsis_id", "season"]).filter((c("happ") - c("apy")).abs() < 0.01).unique(["gsis_id", "season"], keep="first", maintain_order=True)
R(f"I1076 checks on the {m.height} movers")
show("free-agent signings only (unrestricted or street), no extensions or tags", free)
n = contracts().join(m.select("gsis_id", "season", "team"), on=["gsis_id", "season", "team"], how="semi").group_by("gsis_id", "season").len()
show("movers with one contract with the new team that year", m.join(n.filter(c("len") == 1), on=["gsis_id", "season"], how="semi"))
show("cheap deals out (apy of 2m or more)", m.filter(c("apy") >= 2))
show("cheap deals only (under 2m)", m.filter(c("apy") < 2))
# the plain alternative: the pay itself, without removing what the past explains
lp = m["lpay"].to_numpy()
d = coefs(m, (lp - lp.mean()) / lp.std(), m["new_share"].to_numpy())
R(f"  the pay itself beside old share: {100*d[0]:+.2f} a sd ({100*d[1]:+.2f} to {100*d[2]:+.2f})")
R.save()
