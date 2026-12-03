"""Owner/runtime split of a service's own database.

Migrations run as the database owner (`<PREFIX>_MIGRATE_DATABASE_URL`). The service runs as a
role that reads and writes rows but cannot change the schema: when `<PREFIX>_APP_PASSWORD` is
set, that role is created and granted on every migration run, so an existing database picks it
up too. Both unset: one role does both, as in tests and a bare checkout.
"""

import os

from sqlalchemy import text
from sqlalchemy.engine import Connection
from sqlalchemy.exc import DBAPIError


def migrate_url(prefix: str, default: str) -> str:
    return os.environ.get(f"{prefix}_MIGRATE_DATABASE_URL") or default


def grant_runtime_role(connection: Connection, prefix: str, role: str) -> None:
    role = os.environ.get(f"{prefix}_APP_ROLE") or role
    password = os.environ.get(f"{prefix}_APP_PASSWORD", "")
    if not password:
        return
    quote = connection.dialect.identifier_preparer.quote
    ident = quote(role)
    database = quote(connection.engine.url.database)
    literal = "'" + password.replace("'", "''") + "'"
    exists = connection.scalar(text("SELECT 1 FROM pg_roles WHERE rolname = :r"), {"r": role})
    verb = "ALTER" if exists else "CREATE"
    dml = "SELECT, INSERT, UPDATE, DELETE"
    schemas = connection.scalars(
        text(
            "SELECT DISTINCT schemaname FROM pg_tables "
            "WHERE schemaname NOT IN ('pg_catalog', 'information_schema')"
        )
    ).all()
    statements = [
        f"{verb} ROLE {ident} LOGIN PASSWORD {literal} NOSUPERUSER NOCREATEDB NOCREATEROLE",
        f"GRANT CONNECT ON DATABASE {database} TO {ident}",
    ]
    for name in schemas:
        schema = quote(name)
        statements += [
            f"GRANT USAGE ON SCHEMA {schema} TO {ident}",
            f"GRANT {dml} ON ALL TABLES IN SCHEMA {schema} TO {ident}",
            f"GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA {schema} TO {ident}",
            f"ALTER DEFAULT PRIVILEGES IN SCHEMA {schema} GRANT {dml} ON TABLES TO {ident}",
            f"ALTER DEFAULT PRIVILEGES IN SCHEMA {schema} "
            f"GRANT USAGE, SELECT ON SEQUENCES TO {ident}",
        ]
    statements.append(f"REVOKE ALL ON TABLE public.alembic_version FROM {ident}")
    for sql in statements:
        try:
            # exec_driver_sql: no bind-parameter parsing, so a ':' in the password is fine
            connection.exec_driver_sql(sql)
        except DBAPIError as exc:
            # the statement holds the password: keep it out of the log
            raise RuntimeError(f"could not grant the runtime role {role}: {exc.orig}") from None
