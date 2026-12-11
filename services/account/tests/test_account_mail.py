import smtplib

import pytest

from account_service.services import mail
from account_service.utils.exceptions import MailUnavailableError


@pytest.fixture
def smtp_recorder(monkeypatch):
    sent: list[dict] = []

    class FakeSMTP:
        def __init__(self, host, port, timeout=20):
            self.host = host
            self.port = port
            self.timeout = timeout

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def starttls(self):
            pass

        def login(self, user, password):
            pass

        def send_message(self, msg):
            sent.append(
                {
                    "to": msg["To"],
                    "from": msg["From"],
                    "subject": msg["Subject"],
                    "body": msg.get_content(),
                }
            )

    monkeypatch.setattr(smtplib, "SMTP", FakeSMTP)
    return sent


async def test_code_mail_in_english_carries_the_code(smtp_recorder):
    await mail.send("user@example.com", "code", "en", code="042137")
    assert len(smtp_recorder) == 1
    msg = smtp_recorder[0]
    assert msg["to"] == "user@example.com"
    assert msg["subject"] == "WattPrint verification code"
    assert "042137" in msg["body"]
    assert "10" in msg["body"]


async def test_unknown_language_falls_back_to_vietnamese(smtp_recorder):
    await mail.send("user@example.com", "code", "fr", code="123456")
    assert len(smtp_recorder) == 1
    msg = smtp_recorder[0]
    assert msg["subject"] == "Mã xác minh WattPrint"
    assert "123456" in msg["body"]
    assert "10" in msg["body"]


async def test_email_changed_mail_names_new_address(smtp_recorder):
    await mail.send("old@example.com", "email_changed", "en", new_email="new@example.com")
    assert len(smtp_recorder) == 1
    assert smtp_recorder[0]["to"] == "old@example.com"
    assert "new@example.com" in smtp_recorder[0]["body"]


async def test_password_changed_mail_sends_in_vietnamese(smtp_recorder):
    await mail.send("user@example.com", "password_changed", "vi")
    assert len(smtp_recorder) == 1
    assert smtp_recorder[0]["to"] == "user@example.com"
    assert smtp_recorder[0]["subject"]


async def test_smtp_failure_is_mail_unavailable(monkeypatch):
    def broken(*args, **kwargs):
        raise OSError("connection refused")

    monkeypatch.setattr(smtplib, "SMTP", broken)
    with pytest.raises(MailUnavailableError) as exc_info:
        await mail.send("user@example.com", "code", "vi", code="000001")
    assert exc_info.value.status_code == 503
    assert exc_info.value.code == "mail_unavailable"
