import re

import pytest

from notification_service.services.templates import (
    alert_nav_target,
    alert_text,
    weekly_summary_text,
    weekly_text,
)

CLOCK = re.compile(r"\d{1,2}[:h]\d{2}|\d{1,2} ?giờ|\bAM\b|\bPM\b")
AT = "2026-11-21T03:30:00+00:00"
MAILS = [
    ("device_on", {"device": "Ấm", "at": AT}),
    ("device_off", {"device": "Ấm", "at": AT}),
    ("device_high_power", {"device": "Ấm", "threshold": 2000, "value": 2400, "at": AT}),
    ("longer_than_usual", {"days": 3, "recent_min": 50, "usual_min": 30}),
    ("unexplained_load", {"minutes": 40, "watts": 300, "usual_w": 100}),
    ("standby_high", {"nights": 3, "recent_w": 90, "usual_w": 40}),
    ("device_long_run", {"device": "Ấm", "threshold": 90, "value": 95.0, "at": AT}),
    ("watch_hit", {"label": "Điện", "op": "gt", "threshold": 5, "unit": "kwh", "value": 6}),
    ("watch_broken", {"label": "Điện"}),
    ("usage_anomaly", {"start": AT, "excess_kwh": 2.0, "excess_vnd": 6000, "activity_ratio": 2}),
    ("tier_near", {"days": 2, "tier_no": 4, "from_kwh": 200, "price_per_kwh": 2900}),
    *[
        ("device_anomaly", {"signal": s, "value": 6, "usual": 1.5, "excess_vnd": 900, "at": AT})
        for s in ("long_run", "odd_hour", "denser", "daily")
    ],
]


@pytest.mark.parametrize(("kind", "payload"), MAILS)
def test_an_alert_text_names_no_clock_time(kind, payload):
    subject, body = alert_text(kind, payload, "Ấm")
    assert not CLOCK.search(subject + " " + body), (subject, body)


def test_watch_and_device_texts_keep_their_wording():
    on = alert_text("device_on", {"device": "Máy giặt"}, None)
    assert "Máy giặt" in on[0] and "bật" in on[0]
    again = alert_text(
        "watch_hit",
        {"label": "x", "op": "gt", "threshold": 10, "unit": "kwh", "value": 12, "repeat": True},
        None,
    )
    assert "đã tắt" not in again[1] and "12,0 kWh" in again[1]
    tier = next(p for k, p in MAILS if k == "tier_near")
    s, b = alert_text("tier_near", tier, None)
    assert s == "Kỳ này khoảng 2 ngày nữa sẽ sang bậc 4" and "2.900 đ" in b


def test_weekly_text_compares_with_the_week_before_and_skips_missing_parts():
    full = {
        "kwh_last": 110.0,
        "kwh_before": 100.0,
        "bill_kwh": 300.0,
        "bill_amount_vnd": 750000.0,
        "open_alerts": 2,
    }
    subject, body = weekly_text(full, "Nhà A", "http://d/dashboard")
    assert subject == "WattPrint: tóm tắt tuần của Nhà A"
    assert "110,0 kWh, nhiều hơn tuần trước 10%." in body
    assert "750.000 đ" in body and "2 cảnh báo đang mở." in body
    bare = {**full, "kwh_before": 0, "bill_kwh": None, "bill_amount_vnd": None, "open_alerts": 0}
    body = weekly_text(bare, "Nhà A", "http://d/dashboard")[1]
    assert "tuần trước" not in body and "Kỳ này" not in body and "cảnh báo" not in body


def test_weekly_text_says_how_the_running_plan_does():
    base = {"kwh_last": 10.0, "kwh_before": 0, "bill_kwh": None, "bill_amount_vnd": None,
            "open_alerts": 0}  # fmt: skip
    plan = {"days_measured": 6, "days_left": 9, "saved_kwh": 4.2, "target_kwh": 38.2,
            "verdict": "saving"}  # fmt: skip

    def line(**over):
        return weekly_summary_text({**base, "plan": {**plan, **over}}, "Nhà A")[1].split("\n")[-1]

    assert line() == "Kế hoạch tiết kiệm: đã bớt khoảng 4,2 kWh, mục tiêu 38,2 kWh, còn 9 ngày."
    assert line(verdict="more", saved_kwh=-3.0) == (
        "Kế hoạch tiết kiệm: dùng nhiều hơn dự kiến khoảng 3,0 kWh, còn 9 ngày."
    )
    assert line(verdict="early") == (
        "Kế hoạch tiết kiệm: chưa thấy khác biệt rõ so với dự kiến, còn 9 ngày."
    )
    assert line(days_measured=0) == "Kế hoạch tiết kiệm đang chạy, chưa có ngày nào đo xong."
    assert line(days_left=0).endswith("kỳ kế hoạch đã hết.")
    assert "Kế hoạch" not in weekly_summary_text(base, "Nhà A")[1]


def test_a_device_anomaly_names_the_device_and_the_usual():
    p = {"signal": "long_run", "value": 190, "usual": 100, "excess_vnd": 2700.0, "at": AT}
    subject, body = alert_text("device_anomaly", p, "Washing Machine")
    assert "Washing Machine" in subject and "190" in body and "100" in body


def test_a_long_run_names_its_numbers_and_a_watch_follows_its_direction():
    w = {"label": "Máy giặt", "device": "Máy giặt", "value": 95.0, "threshold": 90}
    long = alert_text("device_long_run", w, None)
    assert "95" in long[1] and "90" in long[0]
    below = alert_text(
        "watch_hit",
        {"label": "x", "op": "lt", "threshold": 500000, "unit": "vnd", "value": 400000,
         "repeat": True},
        None,
    )  # fmt: skip
    assert "vượt" not in below[1] and "dưới" in below[1]


def test_nav_target_and_weekly_summary_text():
    assert alert_nav_target("tier_near") == "bill"
    assert alert_nav_target("usage_anomaly") == "alerts"
    assert alert_nav_target("watch_hit") == "alerts"
    title, body = weekly_summary_text(
        {
            "kwh_last": 50.0,
            "kwh_before": 40.0,
            "bill_kwh": None,
            "bill_amount_vnd": None,
            "open_alerts": 1,
        },
        "Nhà A",
    )
    assert title == "Tóm tắt tuần của Nhà A"
    assert "http" not in body and "50,0 kWh" in body and "1 cảnh báo" in body
