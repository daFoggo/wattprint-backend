from sqlalchemy import text
from sqlalchemy.engine import make_url

from text2sql_service.database import get_session_factory
from text2sql_service.model_registry import register_all_models
from text2sql_service.modules.database_connection.api import (
    ConnectionService,
    DatabaseConnectionRepository,
    MetadataService,
)
from text2sql_service.settings import settings

NAME = "wattprint"
ROLE = "analytics_ro"


# Đặt mật khẩu role đọc, trỏ connection "wattprint" (giữ nguyên id nếu đã có) vào bản đọc và đồng bộ
# metadata.
def main() -> None:
    register_all_models()
    if not settings.analytics_ro_password:
        raise SystemExit("Đặt ANALYTICS_RO_PASSWORD trước.")
    password = settings.analytics_ro_password.get_secret_value()
    url = make_url(settings.require_database_url()).set(username=ROLE, password=password)
    uri = url.render_as_string(hide_password=False)
    with get_session_factory()() as session:
        statement = session.execute(
            text(f"SELECT format('ALTER ROLE {ROLE} PASSWORD %L', CAST(:p AS text))"),
            {"p": password},
        ).scalar_one()
        session.connection().exec_driver_sql(statement)
        session.execute(text(f"ALTER ROLE {ROLE} SET statement_timeout = '15s'"))
        session.commit()
        service = ConnectionService(session)
        existing = DatabaseConnectionRepository(session).read_by_name(NAME)
        if existing is None:
            summary = service.register(name=NAME, uri=uri, schema_includes=["copilot_ro"])
        else:
            summary = service.update(existing.id, {"uri": uri, "schema_includes": ["copilot_ro"]})
        session.commit()
        result = MetadataService(session).sync(summary.id)
        session.commit()
    print(
        f"TEXT2SQL_CONNECTION_ID={summary.id} ({result.table_count} bảng, {result.column_count} "
        "cột)"
    )


if __name__ == "__main__":
    main()
