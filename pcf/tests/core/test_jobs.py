"""The job pool: a crash, a hang and the whole run's deadline are each reported, and the other jobs
still finish."""

import sys

from pcf.core import jobs


def job(tmp_path, name, code, limit=30.0):
    return jobs.Job(name, [sys.executable, "-c", code], limit, tmp_path / name / "job.log")


def statuses(results):
    return {r.job.name: r.status for r in results}


def test_a_crash_and_a_hang_leave_the_others_running(tmp_path):
    seen = []
    results = jobs.run(
        [
            job(tmp_path, "crash", "raise SystemExit('boom')"),
            job(tmp_path, "hang", "import time; time.sleep(600)", limit=2.0),
            job(tmp_path, "fine", "print('hello')"),
            job(tmp_path, "later", "print('also')"),
        ],
        workers=2,
        done=lambda r: seen.append(r.job.name),
    )
    assert statuses(results) == {
        "crash": jobs.CRASHED,
        "hang": jobs.OVERRUN,
        "fine": jobs.OK,
        "later": jobs.OK,
    }
    assert sorted(seen) == ["crash", "fine", "hang", "later"]
    by = {r.job.name: r for r in results}
    assert "boom" in by["crash"].error and "limit" in by["hang"].error
    assert by["hang"].seconds < 60


def test_the_deadline_stops_what_runs_and_skips_the_rest(tmp_path):
    results = jobs.run(
        [job(tmp_path, "long", "import time; time.sleep(600)"), job(tmp_path, "next", "pass")],
        workers=1,
        done=lambda r: None,
        deadline=2.0,
    )
    assert statuses(results) == {"long": jobs.OVERRUN, "next": jobs.NOT_RUN}


def test_a_failure_while_saving_fails_that_job_only(tmp_path):
    def done(r):
        if r.job.name == "a" and r.status == jobs.OK:
            raise ValueError("refused")

    results = jobs.run(
        [job(tmp_path, "a", "pass"), job(tmp_path, "b", "pass")], workers=2, done=done
    )
    assert statuses(results) == {"a": jobs.CRASHED, "b": jobs.OK}


def test_each_job_is_limited_to_its_share_of_the_cores(tmp_path):
    code = "import os; print(os.environ['POLARS_MAX_THREADS'])"
    [r] = jobs.run([job(tmp_path, "t", code)], workers=1000, done=lambda r: None)
    assert r.job.log.read_text().strip() == "1"


def test_keep_awake_can_be_entered_and_left():
    with jobs.keep_awake() as made:
        assert made in (True, False)


def test_a_job_waits_for_the_ones_it_comes_after(tmp_path):
    mark = tmp_path / "mark"
    first = job(tmp_path, "first", f"import time; time.sleep(1); open({str(mark)!r}, 'w')")
    second = job(tmp_path, "second", f"open({str(mark)!r})")  # fails unless first has finished
    second.after = ("first", "not-a-job-here")
    other = job(tmp_path, "other", "pass")
    order = []
    results = jobs.run([second, first, other], workers=3, done=lambda r: order.append(r.job.name))
    assert set(statuses(results).values()) == {jobs.OK}
    assert order.index("first") < order.index("second")


def test_jobs_waiting_on_each_other_are_reported(tmp_path):
    a, b = job(tmp_path, "a", "pass"), job(tmp_path, "b", "pass")
    a.after, b.after = ("b",), ("a",)
    results = jobs.run([a, b], workers=2, done=lambda r: None)
    assert statuses(results) == {"a": jobs.NOT_RUN, "b": jobs.NOT_RUN}
