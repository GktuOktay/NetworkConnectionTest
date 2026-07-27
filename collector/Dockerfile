FROM python:3.11-slim

WORKDIR /app

# ping is required; traceroute is best-effort (some mirrors 403 the package).
RUN apt-get update \
    && apt-get install -y --no-install-recommends iputils-ping \
    && (apt-get install -y --no-install-recommends traceroute \
        || apt-get install -y --no-install-recommends inetutils-traceroute \
        || echo "WARNING: traceroute package unavailable") \
    && rm -rf /var/lib/apt/lists/* \
    && mkdir -p /app/data

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY collector.py .

ENV BACKEND_URL=http://backend:8000
ENV API_KEY=dev-api-key
ENV COLLECTOR_DB_PATH=/app/data/collector.db

CMD ["python", "-u", "collector.py"]
