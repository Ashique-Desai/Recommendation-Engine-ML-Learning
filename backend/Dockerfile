# Works on Render, Hugging Face Spaces (Docker), Koyeb, Fly.io, Cloud Run...
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY scripts ./scripts
COPY data ./data

# Train persisted models at build time so the container starts in seconds.
RUN python -m scripts.train

# Render/Koyeb/Cloud Run inject $PORT; Hugging Face Spaces expects 7860.
ENV PORT=7860
EXPOSE 7860
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT} --proxy-headers"]
