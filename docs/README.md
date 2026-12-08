# Документация ITAM Telegram Bot

Добро пожаловать в документацию **ITAM Telegram Bot** — многофункционального
Telegram-бота для управления коворкинг-пространством, клубами и профилями
пользователей. Бот поддерживает несколько языков (i18n), рассылки, планировщик
задач и административную панель с разграничением прав.

## Что внутри

Этот каталог содержит подробное описание проекта: от установки и конфигурации
до внутреннего устройства слоёв кода.

| Документ | О чём |
|----------|-------|
| [getting-started.md](getting-started.md) | Установка, `.env`, PostgreSQL, запуск локально и в Docker, команды `make` |
| [configuration.md](configuration.md) | Переменные окружения и модель `Settings` |
| [architecture.md](architecture.md) | Слои приложения, точка входа, поток обработки запроса, DI через middleware |
| [bot-layer.md](bot-layer.md) | Обработчики, клавиатуры, callback-данные, middleware и пользовательские сценарии |
| [data-layer.md](data-layer.md) | Репозитории, контроллеры, модели данных |
| [database.md](database.md) | Схема базы данных PostgreSQL |
| [scheduling-and-broadcast.md](scheduling-and-broadcast.md) | APScheduler-задачи и система рассылок |
| [i18n.md](i18n.md) | Система локализации (Babel / aiogram i18n) |
| [development.md](development.md) | Правила разработки, как добавить фичу, известные нюансы |

## Кратко о проекте

- **Язык/стек:** Python 3.11, [aiogram 3](https://docs.aiogram.dev/), PostgreSQL 15,
  APScheduler, Babel (i18n), pydantic / pydantic-settings.
- **Возможности:**
  - управление коворкинг-пространством (открытие/закрытие, автозакрытие в 22:00,
    уведомления подписчикам);
  - информация о клубах и подписка на их уведомления;
  - профиль пользователя (ФИО, почта, группа, навыки, направления, менторство и т.д.);
  - административная панель с пригласительными кодами и правами по разделам;
  - произвольные и запланированные рассылки;
  - многоязычность (`ru`/`en`).

## Структура репозитория

```
itatmisis_bot/
├── src/                    # исходный код
│   ├── main.py             # точка входа (asyncio.run)
│   ├── bot/                # слой Telegram-бота
│   │   ├── main.py         # сборка бота: репозитории, middleware, роутеры
│   │   ├── settings.py     # конфигурация (pydantic-settings)
│   │   ├── handlers/       # обработчики (common, coworking, profile, club, itam, broadcast)
│   │   ├── keyboards/      # inline/reply клавиатуры и CallbackData-схемы
│   │   └── middlewares/    # внедрение зависимостей через middleware
│   ├── controllers/        # бизнес-логика (coworking, club, user)
│   ├── repositories/       # доступ к данным (users, coworking, club)
│   └── utils/              # утилиты (рассылки, планировщик, ссылки, статистика)
├── translations/           # локализация (.po/.mo, messages.pot)
├── docker/                 # Dockerfile и docker-compose (dev/prod)
├── postgres/               # create_tables.sql и описание схемы
├── exports/                # выгрузки (CSV)
├── requirements/           # base / dev / production
├── Makefile                # команды i18n, docker, запуск
├── readme.md               # основной README проекта
└── CONTRIBUTING.md         # правила внесения вклада
```

## Быстрый старт

```bash
# 1. зависимости
pip install -r requirements/dev.txt

# 2. .env (см. configuration.md)
# 3. поднять PostgreSQL 15 и применить схему
psql -d your_db -f postgres/create_tables.sql

# 4. запуск
make run
```

Полная инструкция — в [getting-started.md](getting-started.md).
