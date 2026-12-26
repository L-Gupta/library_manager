FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# Install dependencies first so this layer is cached between code changes
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

# Run as an unprivileged user
RUN useradd --create-home --uid 1000 appuser && chown -R appuser /app
USER appuser

EXPOSE 8501

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8501/_stcore/health')"

# Bring the database up to date, set up the admin login from .env, then start.
# A mistake in the admin settings is printed in the log and doesn't stop the app.
CMD ["sh", "-c", "alembic upgrade head && { python backend/src/staff.py sync-admin || true; } && exec streamlit run frontend/app.py --server.address=0.0.0.0 --server.port=8501 --server.headless=true"]
