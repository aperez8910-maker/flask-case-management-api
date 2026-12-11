FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

RUN groupadd --system appgroup && \
    useradd --system --create-home --home-dir /home/appuser --gid appgroup appuser

COPY --chown=appuser:appgroup . .

ENV HOME=/home/appuser

USER appuser

EXPOSE 8000

CMD ["/bin/sh", "/app/scripts/start.sh"]
