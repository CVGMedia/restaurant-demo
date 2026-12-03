# OfferteMotor app: webhook server + dashboard + built-in scheduler.
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY offertemotor/ offertemotor/
COPY examples/ examples/
ENV PYTHONUNBUFFERED=1 \
    OFFERTEMOTOR_DB=/data/offertemotor.sqlite3
# The host sets PORT. --live: real email; --scheduler: follow-ups + monthly reports run by themselves.
CMD ["sh", "-c", "python -m offertemotor serve --live --scheduler --host 0.0.0.0 --port ${PORT:-8080}"]
