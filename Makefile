.PHONY: help up down logs seed test test-engine test-services lint fmt site crawl eval

PY ?= python3

help: ## Show this help
	@grep -hE '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN{FS=":.*?## "}{printf "  \033[36m%-14s\033[0m %s\n", $$1, $$2}'

seed: ## Build the index and the engine's corpus from the seed crawl
	$(PY) services/crawler/build_index.py --raw data/seed/listings.seed.jsonl --out services/api/data/index.json
	$(PY) services/crawler/build_corpus.py --raw data/seed/listings.seed.jsonl --out data/seed/corpus.json

up: seed ## Build and start the whole site on http://localhost:8088
	docker compose up -d --build --wait

down: ## Stop it
	docker compose down

logs: ## Tail all logs
	docker compose logs -f --tail=100

test: test-engine test-services ## Run every test suite

test-engine: ## The evidence engine, its API and the site's screens
	$(PY) tests/run_all.py

test-services: ## The crawler, the search, the accounts and the explanation guard
	cd services/crawler && $(PY) -m pytest -q
	cd services/ai && $(PY) -m pytest -q tests
	cd services/api && go test -race ./...
	cd services/auth && go test -race ./...

lint: ## Vet, format-check, type-check
	cd services/api && go vet ./... && test -z "$$(gofmt -l .)"
	cd services/auth && go vet ./... && test -z "$$(gofmt -l .)"
	cd webapp/web && npm run typecheck && npm run lint

fmt: ## Format the Go services
	gofmt -w services/api services/auth

site: ## The site alone, against services running on this machine
	cd webapp/web && npm run dev

crawl: ## A live crawl of the five sites, robots.txt first
	cd services/crawler && $(PY) run.py --out ../../data/raw/listings.jsonl --pages 2 --cities tehran

# Grades the endpoint people reach, not a library: a parser's unit test can pass
# while the route to it is broken. The messy set's floor is 83 because two of its
# cases need numbers written as words, which its rules do not read.
API ?= https://khodrobin.noxioai.com
eval: ## Grade Persian query understanding against the golden sets
	@set -e; cd services/ai/evals; \
	  $(PY) run_eval.py --api $(API) --golden golden_intents.jsonl --json report_literal.json --threshold 100; \
	  $(PY) run_eval.py --api $(API) --golden golden_intents_hard.jsonl --json report_hard.json --threshold 100; \
	  $(PY) run_eval.py --api $(API) --golden golden_intents_messy.jsonl --json report_messy.json --threshold 83
