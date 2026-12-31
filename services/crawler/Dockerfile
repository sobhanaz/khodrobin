# Build context is the repo root: the seed snapshot is baked in, and the engine's
# package, whose robots gate and classifiers the crawler uses.
FROM python:3.12-slim
WORKDIR /app
COPY services/crawler/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY services/crawler/ ./
COPY nurbala/ ./nurbala/
# The seed guarantees a non-empty index on first boot, before any crawl has run.
COPY data/seed/ /seed/
ENTRYPOINT ["python", "-u", "schedule.py"]
