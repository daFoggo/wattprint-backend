from sqlalchemy import text
from sqlalchemy.orm import Session

from text2sql_service.core.setting import config

from ..utils.claims import verify_claim
from ..utils.exceptions import Text2SqlClaimRejected


# Claim đúng đổi thành một token mờ: SQL do LLM sinh không tự nâng được quyền bằng set_config.
def open_scope(session: Session, claim: str | None) -> str | None:
    if claim is None:
        return None
    key = config.text2sql_service_key.get_secret_value() if config.text2sql_service_key else ""
    try:
        home_id, detail = verify_claim(claim, key)
    except ValueError:
        raise Text2SqlClaimRejected() from None
    token = session.execute(
        text("INSERT INTO analytics.scope_token (home_id, detail) VALUES (:h, :d) RETURNING token"),
        {"h": home_id, "d": detail},
    ).scalar_one()
    session.commit()  # truy vấn nguồn đọc token qua kết nối khác
    return str(token)
