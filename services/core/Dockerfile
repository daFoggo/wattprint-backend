FROM python:3.14-slim
COPY --from=ghcr.io/astral-sh/uv:0.13.7 /uv /usr/local/bin/uv
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 UV_COMPILE_BYTECODE=1 \
    UV_PROJECT_ENVIRONMENT=/opt/venv PATH="/opt/venv/bin:$PATH"
WORKDIR /code
# LightGBM (the expected-usage model, services/core/app/modules/expect) needs the OpenMP runtime.
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 \
    && rm -rf /var/lib/apt/lists/*
COPY pyproject.toml uv.lock* ./
COPY libs libs
RUN uv sync --locked --no-install-project
# The NILM worker image (compose service `nilm`) adds CPU-only torch; the API image stays without it.
# shortcut: torch comes from the PyTorch CPU index, outside uv.lock (which pins the CUDA build used
# for training); move to a uv index/conflict setup if the versions ever drift.
ARG WITH_NILM=0
RUN if [ "$WITH_NILM" = "1" ]; then \
      uv pip install --python /opt/venv/bin/python --index-url https://download.pytorch.org/whl/cpu \
        "torch==$(uv export --locked --only-group nilm --no-hashes | sed -n 's/^torch==\([0-9.]*\).*/\1/p')"; \
    fi
COPY services/core /code/services/core
RUN useradd --create-home --uid 10001 app
USER app
EXPOSE 11093
ENV PYTHONPATH=/code/services/core
WORKDIR /code/services/core
CMD ["sh", "-c", "alembic upgrade head && exec uvicorn app.main:app --host 0.0.0.0 --port 11093 --proxy-headers --forwarded-allow-ips '*' --timeout-graceful-shutdown 3"]
