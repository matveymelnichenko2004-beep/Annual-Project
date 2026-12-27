FROM python:3.13-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 \
    PATH="/app/.venv/bin:$PATH" OPENBLAS_NUM_THREADS=1
WORKDIR /app

RUN useradd --create-home --uid 10001 service
COPY pyproject.toml uv.lock ./
RUN pip install --no-cache-dir uv==0.14.0 && uv sync --locked --no-dev --no-cache

COPY app/ app/
COPY alembic.ini ./
COPY migrations/ migrations/
COPY scripts/ scripts/
COPY models/ models/
COPY rosstat/parser/input/cbr_releases.csv rosstat/parser/input/
COPY rosstat/parser/output/feature_catalog.csv rosstat/parser/output/features_monthly.csv rosstat/parser/output/macro_long.csv rosstat/parser/output/
COPY rosstat/availability-audit/output/rosstat_planned_release_lags_detail.csv rosstat/availability-audit/output/

FROM base AS checks
RUN uv sync --locked --no-cache
COPY tests/ tests/
USER service
CMD ["sh", "-ec", "ruff check --no-cache && mypy --cache-dir=/tmp/mypy && pytest -q -p no:cacheprovider"]

FROM base AS api
USER service
EXPOSE 8000
CMD ["sh", "-ec", "alembic upgrade head && python -m scripts.load_press_releases && python -m scripts.seed_model_version && exec uvicorn app.main:app --host 0.0.0.0 --port 8000"]
