# The account service: only its own code and libs/wattprint_common. Build context is the repo root.
# No migrations here: the Alembic tree stays in services/core until M5.1 (one shared database).
FROM python:3.14-slim
COPY --from=ghcr.io/astral-sh/uv:0.13.7 /uv /usr/local/bin/uv
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 UV_COMPILE_BYTECODE=1 \
    UV_PROJECT_ENVIRONMENT=/opt/venv PATH="/opt/venv/bin:$PATH"
WORKDIR /code
COPY pyproject.toml uv.lock* ./
COPY libs libs
RUN uv sync --locked --no-install-project
COPY services/account /code/services/account
# demo_homes.toml is the demo homes list shared with core's seed scripts (settings.demo_homes_file)
COPY services/core/scripts/demo_homes.toml /code/services/core/scripts/demo_homes.toml
WORKDIR /code/services/account
EXPOSE 11093
CMD ["sh", "-c", "exec uvicorn account_service.main:app --host 0.0.0.0 --port 11093 --proxy-headers --forwarded-allow-ips '*'"]
