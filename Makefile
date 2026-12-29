.DEFAULT_GOAL := help
COMPOSE := docker compose
RUN := $(COMPOSE) exec web

export APP_UID := $(shell id -u)
export APP_GID := $(shell id -g)

help: ## Show this list
	@grep -hE '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | sort | awk -F ':.*## ' '{printf "  %-12s %s\n", $$1, $$2}'

up: ## Build and start everything
	$(COMPOSE) up -d --build --wait

down: ## Stop everything
	$(COMPOSE) down

logs: ## Follow the logs
	$(COMPOSE) logs -f web

shell: ## Open a Flask shell
	$(RUN) flask --app wsgi shell

seed: ## Add sample data
	$(RUN) flask --app wsgi seed

migration: ## Create a migration: make migration m="add tags"
	$(RUN) flask --app wsgi db migrate -m "$(m)"

migrate: ## Apply migrations
	$(RUN) flask --app wsgi db upgrade

test: ## Run the tests with coverage
	$(RUN) pytest --cov

lint: ## Check style
	$(RUN) sh -c "ruff check . && ruff format --check ."

format: ## Fix style
	$(RUN) sh -c "ruff check --fix . && ruff format ."

.PHONY: help up down logs shell seed migration migrate test lint format
