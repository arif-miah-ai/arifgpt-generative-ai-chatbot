FROM python:3.11-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PIP_NO_CACHE_DIR=1
WORKDIR /app
COPY requirements-api.txt .
RUN pip install -r requirements-api.txt
COPY app ./app
RUN mkdir -p /app/data && groupadd -r arifgpt && useradd -r -g arifgpt arifgpt && chown -R arifgpt:arifgpt /app
USER arifgpt
ENV HOST=0.0.0.0 PORT=8000 DATABASE_PATH=/app/data/arifgpt.sqlite3
EXPOSE 8000
CMD ["python", "-m", "app"]
