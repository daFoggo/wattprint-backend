"""Mail and Telegram texts, ported unchanged from the monolith's insight/services/mail.py.

Pure functions: no clock time in an alert text (Đ9-4, a mail leaves WattPrint and may be read by
others; the time is in the app), no database, no settings.
"""


def vnd(x: float) -> str:
    return f"{round(x):,}".replace(",", ".") + " đ"


def num(x: float, digits: int = 1) -> str:
    return f"{x:,.{digits}f}".replace(",", " ").replace(".", ",").replace(" ", ".")


def _amount(x: float, unit: str) -> str:
    match unit:
        case "vnd":
            return vnd(x)
        case "kwh":
            return f"{num(x)} kWh"
        case "w":
            return f"{num(x, 0)} W"
    return num(x, 0 if x == int(x) else 2)


def alert_text(kind: str, p: dict, device: str | None) -> tuple[str, str]:
    """Subject and first lines of an alert's mail. No clock time for anyone (Đ9-4): a mail leaves
    WattPrint and may be read by others; the time is in the app."""
    match kind:
        case "watch_hit":
            past = "vượt" if p["op"] == "gt" else "xuống dưới"
            return (
                f"{p['label']} đã {past} {_amount(p['threshold'], p['unit'])}",
                f"Giá trị lúc kiểm tra: {_amount(p['value'], p['unit'])}. "
                + (
                    f"Wappi sẽ báo lại ở lần kiểm tra sau nếu vẫn {past} mức này "
                    "(ngày, kỳ hoặc giờ tới)."
                    if p.get("repeat")
                    else "Bạn đã nhờ Wappi báo khi điều này xảy ra; cảnh báo này đã tắt."
                ),
            )
        case "device_on" | "device_off":
            did = "bật" if kind == "device_on" else "tắt"
            return (
                f"{p['device']} vừa {did}",
                f"Bạn nhờ Wappi báo mỗi lần thiết bị này {did}. Giờ chạy xem trong ứng dụng.",
            )
        case "device_long_run":
            return (
                f"{p['device']} chạy quá {num(p['threshold'], 0)} phút",
                f"Lần chạy này đã {num(p['value'], 0)} phút. Kiểm tra xem có ai quên tắt không.",
            )
        case "device_high_power":
            return (
                f"{p['device']} dùng quá {num(p['threshold'], 0)} W",
                f"Lần chạy này lên tới {num(p['value'], 0)} W.",
            )
        case "watch_broken":
            return (
                f"Không theo dõi được: {p['label']}",
                "Wappi kiểm tra không được nhiều lần liên tiếp nên đã dừng theo dõi. "
                "Hãy nhờ Wappi đặt lại cảnh báo này.",
            )
        case "longer_than_usual":
            return (
                f"{device} chạy lâu hơn thường lệ",
                f"{p['days']} ngày qua mỗi lần chạy khoảng {p['recent_min']} phút, thường lệ "
                f"{p['usual_min']} phút. Kiểm tra gioăng cửa và dàn nóng.",
            )
        case "device_anomaly":
            name = device or "Thiết bị"
            money = f" (≈ {vnd(p['excess_vnd'])})" if p.get("excess_vnd") else ""
            match p.get("signal"):
                case "long_run":
                    return (
                        f"{name} chạy lâu bất thường",
                        f"Lần chạy này {num(p['value'], 0)} phút, thường khoảng "
                        f"{num(p['usual'], 0)} phút ở cùng khung giờ và nhiệt độ{money}. "
                        "Kiểm tra xem máy có bị kẹt chương trình hay chạy lặp không.",
                    )
                case "odd_hour":
                    return (
                        f"{name} chạy vào giờ hiếm thấy",
                        "Thiết bị bắt đầu chạy vào một giờ mà 60 ngày qua nó chỉ chạy "
                        f"{num(p['usual'])}% số ngày. Có ai bật không? "
                        "Giờ cụ thể xem trong ứng dụng.",
                    )
                case "denser":
                    return (
                        f"{name} chạy dày hơn thường lệ",
                        f"Mấy ngày qua thiết bị chạy {num(100 * p['value'], 0)}% thời gian, "
                        f"cùng nhiệt độ một tháng trước là {num(100 * p['usual'], 0)}%"
                        f"{money} mỗi ngày. "
                        "Kiểm tra gioăng cửa, khoảng hở sau máy và nhiệt độ đặt.",
                    )
                case _:  # daily
                    return (
                        f"{name} hôm nay dùng nhiều hơn thường lệ",
                        f"Hôm nay {num(p['value'], 2)} kWh, thường khoảng "
                        f"{num(p['usual'], 2)} kWh trong ngữ cảnh như hôm nay{money}.",
                    )
        case "usage_anomaly":
            body = (
                f"Hôm nay nhà dùng hơn mức thường {num(p['excess_kwh'])} kWh "
                f"(≈ {vnd(p['excess_vnd'])}), dù thời tiết và lịch như dự kiến."
            )
            if device:
                body += f" Dùng nhiều hơn thường lệ nhất: {device}."
            if p.get("activity_ratio", 1) >= 1.5:
                body += " Hôm nay nhà có vẻ nhiều hoạt động hơn mọi ngày."
            return ("Điện dùng cao bất thường hôm nay", body)
        case "unexplained_load":
            return (
                "Có tải lạ đang chạy",
                f"{p['minutes']} phút qua phần chưa nhận ra thiết bị dùng khoảng {p['watts']} W, "
                f"thường không quá {p['usual_w']} W. Có thể có thiết bị bị quên bật.",
            )
        case "standby_high":
            return (
                "Điện nền ban đêm tăng",
                f"{p['nights']} đêm qua nhà dùng khoảng {p['recent_w']} W lúc không ai dùng điện, "
                f"thường {p['usual_w']} W.",
            )
        case _:  # tier_near
            when = "đã sang" if p["days"] == 0 else f"khoảng {p['days']} ngày nữa sẽ sang"
            return (
                f"Kỳ này {when} bậc {p['tier_no']}",
                f"Từ {num(p['from_kwh'], 0)} kWh mỗi kWh giá {vnd(p['price_per_kwh'])} (chưa VAT).",
            )


GENERIC_TITLE = "Nhà bạn có cảnh báo mới"
GENERIC_BODY = "Nhà bạn có một cảnh báo mới."


def alert_nav_target(kind: str) -> str:
    return "bill" if kind == "tier_near" else "alerts"


def generic_body(link: str) -> str:
    """What a 'daily' member gets: no device, power or time (R4.3)."""
    return f"{GENERIC_BODY} Xem trên WattPrint: {link}\n"


def weekly_summary_text(summary: dict, home_name: str) -> tuple[str, str]:
    """Title and plain body of the Monday summary (used in-app and in push notifications)."""
    last, before = float(summary["kwh_last"]), float(summary["kwh_before"])
    first = f"Tuần qua nhà dùng {num(last)} kWh"
    if before:
        first += (
            f", {'nhiều' if last >= before else 'ít'} hơn tuần trước {abs(last / before - 1):.0%}"
        )
    lines = [first + "."]
    if summary.get("bill_kwh") is not None and summary.get("bill_amount_vnd") is not None:
        lines.append(
            f"Kỳ này đến nay: {num(float(summary['bill_kwh']), 0)} kWh, "
            f"tạm tính {vnd(float(summary['bill_amount_vnd']))}."
        )
    if summary.get("open_alerts"):
        lines.append(f"{summary['open_alerts']} cảnh báo đang mở.")
    if summary.get("plan"):
        lines.append(plan_line(summary["plan"]))
    return f"Tóm tắt tuần của {home_name}", "\n".join(lines)


def plan_line(p: dict) -> str:
    """The member's running savings plan, judged as the plan page does (energy's `verdict`: past
    the model's noise band or not)."""
    if not p["days_measured"]:
        return "Kế hoạch tiết kiệm đang chạy, chưa có ngày nào đo xong."
    saved = abs(float(p["saved_kwh"]))
    match p["verdict"]:
        case "saving":
            told = f"đã bớt khoảng {num(saved)} kWh, mục tiêu {num(float(p['target_kwh']))} kWh"
        case "more":
            told = f"dùng nhiều hơn dự kiến khoảng {num(saved)} kWh"
        case _:
            told = "chưa thấy khác biệt rõ so với dự kiến"
    left = f"còn {p['days_left']} ngày" if p["days_left"] else "kỳ kế hoạch đã hết"
    return f"Kế hoạch tiết kiệm: {told}, {left}."


def weekly_text(summary: dict, home_name: str, link: str) -> tuple[str, str]:
    """Subject and body of the Monday mail from energy's weekly-summary answer."""
    _, plain = weekly_summary_text(summary, home_name)
    return f"WattPrint: tóm tắt tuần của {home_name}", plain + f"\n\nXem trên WattPrint: {link}\n"
