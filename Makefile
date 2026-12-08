project_dir := .
bot_dir := ./src/bot
translations_dir := ./translations

# Интерпретатор Python: сначала виртуальное окружение проекта, затем python из PATH.
# На Windows нельзя полагаться на python3 (это заглушка Microsoft Store),
# поэтому берётся python из .venv (абсолютный путь — cmd.exe не понимает
# относительный путь с прямыми слэшами). Переопределяется из командной строки:
#   make run PYTHON=python
VENV_PYTHON := $(firstword $(wildcard $(CURDIR)/.venv/Scripts/python.exe) $(wildcard $(CURDIR)/.venv/bin/python))
PYTHON ?= $(if $(VENV_PYTHON),$(VENV_PYTHON),python)

.PHONY: i18n
i18n:
	$(PYTHON) -m babel.messages.frontend extract --input-dirs='$(bot_dir)' -o '$(translations_dir)/messages.pot'
	$(PYTHON) -m babel.messages.frontend init -i $(translations_dir)/messages.pot -d $(translations_dir) -D messages -l ru
	$(PYTHON) -m babel.messages.frontend init -i $(translations_dir)/messages.pot -d $(translations_dir) -D messages -l en

.PHONY: i18n-compile
i18n-compile:
	$(PYTHON) -m babel.messages.frontend compile -d $(translations_dir) -D messages

.PHONY: i18n-update
i18n-update:
	$(PYTHON) -m babel.messages.frontend extract --input-dirs='$(bot_dir)' -o '$(translations_dir)/messages.pot'
	$(PYTHON) -m babel.messages.frontend update -i $(translations_dir)/messages.pot -d $(translations_dir) -D messages

.PHONY: prod-build
prod-build:
	docker compose -f docker/docker-compose-prod.yaml up -d --build

.PHONY: prod-logs
prod-logs:
	docker compose -f docker/docker-compose-prod.yaml logs -f

.PHONY: dev-db
dev-db:
	docker compose -f docker/docker-compose-dev.yaml up -d postgres redis

.PHONY: dev-build
dev-build:
	docker compose -f docker/docker-compose-dev.yaml up -d --build bot

.PHONY: dev-logs
dev-logs:
	docker compose -f docker/docker-compose-dev.yaml logs -f

.PHONY: dev-down
dev-down:
	docker compose -f docker/docker-compose-dev.yaml down

.PHONY: run
run:
	$(PYTHON) src/main.py