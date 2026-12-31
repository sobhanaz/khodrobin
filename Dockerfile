# syntax=docker/dockerfile:1.7
#
# The evidence engine's image: nurbala/ and the API that serves it (webapp/api).
# Built from the repository root, because it carries the crawler's bridge too: the
# seed crawl is turned into a corpus here, so that a server whose first crawl has
# not finished serves real listings and not an empty page.
FROM python:3.12-slim-bookworm AS engine

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /app

COPY webapp/requirements.txt webapp/requirements.txt
RUN pip install numpy -r webapp/requirements.txt

COPY pyproject.toml ./
COPY nurbala/ nurbala/
COPY webapp/__init__.py webapp/role.py webapp/
COPY webapp/api/ webapp/api/
COPY scripts/__init__.py scripts/catalog_load.py scripts/
COPY data/corpora/ data/corpora/
COPY data/seed/ data/seed/
COPY services/crawler/build_corpus.py services/crawler/build_index.py services/crawler/extract.py \
     services/crawler/normalize.py services/crawler/plausibility.py services/crawler/vocab.py services/crawler/
RUN python services/crawler/build_corpus.py --raw data/seed/listings.seed.jsonl --out data/seed/corpus.json

# The commit the image was built from; /api/health says it.
ARG NURBALA_BUILD=
ENV NURBALA_BUILD=${NURBALA_BUILD}

RUN useradd --system --uid 10001 --no-create-home --home-dir /nonexistent --shell /usr/sbin/nologin nurbala
USER nurbala
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD ["python", "-m", "webapp.role", "healthcheck"]
ENTRYPOINT ["python", "-m", "webapp.role"]
CMD ["api"]
