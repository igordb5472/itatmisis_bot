# База данных

СУБД — **PostgreSQL 15**. Схема создаётся скриптом `postgres/create_tables.sql`
(все `create table if not exists`). В dev-Docker он автоматически применяется
при инициализации контейнера `postgres` (монтируется в
`/docker-entrypoint-initdb.d/`).

## ER-обзор

```
telegram_users 1───1 profiles          (user_id → telegram_users.id, on delete cascade)
telegram_users 1───1 subscriptions     (id → telegram_users.id, on delete cascade)
telegram_users 1───* coworking         (responsible_id → telegram_users.id)
telegram_users 1───* admin_invite_codes(admin_id → telegram_users.id, on delete cascade)
clubs          1───* clubs_additional_links (club_id → clubs.id, on delete cascade)
telegram_users *───* admin_rights      (через admin_rights_users)
```

## Таблицы

### `telegram_users`

Основной справочник пользователей Telegram.

| Колонка | Тип | Описание |
|---------|-----|----------|
| `id` | BIGINT PK | Telegram id |
| `first_name` | text NOT NULL | Имя |
| `username` | text | @username |
| `last_name` | text | Фамилия |
| `language_code` | text | Код языка (для i18n) |
| `is_premium` | bool | Telegram Premium |
| `is_admin` | bool | Является ли админом |
| `timestamp` | timestamptz | Время регистрации (default `current_timestamp`) |

### `profiles`

Расширенная информация профиля (1:1 с `telegram_users`).

| Колонка | Тип | Описание |
|---------|-----|----------|
| `user_id` | BIGINT PK → `telegram_users.id` | Владелец (cascade) |
| `fio` | text | ФИО |
| `email` | text | Почта (валидируется как `@edu.misis.ru`) |
| `educational_group` | text | Учебная группа |
| `portfolio_link` | text | Ссылка на портфолио |
| `majors` | text[] | Направления разработки |
| `external_links` | text[] | Внешние ссылки |
| `skills` | text[] | Стек/навыки |
| `mentor` | boolean | Готовность менторить |
| `company` | text | Компания/должность |

### `subscriptions`

Флаги подписок пользователя на уведомления (1:1 с `telegram_users`).

| Колонка | Тип | Описание |
|---------|-----|----------|
| `id` | BIGINT PK → `telegram_users.id` | Владелец (cascade) |
| `coworking` | boolean | Подписка на статус коворкинга |
| `hack_club` | boolean | Клуб хакатонов |
| `design_club` | boolean | Дизайн-клуб |
| `gamedev_club` | boolean | Геймдев-клуб |
| `ai_club` | boolean | AI Knowledge клуб |
| `robot_club` | boolean | Клуб робототехники |
| `itam_digest` | boolean | Дайджест ITAM |

> Запись в `subscriptions` создаётся автоматически в `save_user` при первом
> появлении пользователя.

### `coworking`

История статусов коворкинга (каждое изменение — новая строка).

| Колонка | Тип | Описание |
|---------|-----|----------|
| `id` | serial PK | Идентификатор записи |
| `status` | text NOT NULL | `open` / `close` |
| `responsible_id` | BIGINT → `telegram_users.id` | Ответственный |
| `duration` | integer | Минуты, на которые закрыт (nullable) |
| `created_at` | timestamp NOT NULL | Время фиксации статуса |

### `clubs`

Справочник клубов.

| Колонка | Тип | Описание |
|---------|-----|----------|
| `id` | serial PK | Идентификатор |
| `name` | text NOT NULL | Имя клуба (используется как ключ подписки) |
| `description` | text NOT NULL | Описание |
| `chat_link` | text NOT NULL | Ссылка на чат |
| `created_at` | timestamp NOT NULL | Время создания |

### `clubs_additional_links`

Дополнительные кнопки-ссылки клуба.

| Колонка | Тип | Описание |
|---------|-----|----------|
| `id` | serial PK | Идентификатор |
| `club_id` | BIGINT → `clubs.id` | Клуб (cascade) |
| `link` | text NOT NULL | URL |
| `button_name` | text NOT NULL | Текст кнопки |
| `created_at` | timestamp NOT NULL | Время создания |

### `admin_invite_codes`

Пригласительные коды для выдачи админ-прав.

| Колонка | Тип | Описание |
|---------|-----|----------|
| `id` | serial PK | Идентификатор |
| `code` | text | Код (md5 admin_id+uuid) |
| `rights_ids` | BIGINT[] NOT NULL | Список id прав, выдаваемых по коду |
| `admin_id` | BIGINT → `telegram_users.id` | Создатель кода (cascade) |
| `user_id` | BIGINT → `telegram_users.id` | Кто активировал (cascade, nullable) |
| `created_at` | timestamptz NOT NULL | Создан |
| `activated_at` | timestamptz | Активирован (null = свободен) |

### `admin_rights`

Справочник прав администратора.

| Колонка | Тип | Описание |
|---------|-----|----------|
| `id` | serial PK | Идентификатор |
| `name` | text NOT NULL | Имя права (`coworking`, `profiles`, `hack_club`, …) |

### `admin_rights_users`

Связь пользователей и прав (многие-ко-многим).

| Колонка | Тип | Описание |
|---------|-----|----------|
| `id` | serial PK | Идентификатор |
| `user_id` | BIGINT → `telegram_users.id` | Пользователь (cascade) |
| `right_id` | BIGINT → `admin_rights.id` | Право (cascade) |

## Применение схемы и обслуживание

```bash
# создать БД и применить схему
createdb your_db_name
psql -d your_db_name -f postgres/create_tables.sql

# проверка подключения
psql -h localhost -U your_user -d your_db_name

# бэкап / восстановление
pg_dump -h localhost -U your_user -d your_db_name > backup.sql
psql -h localhost -U your_user -d your_db_name < backup.sql
```

> Скрипт идемпотентен за счёт `if not exists`, но **не** содержит `ALTER`-миграций.
> При изменении структуры правьте `create_tables.sql` и применяйте вручную
> (см. [development.md](development.md#миграции)).

## Соответствие коду

- `telegram_users` / `profiles` / `subscriptions` / `admin_*` → `UserRepositoryPostgres`.
- `coworking` → `CoworkingRepositoryPostgres`.
- `clubs` / `clubs_additional_links` / `subscriptions` (клубные флаги) →
  `ClubRepositoryPostgres`.
