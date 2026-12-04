# The notification service: only its own code and libs/wattprint_common. Build context is the repo root.
FROM python:3.14-slim
COPY --from=ghcr.io/astral-sh/uv:0.13.7 /uv /usr/local/bin/uv
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 UV_COMPILE_BYTECODE=1 \
    UV_PROJECT_ENVIRONMENT=/opt/venv PATH="/opt/venv/bin:$PATH"
WORKDIR /code
COPY pyproject.toml uv.lock* ./
COPY libs libs
RUN uv sync --locked --no-install-project
COPY services/notification /code/services/notification
WORKDIR /code/services/notification
RUN useradd --create-home --uid 10001 app
USER app
EXPOSE 11093
CMD ["sh", "-c", "alembic upgrade head && exec uvicorn notification_service.main:app --host 0.0.0.0 --port 11093 --proxy-headers --forwarded-allow-ips '*'"]
