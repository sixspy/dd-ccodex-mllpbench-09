FROM python:3.12-slim
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends curl && rm -rf /var/lib/apt/lists/*
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
RUN mkdir -p /app/static/assets/vendor && \
    curl -fsSL -o /app/static/assets/vendor/vue.global.prod.js \
    https://unpkg.com/vue@3/dist/vue.global.prod.js
COPY . .
ENV MLLPBENCH_DB=/data/mllpbench.sqlite
ENV MLLPBENCH_FIXTURES=/app/fixtures
ENV PYTHONPATH=/app/backend
EXPOSE 15426
CMD ["uvicorn", "mllpbench.app:app", "--host", "0.0.0.0", "--port", "15426"]