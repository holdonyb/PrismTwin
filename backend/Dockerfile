FROM python:3.11-slim

WORKDIR /app

COPY pyproject.toml ./
COPY prismtwin ./prismtwin

RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir .

ENV PORT=8080
ENV PRISMTWIN_DB_PATH=/tmp/prismtwin.db

EXPOSE 8080

CMD ["sh", "-c", "uvicorn prismtwin.api.app:app --host 0.0.0.0 --port ${PORT}"]
