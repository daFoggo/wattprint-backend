"""Phase 2 of the two-phase send (docs/system/architecture/target.md, 7.1): turn a per-home row into
one row per recipient, then deliver rows (mail and Telegram) outside any transaction that holds a
lock.

Time is a parameter (run_once(now)) so tests can move it.
"""

import asyncio
import logging
import smtplib
import uuid
from datetime import UTC, datetime, timedelta, timezone
from email.message import EmailMessage

import httpx
from sqlalchemy import delete, select, text, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from notification_service.settings import settings

from ..database import SessionLocal
from ..models import DeviceToken, Notification, Preference
from . import clients, fcm
from .templates import GENERIC_BODY, GENERIC_TITLE, alert_nav_target, alert_text, generic_body

log = logging.getLogger("notification.sender")
ICT = timezone(timedelta(hours=7))
INTERVAL_S = 5
FRESH = timedelta(days=1)  # an alert older than this when mail can go out is not mailed late
LEASE = timedelta(seconds=60)  # longer than the 20 s SMTP timeout
UNAVAILABLE_RETRY = timedelta(seconds=30)
HOME_BOUND = ("alert", "plan_checkin", "wappi")  # sent only while the member is still in the home
BACKOFF = (timedelta(minutes=1), timedelta(minutes=5), timedelta(minutes=30))
MAX_ATTEMPTS = 5
BATCH = 20
MAX_CHARS = 3500  # Telegram refuses messages over 4096

_transport: httpx.AsyncBaseTransport | None = None  # tests put a MockTransport here


class TelegramRefusedError(Exception):
    pass


def _smtp(to: str, subject: str, body: str) -> None:
    msg = EmailMessage()
    msg["From"], msg["To"], msg["Subject"] = settings.smtp_from, to, subject
    msg.set_content(body)
    with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=20) as smtp:
        if settings.smtp_starttls:
            smtp.starttls()
        if settings.smtp_user:
            smtp.login(settings.smtp_user, settings.smtp_password)
        smtp.send_message(msg)


async def send_email(to: str, subject: str, body: str) -> None:
    await asyncio.to_thread(_smtp, to, subject, body)


async def send_push(token: str, title: str, body: str, data: dict[str, str]) -> str:
    return await fcm.send_push(token, title, body, data)


async def send_telegram(message: str) -> None:
    """httpx error text carries the bot token (it is in the URL): callers log the type only."""
    token, chat = settings.feedback_telegram_token, settings.feedback_telegram_chat
    async with httpx.AsyncClient(
        base_url=settings.telegram_api_url, transport=_transport, timeout=5
    ) as client:
        r = await client.post(
            f"/bot{token}/sendMessage",
            json={"chat_id": chat, "text": message[:MAX_CHARS], "disable_web_page_preview": True},
        )
    if r.status_code != 200:
        raise TelegramRefusedError


async def _record(party: str, purpose: str, data: list[str], user_id: uuid.UUID | None) -> None:
    """The outbound log row, in its own session, before the message leaves."""
    async with SessionLocal() as s, s.begin():
        await s.execute(
            text(
                "INSERT INTO tb_outbound_log (user_id, party, purpose, data) "
                "VALUES (:u, :party, :purpose, :data)"
            ),
            {"u": user_id, "party": party, "purpose": purpose, "data": data},
        )


def _after_failure(attempts: int, now: datetime) -> tuple[str, datetime]:
    if attempts >= MAX_ATTEMPTS:
        return "DEAD", now
    return "PENDING", now + BACKOFF[min(attempts, len(BACKOFF)) - 1]


# --- parents: one row per home -> one row per recipient ----------------------------------------


async def _expand(s: AsyncSession, n: Notification, now: datetime) -> None:
    ev = n.payload
    if now - datetime.fromisoformat(ev["ts"]) > FRESH:
        n.status = "SKIPPED"
        return
    r = await clients.energy().request("GET", f"/internal/alerts/{ev['alert_id']}/status")
    if r.status_code != 404:
        r.raise_for_status()
    if r.status_code == 404 or r.json().get("status") != "open":
        n.status = "SKIPPED"  # closed while it waited
        return
    r = await clients.account().request("GET", f"/internal/homes/{ev['home_id']}/recipients")
    members = [] if r.status_code == 404 else r.raise_for_status().json()["members"]
    ids = [uuid.UUID(m["user_id"]) for m in members]
    prefs = {
        p.user_id: p for p in await s.scalars(select(Preference).where(Preference.user_id.in_(ids)))
    }
    with_device = set(
        await s.scalars(select(DeviceToken.user_id).where(DeviceToken.user_id.in_(ids)).distinct())
    )
    link = f"{settings.dashboard_url}/dashboard/alerts"
    subject, body = alert_text(ev["kind"], ev["payload"], ev.get("device_name") or "Một thiết bị")
    nav_target = alert_nav_target(ev["kind"])
    home = {"home_id": ev["home_id"]}  # checked again at send time: a removed member gets nothing
    full = {
        "subject": f"WattPrint: {subject}",
        "body": body + f"\n\nXem và đánh giá trên WattPrint: {link}\n",
        **home,
    }
    generic = {"subject": f"WattPrint: {GENERIC_TITLE}", "body": generic_body(link), **home}
    push_generic = {"title": GENERIC_TITLE, "body": GENERIC_BODY, **home}
    push_full = {"title": subject, "body": body, "generic": push_generic, **home}
    sent = 0
    for m in members:
        if not m["active"] or m["role"] == "viewer":
            continue
        uid = uuid.UUID(m["user_id"])
        pref = prefs.get(uid)
        if "watch_id" in ev["payload"]:  # a watch is one member's: a deleted owner, nobody
            wants = ev.get("watch_owner_id") == m["user_id"]
        elif ev["kind"] == "tier_near":
            wants = bool(pref and pref.notify_tier)
        else:
            wants = bool(pref and pref.notify_anomaly)
        if not wants:
            continue
        is_daily = m["detail"] == "daily"
        row_title = GENERIC_TITLE if is_daily else subject
        row_body = GENERIC_BODY if is_daily else body
        has_email = bool(m["email_consent"])
        has_device = uid in with_device
        if has_email:
            sent += 1
            await s.execute(
                insert(Notification)
                .values(
                    kind=n.kind,
                    channel="email",
                    target=f"user:{uid}",
                    user_id=uid,
                    ref=n.ref,
                    parent_id=n.id,
                    title=row_title,
                    body=row_body,
                    nav_target=nav_target,
                    payload=generic if is_daily else {**full, "generic": generic},
                    next_attempt_at=now,
                )
                .on_conflict_do_nothing()
            )
        if has_device:
            sent += 1
            await s.execute(
                insert(Notification)
                .values(
                    kind=n.kind,
                    channel="push",
                    target=f"user:{uid}",
                    user_id=uid,
                    ref=n.ref,
                    parent_id=n.id,
                    title=row_title,
                    body=row_body,
                    nav_target=nav_target,
                    payload=push_generic if is_daily else push_full,
                    next_attempt_at=now,
                )
                .on_conflict_do_nothing()
            )
        elif not has_email:
            # Visible in GET /notifications when polling without email consent or a device token.
            await s.execute(
                insert(Notification)
                .values(
                    kind=n.kind,
                    channel="push",
                    target=f"user:{uid}",
                    user_id=uid,
                    ref=n.ref,
                    parent_id=n.id,
                    title=row_title,
                    body=row_body,
                    nav_target=nav_target,
                    status="SKIPPED",
                    payload=push_generic if is_daily else push_full,
                    next_attempt_at=now,
                )
                .on_conflict_do_nothing()
            )
    n.status, n.sent_at = ("SENT", now) if sent else ("SKIPPED", None)


async def expand_parents(now: datetime) -> None:
    while True:
        async with SessionLocal() as s, s.begin():
            n = await s.scalar(
                select(Notification)
                .where(
                    Notification.kind == "alert",
                    Notification.target.like("home:%"),
                    Notification.status == "PENDING",
                    Notification.next_attempt_at <= now,
                )
                .order_by(Notification.next_attempt_at)
                .limit(1)
                .with_for_update(skip_locked=True)
            )
            if n is None:
                return
            try:
                async with s.begin_nested():
                    await _expand(s, n, now)
            except clients.UNAVAILABLE:
                n.next_attempt_at = now + UNAVAILABLE_RETRY  # not an attempt
            except Exception as e:
                n.attempts += 1
                n.last_error = type(e).__name__
                n.status, n.next_attempt_at = _after_failure(n.attempts, now)
                if n.status == "DEAD":
                    log.warning("notification %s dead after %d attempts", n.id, n.attempts)


# --- children: one message each, leased ---------------------------------------------------------


async def _claim(now: datetime) -> list[Notification]:
    async with SessionLocal() as s, s.begin():
        rows = (
            await s.scalars(
                select(Notification)
                .where(
                    ~Notification.target.like("home:%"),
                    ((Notification.status == "PENDING") & (Notification.next_attempt_at <= now))
                    | ((Notification.status == "SENDING") & (Notification.lease_until < now)),
                )
                .order_by(Notification.next_attempt_at)
                .limit(BATCH)
                .with_for_update(skip_locked=True)
            )
        ).all()
        claimed = []
        for n in rows:
            if n.status == "SENDING":  # the lease ran out: the earlier try counts
                n.attempts += 1
                n.last_error = "LeaseExpired"
                if n.attempts >= MAX_ATTEMPTS:
                    n.status = "DEAD"
                    log.warning("notification %s dead after %d attempts", n.id, n.attempts)
                    continue
            n.status, n.lease_token, n.lease_until = "SENDING", uuid.uuid4(), now + LEASE
            claimed.append(n)
        return claimed


async def _finish(n: Notification, **values) -> None:
    """Only while our lease is still ours."""
    async with SessionLocal() as s, s.begin():
        await s.execute(
            update(Notification)
            .where(Notification.id == n.id, Notification.lease_token == n.lease_token)
            .values(**values, lease_token=None, lease_until=None)
        )


async def _hide_if_daily(n: Notification, rec: dict | None) -> None:
    """A member cut to daily after queueing: the app list must not keep the finer text either,
    even when the row ends up not sent."""
    if not (rec and rec.get("detail") == "daily" and "generic" in n.payload):
        return
    g = n.payload["generic"]
    # a push row carries its own coarse text; a mail row's generic is a mail, not list text
    n.title, n.body = (g["title"], g["body"]) if "title" in g else (GENERIC_TITLE, GENERIC_BODY)
    async with SessionLocal() as s, s.begin():
        await s.execute(
            update(Notification).where(Notification.id == n.id).values(title=n.title, body=n.body)
        )


async def _deliver_one(n: Notification, now: datetime) -> None:
    if n.channel == "telegram":
        if not (settings.feedback_telegram_token and settings.feedback_telegram_chat):
            await _finish(n, status="SKIPPED")
            return
        p = n.payload
        await _record("telegram", p.get("purpose", "ops"), p.get("data", [n.kind]), n.user_id)
        await send_telegram(n.payload["text"])
    elif n.channel == "push":
        try:
            rec = await clients.recipient(n.user_id)
        except clients.UNAVAILABLE:
            await _finish(n, status="PENDING", next_attempt_at=now + UNAVAILABLE_RETRY)
            return
        await _hide_if_daily(n, rec)
        if (
            not fcm.is_enabled()
            or rec is None
            or not rec["active"]
            or (n.kind in HOME_BOUND and rec["home_id"] != n.payload.get("home_id"))
        ):
            await _finish(n, status="SKIPPED")
            return
        async with SessionLocal() as s:
            tokens = list(
                await s.scalars(select(DeviceToken.token).where(DeviceToken.user_id == n.user_id))
            )
        if not tokens:
            await _finish(n, status="SKIPPED")
            return
        msg = n.payload
        if rec.get("detail") == "daily":
            msg = msg.get("generic", msg)
        push_title = msg.get("title") or n.title
        push_body = msg.get("body") or n.body
        push_data = {"notification_id": str(n.id), "target": n.nav_target or ""}
        if n.nav_target == "wappi":
            push_data["conversation_id"] = n.ref  # the conversation the app opens
        data_labels = ["weekly summary" if n.kind == "weekly" else n.kind]
        await _record("fcm", "push", ["device token", *data_labels], n.user_id)
        delivered = 0
        bad_tokens: list[str] = []
        last_exc: Exception | None = None
        for tok in tokens:
            try:
                if await send_push(tok, push_title, push_body, push_data) == "unregistered":
                    bad_tokens.append(tok)
                else:
                    delivered += 1
            except Exception as exc:
                last_exc = exc
        if bad_tokens:
            async with SessionLocal() as s, s.begin():
                await s.execute(delete(DeviceToken).where(DeviceToken.token.in_(bad_tokens)))
        if delivered == 0:
            if last_exc is not None:
                raise last_exc
            await _finish(n, status="SKIPPED")
            return
    else:
        try:
            rec = await clients.recipient(n.user_id)
        except clients.UNAVAILABLE:
            await _finish(n, status="PENDING", next_attempt_at=now + UNAVAILABLE_RETRY)
            return
        await _hide_if_daily(n, rec)
        if (
            rec is None
            or not rec["active"]
            or not rec["email_consent"]
            # an alert goes to members of its home: None (no home) differs too
            or (n.kind == "alert" and rec["home_id"] != n.payload.get("home_id"))
        ):
            await _finish(n, status="SKIPPED")  # consent withdrawn or left the home since
            return
        mail = n.payload
        if rec.get("detail") == "daily":  # cut after this row was queued: nothing finer leaves
            mail = mail.get("generic", mail)
        data = ["weekly summary" if n.kind == "weekly" else n.kind]
        await _record("smtp", "email", ["email address", *data], n.user_id)
        await send_email(rec["email"], mail["subject"], mail["body"])
    await _finish(n, status="SENT", sent_at=now, last_error=None)


async def deliver(now: datetime) -> None:
    for n in await _claim(now):
        try:
            await _deliver_one(n, now)
        except Exception as e:
            attempts = n.attempts + 1
            status, next_at = _after_failure(attempts, now)
            await _finish(
                n,
                status=status,
                attempts=attempts,
                next_attempt_at=next_at,
                last_error=type(e).__name__,
            )
            if status == "DEAD":
                log.warning("notification %s dead after %d attempts", n.id, attempts)
            else:
                log.warning("notification %s not sent: %s", n.id, type(e).__name__)


async def run_once(now: datetime | None = None) -> None:
    now = now or datetime.now(UTC)
    await expand_parents(now)
    await deliver(now)


async def prune(days: int = 90) -> None:
    async with SessionLocal() as s, s.begin():
        await s.execute(
            text(
                "DELETE FROM tb_outbound_log WHERE created_at < now() - make_interval(days => :d)"
            ),
            {"d": days},
        )


async def run_forever() -> None:
    last_prune: datetime | None = None
    while True:
        try:
            now = datetime.now(UTC)
            await run_once(now)
            if last_prune is None or now - last_prune >= timedelta(days=1):
                await prune()
                last_prune = now
        except Exception:
            log.exception("sender pass failed")
        await asyncio.sleep(INTERVAL_S)
