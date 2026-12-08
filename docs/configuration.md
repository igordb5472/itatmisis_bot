# Конфигурация

Конфигурация приложения описана в `src/bot/settings.py` классом `Settings`
(наследник `pydantic_settings.BaseSettings`). Значения читаются из переменных
окружения и из `.env`-файла.

```python
class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file_encoding="utf-8", env_file=".env")

    bot_token: SecretStr
    bot_name: str
    use_webhook: bool = False

    postgres_host: str
    postgres_db: str
    postgres_password: str
    postgres_port: int = 5432
    postgres_user: str
    redis_host: str
    redis_port: int = 6379

    secret: str
```

`BaseSettings` сопоставляет переменные окружения с полями без учёта регистра,
поэтому поля в нижнем регистре заполняются переменными `BOT_TOKEN`,
`POSTGRES_HOST` и т.д.

## Переменные окружения

| Переменная | Тип | Обяз. | По умолчанию | Назначение |
|------------|-----|:----:|--------------|------------|
| `BOT_TOKEN` | SecretStr | ✅ | — | Токен бота от @BotFather |
| `BOT_NAME` | str | ✅ | — | Имя бота без `@`; используется при генерации ссылок-приглашений |
| `USE_WEBHOOK` | bool | — | `False` | Флаг webhook (см. примечание) |
| `POSTGRES_HOST` | str | ✅ | — | Хост PostgreSQL |
| `POSTGRES_DB` | str | ✅ | — | Имя базы данных |
| `POSTGRES_PASSWORD` | str | ✅ | — | Пароль БД |
| `POSTGRES_PORT` | int | — | `5432` | Порт PostgreSQL |
| `POSTGRES_USER` | str | ✅ | — | Пользователь БД |
| `REDIS_HOST` | str | ✅ | — | Хост Redis |
| `REDIS_PORT` | int | — | `6379` | Порт Redis |
| `SECRET` | str | ✅ | — | Секретный ключ (см. примечание) |

> В README упоминается `.env.template`, но в репозитории его нет — создайте `.env`
> вручную по таблице выше.

В Docker-конфигурации `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`
используются официальным образом `postgres:15` для инициализации БД, поэтому
`.env` подключается к сервису `postgres` через `env_file`.

## Строки подключения

`Settings` предоставляет два хелпера:

```python
settings.build_postgres_dsn()
# postgresql://user:password@host:port/dbname  — передаётся в psycopg2.connect()

settings.redis_dsn()
# redis://host:port/0
```

DSN PostgreSQL используется в `src/bot/main.py`:

```python
settings = Settings()
print(settings.build_postgres_dsn())      # ⚠️ печатает DSN (с паролем) в лог
pg_connection = psycopg2.connect(settings.build_postgres_dsn())
```

## Примечания

- **`SECRET`.** Поле объявлено обязательным, но в коде нигде не используется
  (только читается в `Settings`). Указывайте непустое значение, чтобы проходила
  валидация.
- **`USE_WEBHOOK`.** Поле есть, но бот всегда запускается через `long polling`
  (`dp.start_polling(bot)`), webhook не реализован.
- **Redis.** Параметры Redis присутствуют в `Settings`, Redis поднимается в
  docker-compose, но код бота **не открывает соединение с Redis** (нет
  клиента/использования `redis_dsn()`). Расценивайте Redis как зарезервированный
  инфраструктурный сервис.
- **Отладочный вывод DSN.** `print(...)` в `src/bot/main.py` выводит строку
  подключения к БД вместе с паролем — учитывайте это при работе в проде.
