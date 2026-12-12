COMPOSE := docker compose
POETRY_IMAGE := payment-gateway-poetry

.PHONY: build
build:
	$(COMPOSE) build api test

.PHONY: up
up:
	$(COMPOSE) up -d --build api bank_simulator

.PHONY: down
down:
	$(COMPOSE) down

.PHONY: logs
logs:
	$(COMPOSE) logs -f api

.PHONY: test
test:
	$(COMPOSE) run --rm --build test

# Regenerates poetry.lock inside a container, after editing pyproject.toml.
.PHONY: lock
lock:
	docker build --target poetry -t $(POETRY_IMAGE) .
	docker run --rm -v "$(CURDIR)":/app -w /app $(POETRY_IMAGE) /opt/poetry/bin/poetry lock
