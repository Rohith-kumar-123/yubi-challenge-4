FROM python:3.10.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    USE_TF=0

WORKDIR /app

COPY requirements.lock .

RUN python -m pip install --no-cache-dir -r requirements.lock \
    && python -m pip install --no-cache-dir pytest==9.2.0

COPY . .

CMD ["python", "-m", "pytest", "-q"]
