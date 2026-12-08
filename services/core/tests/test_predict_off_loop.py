"""LightGBM predict takes 50-550 ms (baseline-fa.md, section 3): it must run off the event loop."""

import asyncio
import time
import uuid
from datetime import UTC, datetime, timedelta

import pandas as pd

from app.modules.insight.services import plans


async def test_measure_days_predicts_off_the_event_loop(monkeypatch):
    def slow_predict(bundle, x):
        time.sleep(0.2)
        return "predicted"

    async def tz(s, home_id):
        return "Asia/Ho_Chi_Minh"

    async def actual(s, home_id, lo, hi):
        return "actual"

    monkeypatch.setattr(plans, "predict", slow_predict)
    monkeypatch.setattr(plans, "_tz", tz)
    monkeypatch.setattr(plans, "hourly_actual", actual)
    monkeypatch.setattr(plans, "day_totals", lambda p, a, tz: {})
    ticks = 0

    async def ticker():
        nonlocal ticks
        while True:
            await asyncio.sleep(0.01)
            ticks += 1

    task = asyncio.create_task(ticker())
    x = pd.DataFrame(
        index=pd.DatetimeIndex([datetime.now(UTC), datetime.now(UTC) + timedelta(hours=1)])
    )
    await plans.measure_days(None, uuid.uuid4(), object(), x.index[0].date(), [], x.index[0], x)
    task.cancel()
    assert ticks >= 10  # a blocked loop would have ticked 0 or 1 times in the 0.2 s
