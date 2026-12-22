FROM python:3.12-slim-bookworm

WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 APP_HOST=0.0.0.0

COPY app.py pricing.py ./
COPY web/ ./web/
COPY config/price.json ./config/price.json

USER 10001:10001
EXPOSE 8080
CMD ["python", "app.py"]
