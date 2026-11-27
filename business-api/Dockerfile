FROM python:3.13-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    BUSINESS_API_SCHEMA=authority_lab

WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt \
    && useradd --uid 10001 --create-home app \
    && mkdir -p /data \
    && chown app:app /data

COPY business-api/business_api/ ./business_api/
COPY gateway/authorization_gateway/ ./authorization_gateway/
COPY recording/experiment_recording/ ./experiment_recording/
COPY shared/authority_common/ ./authority_common/
COPY business-api/docker-entrypoint.py ./docker-entrypoint.py

USER app
EXPOSE 8000

HEALTHCHECK --interval=10s --timeout=5s --start-period=10s --retries=6 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3).close()"]

ENTRYPOINT ["python", "/app/docker-entrypoint.py"]
CMD ["serve"]
