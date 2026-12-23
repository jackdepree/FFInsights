"""H295 again: his own Questionable tag, with 'no tag' as 0 (try 14 left it blank, which hid the tag). Written direction: under."""
import polars as pl
c = pl.col

def forecast(past, now):
    return now.select("gsis_id", "game_id", "stat", f=(c("report_status").fill_null("none") == "Questionable").cast(pl.Float64))
