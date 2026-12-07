"""The ledger's heartbeat (live-experts round 2, decision 0084): every scheduled run leaves a record
in `pcf-data`, whether it wrote forecasts, had nothing due or failed. So a missed run shows as a
gap that can be counted, and a run that died shows as a start with no end.

Two one-line JSON files per run, each written once: `<stamp>_<label>.start.json`, pushed before any
work, and `<stamp>_<label>.json` at the end. They live in `ledger/heartbeat/<season>/` beside the
run folders (`ledger.read` only reads folders holding `run.json`). Test heartbeats go under
`replay/test-heartbeat/`, never into the real record.

A heartbeat never stops a run: a push that fails is logged and the commit goes with the next push.
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from pcf.config import get_config
from pcf.core import ledger
from pcf.core.log import get_logger

log = get_logger(__name__)

PUSH_ATTEMPTS = 3
RETRY_SECONDS = 20


def folder(season: int, record: str = "live", clone: Path | None = None) -> Path:
    base = clone or get_config().ledger_clone
    if record == "live":
        return base / "ledger" / "heartbeat" / str(season)
    if record == "test":
        return base / "replay" / "test-heartbeat" / str(season)
    raise ValueError(f"a heartbeat's record is 'live' or 'test', not {record!r}")


def send(paths: list[Path], message: str, clone: Path | None = None) -> bool:
    """Push the given files or folders to pcf-data, trying a few times. Never raises."""
    for attempt in range(1, PUSH_ATTEMPTS + 1):
        try:
            ledger.push(paths, message, clone)
            return True
        except Exception as err:  # no network, a locked index: the run goes on
            log.warning("push failed (%s of %s): %s", attempt, PUSH_ATTEMPTS, err)
            if attempt < PUSH_ATTEMPTS:
                time.sleep(RETRY_SECONDS)
    return False


@dataclass
class Heartbeat:
    start_file: Path
    end_file: Path
    started: datetime
    clone: Path | None
    push: bool
    ended: bool = False

    def end(self, **details: Any) -> bool:
        """Write and push the run's closing line. Safe to call once; returns whether it went."""
        if self.ended:
            return False
        self.ended = True
        body = {
            "started": self.started.isoformat(),
            "ended": datetime.now(UTC).isoformat(),
            **details,
        }
        try:
            _write(self.end_file, body)
        except OSError as err:
            log.warning("could not write the heartbeat: %s", err)
            return False
        if not self.push:
            return True
        message = f"heartbeat {self.end_file.stem}"
        return send([self.end_file], message, self.clone)


def _write(path: Path, body: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as f:
        f.write(json.dumps(body, default=str) + "\n")


def start(
    season: int,
    label: str,
    started: datetime | None = None,
    record: str = "live",
    clone: Path | None = None,
    push: bool = True,
    **details: Any,
) -> Heartbeat:
    """Write (and push) the run's opening line."""
    started = (started or datetime.now(UTC)).astimezone(UTC)
    where = folder(season, record, clone)
    name = f"{ledger.stamp(started)}_{label}"
    beat = Heartbeat(where / f"{name}.start.json", where / f"{name}.json", started, clone, push)
    try:
        if push:
            ledger.ensure_clone(clone)
        _write(beat.start_file, {"started": started.isoformat(), "label": label, **details})
        if push:
            send([beat.start_file], f"heartbeat start {name}", clone)
    except Exception as err:  # the forecasts matter more than the heartbeat
        log.warning("heartbeat start failed: %s", err)
    return beat


def read(season: int, record: str = "live", clone: Path | None = None) -> list[dict[str, Any]]:
    """One record per run that started: its start line, joined with its end line if it has one
    (`finished`)."""
    out = []
    for path in sorted(folder(season, record, clone).glob("*.start.json")):
        body = json.loads(path.read_text(encoding="utf-8"))
        end = path.with_name(path.name.removesuffix(".start.json") + ".json")
        if end.exists():
            body.update(json.loads(end.read_text(encoding="utf-8")))
        out.append({**body, "run": end.stem, "finished": end.exists()})
    return out
