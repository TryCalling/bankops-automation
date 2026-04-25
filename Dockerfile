FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends build-essential curl libpq-dev \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml README.md ./
COPY src ./src
COPY alembic.ini ./
COPY alembic ./alembic
COPY docs ./docs
COPY examples ./examples
COPY infra ./infra
COPY generated ./generated

RUN pip install --upgrade pip \
    && pip install .

CMD ["uvicorn", "bankops_release_control_platform.api:app", "--host", "0.0.0.0", "--port", "8000"]
