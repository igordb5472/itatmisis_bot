# Установка и запуск

## Требования

- **Python 3.11** (образ в `docker/Dockerfile` — `python:3.11.7-alpine`).
- **PostgreSQL 15** — основное хранилище (см. [database.md](database.md)).
- **Redis** — сервис поднимается в Docker-окружении (детали — в
  [configuration.md](configuration.md#примечание-о-redis)).
- Аккаунт Telegram-бота и его токен (получить у [@BotFather](https://t.me/BotFather)).
- Доступные зависимости из `requirements/`:
  - `base.txt` — pydantic, pydantic-settings, python-dotenv, aiogram, Babel, apscheduler;
  - `dev.txt` — psycopg2-binary, mypy, black + `base.txt`;
  - `production.txt` — psycopg2-binary + `base.txt`.

## Локальный запуск

```bash
# 1. клонировать репозиторий и перейти в каталог
git clone <repo-url>
cd itatmisis_bot

# 2. создать и активировать виртуальное окружение
python -m venv venv
source venv/bin/activate        # Linux/macOS
.\venv\Scripts\activate          # Windows

# 3. установить зависимости
pip install -r requirements/dev.txt
```

Создайте файл `.env` в корне проекта (шаблон переменных описан в
[configuration.md](configuration.md)):

```
BOT_TOKEN='...'
BOT_NAME='...'
POSTGRES_USER='...'
POSTGRES_PASSWORD='...'
POSTGRES_DB='...'
POSTGRES_HOST='localhost'
REDIS_HOST='localhost'
SECRET='...'
```

> ⚠️ Файл `.env` указан в `.gitignore`. Никогда не коммитьте реальные секреты.

Подготовьте базу данных:

```bash
createdb your_db_name
psql -d your_db_name -f postgres/create_tables.sql
```

Поднимите Redis (нужен по инструкции проекта):

```bash
sudo systemctl start redis
```

Запустите бота:

```bash
make run           # эквивалент: $(PYTHON) src/main.py (python из .venv)
```

или напрямую:

```bash
python src/main.py
```

> Точка входа — `src/main.py`. Она добавляет `src/` в `sys.path` (каталог скрипта),
> поэтому пакеты импортируются как `bot.*`, `controllers.*`, `repositories.*`,
> `utils.*`. Запускайте бота из любой директории, но так, чтобы настройки и
> `translations/` резолвились корректно (см. примечания ниже).

## Запуск в Docker

В проекте два compose-файла:

- `docker/docker-compose-dev.yaml` — для разработки (isolation, проброс портов);
- `docker/docker-compose-prod.yaml` — для продакшена.

Оба поднимают три сервиса: `postgres` (PostgreSQL 15), `redis` и `bot`.

### Разработка

```bash
make dev-db      # поднять postgres + redis
make dev-build   # собрать и запустить bot
make dev-logs    # смотреть логи
make dev-down    # остановить всё
```

Dev-окружение монтирует каталог проекта в контейнер (`../:/code`), поэтому
изменения в коде подхватываются без пересборки образа. Внутри контейнера
переменные окружения переопределяют хосты:

```
POSTGRES_HOST=postgres
POSTGRES_PORT=5432
REDIS_HOST=redis
```

`postgres` в dev-режиме автоматически применяет `postgres/create_tables.sql`
(монтируется в `/docker-entrypoint-initdb.d/`) при первой инициализации тома.

### Продакшен

```bash
make prod-build   # docker compose -f docker/docker-compose-prod.yaml up -d --build
make prod-logs
```

В prod-конфигурации бот работает с `network_mode: host`, а сервисы доступны на
локальных портах:

- PostgreSQL — `127.0.0.1:5322`;
- Redis — `127.0.0.1:6399`.

## Команды Makefile

| Команда | Действие |
|---------|----------|
| `make run` | Запуск бота локально: `$(PYTHON) src/main.py` (по умолчанию — python из `.venv`) |
| `make i18n` | Извлечь строки (`pybabel extract`) и инициализировать `ru`/`en` |
| `make i18n-update` | Обновить `.po` из нового `messages.pot` |
| `make i18n-compile` | Скомпилировать `.mo` из `.po` |
| `make dev-db` | Поднять `postgres` + `redis` (dev) |
| `make dev-build` | Собрать и запустить `bot` (dev) |
| `make dev-logs` | Логи dev-окружения |
| `make dev-down` | Остановить dev-окружение |
| `make prod-build` | Собрать и запустить прод-окружение |
| `make prod-logs` | Логи прод-окружения |

## Важные примечания

- **`make run` и выбор интерпретатора.** Цель `run` вызывает `$(PYTHON)`, а не
  `python3`: на Windows `python3.exe` — заглушка Microsoft Store, которая падает с
  `Python was not found`. По умолчанию `PYTHON` указывает на интерпретатор из
  `.venv` (`$(CURDIR)/.venv/Scripts/python.exe` на Windows,
  `$(CURDIR)/.venv/bin/python` на Unix), а если venv нет — на `python` из `PATH`.
  Переопределение: `make run PYTHON=python`.

- **Рабочая директория.** В `src/bot/main.py` вызывается
  `dotenv.load_dotenv("../.env")`, а `Settings` читает `.env` из текущей
  директории (`env_file=".env"`). В Docker `WORKDIR=/code` (корень репозитория),
  поэтому всё резолвится штатно. При локальном запуске из `src/` путь `../.env`
  указывает на корень проекта. Держите `.env` в корне.
- **Локализация.** `I18n(path="translations", ...)` использует относительный путь,
  т.е. `translations/` должен быть доступен из текущей рабочей директории
  (в Docker это `/code/translations`).
- **Переводы.** Перед запуском убедитесь, что `.mo` скомпилированы
  (`make i18n-compile`) — иначе сообщения будут выводиться без перевода. Файлы
  `.mo` уже присутствуют в `translations/*/LC_MESSAGES/`.
- **Выгрузки.** `utils.stats.users_table` создаёт CSV прямо в текущей рабочей
  директории; в репозитории есть пустая папка `exports/` для таких файлов.
