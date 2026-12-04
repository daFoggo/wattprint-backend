import uuid

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from wattprint_common import claims

from text2sql_service.settings import settings

from ..utils.exceptions import Text2SqlClaimRejectedError


# Claim đúng đổi thành một token mờ: SQL do LLM sinh không tự nâng được quyền bằng set_config.
# Trả (token, chủ câu hỏi): câu hỏi lại đang chờ chỉ nhà đó chạy tiếp được.
async def open_scope(session: AsyncSession, claim: str | None) -> tuple[str | None, str | None]:
    if claim is None:
        return None, None
    key = settings.text2sql_service_key.get_secret_value() if settings.text2sql_service_key else ""
    try:
        verified = claims.verify(claim, key)
        home_id = uuid.UUID(verified["home_id"])
    except ValueError:
        raise Text2SqlClaimRejectedError() from None
    result = await session.execute(
        text(
            "INSERT INTO analytics.tb_scope_token (home_id, detail) VALUES (:h, :d) RETURNING token"
        ),
        {"h": home_id, "d": verified["detail"]},
    )
    token = result.scalar_one()
    await session.commit()  # truy vấn nguồn đọc token qua kết nối khác
    return str(token), f"home:{home_id}"
