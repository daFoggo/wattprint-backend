PASSWORD = "correct-horse-battery"


async def me_of(client, token: str) -> dict:
    """A signed-in account with no home, as {"id": ...}: the gateway hook in conftest creates the
    account on the first request that carries the token (core has no /users/me)."""
    import jwt
    from sqlalchemy import text

    from app.database import SessionLocal

    await client.get("/api/v1/health", headers={"Authorization": f"Bearer {token}"})
    sub = jwt.decode(token, options={"verify_signature": False})["sub"]
    async with SessionLocal() as s:
        uid = await s.scalar(
            text("SELECT id FROM public.tb_users WHERE keycloak_sub = :s"), {"s": sub}
        )
    return {"id": str(uid)}
