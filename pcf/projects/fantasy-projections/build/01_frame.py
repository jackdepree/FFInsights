"""Build the player-game frame through the gateway."""

from common import READ, SEASONS, save
from pcf.products.fantasy_projections import frame, sources

gw = sources.gateway(READ)
built = frame.build(sources.view(gw), gw.calendar, SEASONS)
save(built.frame, "frame")
print(built.frame.shape, "played", built.frame["y"].is_not_null().sum(), "late", built.dropped)
