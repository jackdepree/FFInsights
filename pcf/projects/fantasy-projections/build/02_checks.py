"""The scramble check on real data: inputs of games before a cutoff are the same after everything
later is scrambled (or deleted)."""

from datetime import UTC, datetime

from common import READ
from pcf.products.fantasy_projections import checks, sources

gw = sources.gateway(READ)
failed = False
for cutoff in (datetime(2022, 10, 15, 16, tzinfo=UTC), datetime(2024, 11, 16, 17, tzinfo=UTC)):
    for mode in ("scramble", "delete"):
        diff = checks.scramble_check(gw, cutoff, [2019, 2020, 2021, 2022, 2023, 2024], mode)
        failed |= bool(diff)
        print(cutoff.date(), mode, diff or "same", flush=True)
print("FAILED" if failed else "passed")
