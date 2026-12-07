"""Run many independent jobs as child processes, each with its own time limit (live-experts round 2,
decision 0084): a job that crashes or runs over is reported and the others carry on, because a hang
can only be stopped from outside the process that hangs.

Each job is a command; its output goes to its own log file (so a full pipe can never block it).
`run` starts them in the order given, up to `workers` at a time, and calls `done` once for each, in
the parent, as it finishes. A third job and every one after it also waits until the PC has the
memory the job is expected to need (counting what jobs just started haven't taken yet), so a busy PC
runs fewer at once instead of swapping. A job may name others it comes `after`: it starts once they
have finished, however they finished. Nothing football-specific lives here.
"""

from __future__ import annotations

import contextlib
import ctypes
import os
import subprocess
import sys
import time
from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass
from pathlib import Path

OK, CRASHED, OVERRUN, NOT_RUN = "ok", "crashed", "overrun", "not run"
POLL_SECONDS = 0.5
RAMP_SECONDS = 90  # how long a job takes to reach most of its memory
AT_ONCE = 2  # run this many whatever the memory says: Windows copes, and one at a time is slow
# Windows' SetThreadExecutionState flags: keep the system awake until told otherwise
_CONTINUOUS, _SYSTEM_REQUIRED = 0x80000000, 0x00000001
# The libraries that would each start a thread per core in every child at once
THREAD_VARIABLES = (
    "POLARS_MAX_THREADS",
    "OMP_NUM_THREADS",
    "OPENBLAS_NUM_THREADS",
    "MKL_NUM_THREADS",
)


@dataclass
class Job:
    name: str
    command: list[str]
    limit: float  # seconds
    log: Path
    memory: float = 0.0  # GB it's expected to need at its peak
    after: tuple[str, ...] = ()  # jobs that must have finished first


@dataclass
class Result:
    job: Job
    status: str  # OK, CRASHED, OVERRUN or NOT_RUN
    seconds: float
    error: str = ""


class _MemoryStatus(ctypes.Structure):
    _fields_ = [("length", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [
        (name, ctypes.c_ulonglong)
        for name in ("total", "available", "page", "page_free", "virtual", "virtual_free", "extra")
    ]


def available_memory() -> float:
    """GB of physical memory free now (infinite where it can't be asked)."""
    kernel32 = getattr(getattr(ctypes, "windll", None), "kernel32", None)
    status = _MemoryStatus(length=ctypes.sizeof(_MemoryStatus))
    if not kernel32 or not kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
        return float("inf")
    return status.available / 2**30


class _Counters(ctypes.Structure):
    _fields_ = [("cb", ctypes.c_ulong), ("faults", ctypes.c_ulong)] + [
        (name, ctypes.c_size_t)
        for name in ("peak", "working", "q1", "q2", "q3", "q4", "pagefile", "peak_pagefile")
    ]


def peak_memory() -> float | None:
    """GB at this process's largest, or None where it can't be asked."""
    windll = getattr(ctypes, "windll", None)
    if windll is None:
        return None
    counters = _Counters(cb=ctypes.sizeof(_Counters))
    windll.kernel32.GetCurrentProcess.restype = ctypes.c_void_p
    ask = windll.psapi.GetProcessMemoryInfo
    ask.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_ulong]
    if not ask(windll.kernel32.GetCurrentProcess(), ctypes.byref(counters), counters.cb):
        return None
    return counters.peak / 2**30


def tail(path: Path, lines: int = 15) -> str:
    try:
        return "\n".join(path.read_text(encoding="utf-8", errors="replace").splitlines()[-lines:])
    except OSError:
        return ""


def _kill(process: subprocess.Popen) -> None:
    """Stop a job and anything it started."""
    if sys.platform == "win32":
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(process.pid)], capture_output=True)
    process.kill()
    process.wait(timeout=60)


def run(
    jobs: Sequence[Job],
    workers: int,
    done: Callable[[Result], None],
    deadline: float | None = None,
    env: dict[str, str] | None = None,
) -> list[Result]:
    """Run `jobs`, `workers` at a time, in order (a job still waiting on its `after` lets later
    ones go first; a name that isn't one of `jobs` counts as finished). `deadline` (seconds from
    now) bounds the whole set: past it, running jobs are stopped and the rest aren't started, so
    the caller still gets to write its record. `done` is called for every job; an error in it
    fails only that job."""
    environment = {**os.environ, **(env or {})}
    threads = str(max(1, (os.cpu_count() or workers) // workers))
    for name in THREAD_VARIABLES:
        environment.setdefault(name, threads)
    start = time.monotonic()
    waiting = list(jobs)
    running: list[tuple[Job, subprocess.Popen, float, object]] = []
    results: list[Result] = []

    def finish(result: Result) -> None:
        try:
            done(result)
        except Exception as err:  # the caller's handling of one job mustn't lose the others
            result = Result(result.job, CRASHED, result.seconds, f"saving it failed: {err!r}")
            done(result)
        results.append(result)

    while waiting or running:
        late = deadline is not None and time.monotonic() - start > deadline
        while waiting and len(running) < workers and not late:
            unfinished = {job.name for job in waiting} | {job.name for job, *_ in running}
            job = next((j for j in waiting if not unfinished.intersection(j.after)), None)
            if job is None:
                if not running:  # nothing can ever start: jobs waiting on each other
                    for stuck in waiting:
                        finish(Result(stuck, NOT_RUN, 0.0, "waits on a job that waits on it"))
                    waiting = []
                break
            now = time.monotonic()
            ramping = sum(j.memory for j, _, began, _ in running if now - began < RAMP_SECONDS)
            if len(running) >= AT_ONCE and available_memory() - ramping < job.memory:
                break  # not enough free memory for another at once
            waiting.remove(job)
            job.log.parent.mkdir(parents=True, exist_ok=True)
            handle = job.log.open("wb")
            try:
                process = subprocess.Popen(
                    job.command, stdout=handle, stderr=subprocess.STDOUT, env=environment
                )
            except OSError as err:
                handle.close()
                finish(Result(job, CRASHED, 0.0, f"could not start: {err!r}"))
                continue
            running.append((job, process, time.monotonic(), handle))
        for entry in list(running):
            job, process, began, handle = entry
            took = time.monotonic() - began
            code = process.poll()
            if code is None and took <= job.limit and not late:
                continue
            if code is None:
                _kill(process)
                why = (
                    "the whole run's deadline passed"
                    if late and took <= job.limit
                    else f"over its {job.limit / 60:.1f}-minute limit"
                )
                status, error = OVERRUN, why
            elif code:
                status, error = CRASHED, f"exit {code}\n{tail(job.log)}"
            else:
                status, error = OK, ""
            handle.close()
            running.remove(entry)
            finish(Result(job, status, took, error))
        if late:
            for job in waiting:
                finish(Result(job, NOT_RUN, 0.0, "the whole run's deadline passed"))
            waiting = []
        if running:
            time.sleep(POLL_SECONDS)
    return results


@contextlib.contextmanager
def keep_awake() -> Iterator[bool]:
    """Ask Windows not to sleep while the block runs. A PC woken for a task goes back to sleep
    after about two idle minutes unless something asks it to stay (it did on 2026-11-21, and a
    run on 2026-12-03 stopped as the PC went idle). It can't override the user choosing Sleep,
    closing a lid or an empty battery. Yields whether the request was made."""
    kernel32 = getattr(getattr(ctypes, "windll", None), "kernel32", None)
    made = bool(kernel32 and kernel32.SetThreadExecutionState(_CONTINUOUS | _SYSTEM_REQUIRED))
    try:
        yield made
    finally:
        if made:
            kernel32.SetThreadExecutionState(_CONTINUOUS)
