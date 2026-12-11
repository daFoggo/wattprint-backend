"""Plain-text verification codes and security notices sent over SMTP."""

import asyncio
import logging
import smtplib
from email.message import EmailMessage
from typing import Literal

from account_service.settings import settings

from ..utils.exceptions import MailUnavailableError

log = logging.getLogger(__name__)

Kind = Literal["code", "password_changed", "email_changed"]

_TEMPLATES: dict[Kind, dict[str, tuple[str, str]]] = {
    "code": {
        "vi": (
            "Mã xác minh WattPrint",
            "Mã xác minh của bạn là: {code}\n\n"
            "Mã có hiệu lực trong 10 phút. Nếu bạn không yêu cầu mã này, hãy bỏ qua email này.\n",
        ),
        "en": (
            "WattPrint verification code",
            "Your verification code is: {code}\n\n"
            "This code expires in 10 minutes. If you did not request it, ignore this email.\n",
        ),
    },
    "password_changed": {
        "vi": (
            "Mật khẩu WattPrint đã được thay đổi",
            "Mật khẩu tài khoản WattPrint của bạn vừa được thay đổi. {session_note}\n\n"
            "Nếu đây không phải là bạn, hãy đặt lại mật khẩu ngay lập tức.\n",
        ),
        "en": (
            "Your WattPrint password was changed",
            "Your WattPrint account password was just changed. {session_note}\n\n"
            "If this was not you, reset your password immediately.\n",
        ),
    },
    "email_changed": {
        "vi": (
            "Email tài khoản WattPrint đã được thay đổi",
            "Email đăng nhập của tài khoản WattPrint vừa được đổi sang: {new_email}\n\n"
            "{session_note} Nếu đây không phải là bạn, hãy liên hệ hỗ trợ ngay.\n",
        ),
        "en": (
            "Your WattPrint email was changed",
            "The email address on your WattPrint account was just changed to: {new_email}\n\n"
            "{session_note} If this was not you, contact support immediately.\n",
        ),
    },
}

_SESSION_NOTES: dict[bool, dict[str, str]] = {
    True: {
        "vi": "Các phiên đăng nhập khác đã bị đăng xuất.",
        "en": "All other sessions were signed out.",
    },
    False: {
        "vi": "Không thể tự động đăng xuất các phiên khác. Hãy kiểm tra và đăng xuất thủ công "
        "trong phần Cài đặt tài khoản.",
        "en": "We could not confirm that all other sessions ended. Review and end them "
        "from Account settings.",
    },
}


def _render(kind: Kind, lang: str, values: dict[str, object]) -> tuple[str, str]:
    locale = lang if lang in ("vi", "en") else "vi"
    subject, body_tpl = _TEMPLATES[kind][locale]
    if kind in ("password_changed", "email_changed"):
        values["session_note"] = _SESSION_NOTES[values.get("sessions_revoked") is True][locale]
    return subject, body_tpl.format(**values)


def _smtp(to: str, subject: str, body: str) -> None:
    msg = EmailMessage()
    msg["From"] = settings.smtp_from
    msg["To"] = to
    msg["Subject"] = subject
    msg.set_content(body)
    with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=20) as smtp:
        if settings.smtp_starttls:
            smtp.starttls()
        if settings.smtp_user:
            smtp.login(settings.smtp_user, settings.smtp_password)
        smtp.send_message(msg)


async def send(to: str, kind: Kind, lang: str, **values: object) -> None:
    subject, body = _render(kind, lang, values)
    try:
        await asyncio.to_thread(_smtp, to, subject, body)
    except (smtplib.SMTPException, OSError) as e:
        log.warning("account mail (%s) failed: %s", kind, type(e).__name__)
        raise MailUnavailableError() from e
