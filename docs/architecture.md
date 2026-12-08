# Архитектура

Проект построен по слоистой схеме: `bot` (Telegram-слой) → `controllers`
(бизнес-логика) → `repositories` (доступ к данным), плюс `utils` для общих
утилит. Слои связаны через dependency injection на основе aiogram middleware.

```
┌─────────────────────────────────────────────────────────────┐
│                         Telegram Bot                          │
└───────────────────────────────┬───────────────────────────────┘
                                │ updates (message / callback_query)
                                ▼
┌─────────────────────────────────────────────────────────────┐
│  bot/handlers   ← aiogram.Router (роутеры по разделам)        │
│  bot/keyboards  ← CallbackData-схемы + inline/reply клавиатуры │
│  bot/middlewares← внедрение репозиториев/контроллеров в data   │
└───────────────────────────────┬───────────────────────────────┘
                                │ контроллеры из data[...]
                                ▼
┌─────────────────────────────────────────────────────────────┐
│  controllers    ← бизнес-логика (Coworking / Club / User)     │
└───────────────────────────────┬───────────────────────────────┘
                                │ repos из конструктора
                                ▼
┌─────────────────────────────────────────────────────────────┐
│  repositories   ← Base (ABC) + Postgres реализация           │
└───────────────────────────────┬───────────────────────────────┘
                                │ psycopg2
                                ▼
                         PostgreSQL 15
```

Дополнительно `utils/` используется всеми слоями для рассылок, планировщика,
генерации ссылок/упоминаний и выгрузки статистики.

## Точка входа

`src/main.py`:

```python
import asyncio
from bot.main import main

if __name__ == "__main__":
    asyncio.run(main())
```

`src/bot/main.py::main()` — «сборочный» метод. Он:

1. создаёт `Settings()` и открывает единственное `psycopg2`-соединение
   (`pg_connection`), которое затем шарится между репозиториями;
2. создаёт `AsyncIOScheduler` и три репозитория:
   `UserRepositoryPostgres`, `CoworkingRepositoryPostgres`,
   `ClubRepositoryPostgres`;
3. создаёт `aiogram.Bot` (parse_mode=`HTML`) и `Dispatcher`;
4. настраивает i18n (`I18n(path="translations", default_locale="ru")`) и
   подключает `Localization` middleware через `locale.setup(dp)`;
5. регистрирует middleware (см. ниже);
6. подключает роутеры: `common, coworking, profile, club, itam, broadcast`;
7. запускает планировщик и `dp.start_polling(bot)`.

В `finally`-блоке соединение с БД закрывается, планировщик останавливается,
сессия бота закрывается.

> `admins = user_repo.get_admins()` в `main()` вычисляется, но не используется
> (задел на будущее/уведомления).

## Middleware и внедрение зависимостей

Обработчики получают зависимости не через импорты, а как именованные аргументы —
их кладёт в `data` соответствующий middleware. Порядок регистрации в
`src/bot/main.py`:

```python
# внешние (outer) — срабатывают до фильтров и для всех типов update
dp.update.outer_middleware(SettingsMiddleware(settings))
dp.update.outer_middleware(BotMiddleware(bot))
dp.update.outer_middleware(UserMiddleware(user_repo))

# обычные — только для подходящих событий
dp.update.middleware(CoworkingMiddleware(user_repo, coworking_repo))
dp.update.middleware(ClubMiddleware(user_repo, club_repo))
dp.update.middleware(SchedulerMiddleware(scheduler))
```

| Middleware | Кладёт в `data` | Назначение |
|------------|-----------------|------------|
| `Localization` (`locale.setup`) | — | Определяет язык по `tg_user.language_code` |
| `SettingsMiddleware` | `settings` | Доступ к конфигурации |
| `BotMiddleware` | `bot` | Экземпляр `aiogram.Bot` (нужен для рассылок) |
| `UserMiddleware` | `user_repo`, `tg_user` | Сохраняет пользователя в БД при каждом апдейте, загружает его профиль |
| `CoworkingMiddleware` | `coworking_controller` | `CoworkingController` с репозиториями |
| `ClubMiddleware` | `club_controller` | `ClubController` с репозиториями |
| `SchedulerMiddleware` | `scheduler` | `AsyncIOScheduler` для планирования задач |

`UserMiddleware` перед вызовом обработчика выполняет
`user_repo.save_user(...)` (upsert пользователя Telegram) и грузит
`tg_user = user_repo.get_user(id, include_profile=True)`. Благодаря этому в любом
обработчике можно объявить параметр `tg_user: TelegramUser`.

## Поток обработки одного update

1. Приходит `update` → выполняется цепочка outer-middleware
   (`Localization`, `Settings`, `Bot`, `User`).
2. `UserMiddleware` сохраняет/обновляет пользователя и кладёт `tg_user`.
3. Срабатывают обычные middleware → в `data` появляются контроллеры и scheduler.
4. Роутер подбирает обработчик по фильтру (`Command`, `F.text == ...`,
   `CallbackData.filter(...)`), aiogram инжектит в него именованные аргументы из
   `data` и из фильтров (`message`, `callback`, `callback_data`, `state`).
5. Обработчик вызывает методы контроллера, формирует текст/клавиатуру и отвечает
   пользователю.
6. Тексты оборачиваются в `_()` (`aiogram.utils.i18n.gettext`) для перевода.

## FSM (машина состояний)

Для пошагового ввода используются `StatesGroup` aiogram:

- `CoworkingStatusState.duration` — ввод времени закрытия коворкинга;
- `ProfileForm.*` — редактирование полей профиля;
- `ProfileAdminForm.timestamp` — ввод даты среза для экспорта;
- `BroadcastStates.*` — ввод текста/даты/подтверждение рассылки.

Состояние хранится в памяти процесса (без persistence), т.е. сбрасывается при
рестарте бота.

## Соответствие README и кода

Основной `readme.md` и `src/README.md` описывают модули в общих чертах. Уточнения
по фактической структуре:

- В `src/README.md` репозитории перечислены плоско (`repositories/users.py`),
  но фактически каждый домен — это подпакет `repositories/<domain>/` с файлами
  `base.py`, `models.py`, `postgres.py`, `__init__.py`.
- `controllers/user.py` (`UserController`) — заглушка: методы кидают
  `NotImplementedError` и в текущем сценарии не используются (профиль
  обрабатывается напрямую через `UserRepositoryBase` в `profile.py`).

