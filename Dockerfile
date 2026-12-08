# ---------- Stage 1: builder (installs the Python packages) ----------
FROM python:3.12-slim AS builder

ENV PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

COPY requirements.txt .
RUN pip install -r requirements.txt

# ---------- Stage 2: runtime (the final, clean image) ----------
FROM python:3.12-slim AS runtime

ENV PATH="/opt/venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    DBT_PROFILES_DIR=/app/docker

RUN useradd --create-home --uid 1000 appuser

# Only the finished virtual environment is copied from the builder stage
COPY --from=builder /opt/venv /opt/venv

WORKDIR /app
RUN chown appuser:appuser /app

# Project code (changes often, so it comes after the slow pip step)
COPY --chown=appuser:appuser docker ./docker
COPY --chown=appuser:appuser contracts ./contracts
COPY --chown=appuser:appuser quality ./quality
COPY --chown=appuser:appuser pfe_radar ./pfe_radar

USER appuser

# Default command: dbt build, then the Great Expectations quality gate
CMD ["bash", "quality/run_pipeline.sh"]
