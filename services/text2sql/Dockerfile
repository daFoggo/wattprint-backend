# The text2sql service (API and worker): only its own code and libs/wattprint_common. Build context is the repo root.
# The API starts by migrating the service's own database (alembic/ next to the code).
FROM python:3.14-slim
COPY --from=ghcr.io/astral-sh/uv:0.13.7 /uv /usr/local/bin/uv
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 UV_COMPILE_BYTECODE=1 \
    UV_PROJECT_ENVIRONMENT=/opt/venv PATH="/opt/venv/bin:$PATH"
WORKDIR /code
COPY pyproject.toml uv.lock* ./
COPY libs libs
RUN uv sync --locked --no-install-project --group text2sql
COPY services/text2sql /code/services/text2sql
WORKDIR /code/services/text2sql
RUN useradd --create-home --uid 10001 app
USER app
EXPOSE 11093
CMD ["sh", "-c", "alembic upgrade head && exec uvicorn text2sql_service.main:app --host 0.0.0.0 --port 11093 --proxy-headers --forwarded-allow-ips '*'"]
