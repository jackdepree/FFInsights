"""player-opportunity's rest of season (see `player_opportunity`)."""

from __future__ import annotations

from functools import partial

from pcf.validation.adapters import common as A
from pcf.validation.adapters import player_opportunity as P

forecast = partial(A.run_forecast, partial(P.build, "ros"))
replay = partial(A.run_replay, partial(P.build, "ros"))
