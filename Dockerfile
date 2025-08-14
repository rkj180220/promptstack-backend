FROM python:3.11-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

RUN apt-get update && apt-get install -y --no-install-recommends curl build-essential libpq-dev && rm -rf /var/lib/apt/lists/*

COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

COPY app /app/app
COPY prisma /app/prisma

ENV API_DATABASE_URL=${API_DATABASE_URL:-sqlite:///./dev.db}
EXPOSE 8000

ENV DATABASE_URL=${DATABASE_URL}
RUN pip install prisma && python -m prisma generate
CMD ["sh", "-c", "python -m prisma db push && uvicorn app.main:app --host 0.0.0.0 --port 8000"]


