# The notification service: only its own code and app/common (docs/architecture/target.md, section 10, M7).
FROM python:3.14-slim
COPY --from=ghcr.io/astral-sh/uv:0.13.7 /uv /usr/local/bin/uv
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 UV_COMPILE_BYTECODE=1 \
    UV_PROJECT_ENVIRONMENT=/opt/venv PATH="/opt/venv/bin:$PATH"
WORKDIR /code
COPY pyproject.toml uv.lock* ./
RUN uv sync --locked --no-install-project
COPY app/__init__.py app/config.py app/
COPY app/common app/common
COPY app/modules/__init__.py app/modules/
COPY app/modules/notification app/modules/notification
COPY app/services app/services
COPY alembic/notification alembic/notification
COPY alembic/notification.ini alembic/
EXPOSE 11093
CMD ["sh", "-c", "alembic -c alembic/notification.ini upgrade head && exec uvicorn app.services.notification.main:app --host 0.0.0.0 --port 11093 --proxy-headers --forwarded-allow-ips '*'"]
