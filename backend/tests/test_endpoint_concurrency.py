"""The compute-heavy endpoints must stay `async def`.

pyswisseph runs roughly ten times slower on a worker thread than on the main thread.
FastAPI puts every sync `def` endpoint in a threadpool, so the whole API was paying
that penalty: the monthly forecast took 1.9 seconds over HTTP while the same work took
190 ms in-process. Declaring those endpoints `async def` runs them on the event loop
instead and the forecast drops to ~220 ms.

The threadpool bought nothing here anyway - the work is GIL-bound, so it was never
running in parallel, it was only running slower.

Account endpoints are deliberately NOT in this list. They do blocking database work,
which belongs in the threadpool rather than on the event loop.
"""
from __future__ import annotations

import inspect

import pytest

from backend.api import main

MUST_BE_ASYNC = [
    "chart", "forecast_monthly", "forecast_daily", "forecast_sade_sati",
    "rectify_birth_time", "match_charts", "numerology", "kp_chart", "ask",
]

MUST_STAY_SYNC = [
    "auth_magic_link", "auth_verify", "account_profiles",
    "account_save_profile", "account_export",
]


@pytest.mark.parametrize("name", MUST_BE_ASYNC)
def test_compute_endpoints_run_on_the_event_loop(name):
    handler = getattr(main, name)
    assert inspect.iscoroutinefunction(handler), (
        f"{name} must be `async def`. As a sync `def` FastAPI runs it in a threadpool, "
        f"where pyswisseph is ~10x slower - this endpoint would go from ~0.2s to ~2s."
    )


@pytest.mark.parametrize("name", MUST_STAY_SYNC)
def test_database_endpoints_stay_in_the_threadpool(name):
    handler = getattr(main, name)
    assert not inspect.iscoroutinefunction(handler), (
        f"{name} does blocking database work; as `async def` it would block the event "
        f"loop for every other request. It belongs in the threadpool."
    )


def test_the_threadpool_penalty_is_real_and_worth_this():
    """Guards the reasoning, not just the annotation: if pyswisseph ever stops being
    slower on a worker thread, this whole arrangement can be reconsidered."""
    import concurrent.futures as cf
    import statistics
    import time
    from datetime import datetime

    from backend.engine.chart import build_chart

    def once():
        start = time.perf_counter()
        build_chart(name="t", birth_local=datetime(1985, 12, 3, 19, 10),
                    latitude=28.6139, longitude=77.2090, timezone_name="Asia/Kolkata")
        return time.perf_counter() - start

    main_thread = statistics.median([once() for _ in range(5)])
    with cf.ThreadPoolExecutor(max_workers=1) as pool:
        worker_thread = statistics.median([pool.submit(once).result() for _ in range(5)])

    assert worker_thread > main_thread * 2, (
        f"worker thread {worker_thread*1000:.0f}ms vs main {main_thread*1000:.0f}ms - "
        f"the penalty has gone, so the async-def arrangement could be revisited"
    )
