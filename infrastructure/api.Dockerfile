# Build from the repository root: docker compose build api
FROM python:3.11.18-slim-trixie
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1

# Packages change rarely, so they are installed first and Docker can reuse this step.
COPY pyproject.toml ./
# Keep the matching FOX library. sumo-data 1.29.0.1 bundles a different SONAME.
RUN pip install --no-cache-dir . eclipse-sumo==1.29.0 sumo-data==1.29.0

# The SUMO wheel bundles FOX, but even its headless tools link to X11 and GL.
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        libatomic1 libexpat1 libgl1 libx11-6 libxext6 libxrender1 \
    && rm -rf /var/lib/apt/lists/*

COPY contracts ./contracts
COPY data/manifests ./data/manifests
COPY data/fixtures ./data/fixtures
COPY backend ./backend
COPY ml ./ml
COPY ingestion ./ingestion
COPY simulation ./simulation
# The CCTV page reads its settings here. The rest of cv/ needs the detector, which this image does not have.
COPY cv/configs ./cv/configs

# Run as a normal user, who can write only to /state.
RUN useradd --create-home app && mkdir /state && chown app /state
ENV TT_DATABASE_PATH=/state/app.sqlite3
USER app
RUN netconvert --version && sumo --version

EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=3s --start-period=10s \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/v1/health', timeout=2)"]
CMD ["uvicorn", "backend.app.main:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000"]
