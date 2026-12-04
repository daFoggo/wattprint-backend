import hmac
from typing import Annotated

from fastapi import Header, HTTPException

from text2sql_service.core.setting import config


def _expected_key() -> str:
    return config.text2sql_service_key.get_secret_value() if config.text2sql_service_key else ""


def check_service_key_configured() -> None:
    if not _expected_key() and not config.allow_insecure_dev:
        raise RuntimeError("Đặt TEXT2SQL_SERVICE_KEY, hoặc ALLOW_INSECURE_DEV=1 khi chạy dev cục bộ.")


def require_service_key(x_service_key: Annotated[str | None, Header()] = None) -> None:
    expected = _expected_key()
    if not expected:
        if config.allow_insecure_dev:
            return
        raise HTTPException(status_code=503, detail="Dịch vụ chưa cấu hình TEXT2SQL_SERVICE_KEY.")
    if x_service_key is None or not hmac.compare_digest(x_service_key.encode(), expected.encode()):
        raise HTTPException(status_code=401, detail="Thiếu hoặc sai X-Service-Key.")
