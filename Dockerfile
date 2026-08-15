# syntax=docker/dockerfile:1

# ---- Builder stage --------------------------------------------------------
# Installs dependencies into an isolated virtualenv. Doing this in a separate
# stage keeps build-only tooling (pip caches, compilers pulled in by wheels)
# out of the final image — only the built virtualenv is carried forward.
FROM python:3.14-slim AS builder

# Faster, quieter, reproducible installs.
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Self-contained venv so it can be copied wholesale into the runtime stage.
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

WORKDIR /app
COPY requirements.txt ./
RUN pip install -r requirements.txt

# ---- Runtime stage --------------------------------------------------------
# Starts from a clean slim image and copies in only the virtualenv plus the
# code needed to serve requests. No build tools, no tests, no docs.
FROM python:3.14-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:$PATH"

# Bring the resolved dependencies over from the builder stage.
COPY --from=builder /opt/venv /opt/venv

WORKDIR /app

# Only the runtime essentials. requirements.txt is copied for provenance /
# reproducibility; tests/, docs/, .github/ and the rest never enter the image.
COPY requirements.txt ./
COPY app/ ./app/
COPY frontend/ ./frontend/

# Run as an unprivileged user rather than root. Created before CMD so the
# container process never runs with root privileges.
RUN useradd --create-home --uid 10001 appuser

# Dedicated writable location for the SQLite database. WORKDIR /app is root-owned
# and appuser cannot write to it, so the default relative "tasks.db" fails with
# "unable to open database file". Point the app at /data (owned by appuser) and
# declare it a volume so the database survives the container being replaced. The
# mkdir/chown runs while still root and before VOLUME, so the ownership is baked
# in and inherited by anonymous volumes, and before USER so appuser can write.
RUN mkdir -p /data && chown appuser:appuser /data
ENV TASK_TRACKER_DB=/data/tasks.db
VOLUME ["/data"]

USER appuser

# Document and serve on 8000; bind to 0.0.0.0 so the port is reachable from
# outside the container.
EXPOSE 8000

# Probe the /health endpoint (added specifically for container verification).
# Uses the venv Python via urllib rather than curl, which is not in the slim image;
# a non-200 or a connection error makes the command exit non-zero and the
# container is reported unhealthy.
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
    CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/health').status == 200 else 1)"

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
