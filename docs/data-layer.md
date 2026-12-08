# Слой данных: репозитории и контроллеры

Слой данных состоит из **репозиториев** (инкапсулируют SQL и psycopg2) и
**контроллеров** (тонкая бизнес-логика поверх репозиториев). Каждый домен —
`users`, `coworking`, `club`, `activities`, `services` — оформлен как пакет:

```
repositories/<domain>/
├── __init__.py   # экспортирует Base и Postgres-реализацию
├── base.py       # ABC-интерфейс
├── models.py     # dataclass/pydantic-модели домена
└── postgres.py   # реализация на psycopg2
```

Все Postgres-репозитории принимают одно и то же соединение
`psycopg2.extensions.connection`, созданное в `src/bot/main.py`. Работа ведётся
синхронно (psycopg2) внутри async-обработчиков.

## Модели

### users (`repositories/users/models.py`)

```python
class UserProfile(BaseModel):
    fio: str | None
    email: str | None
    educational_group: str | None
    portfolio_link: str | None
    majors: list[str] | None
    skills: list[str] | None
    external_links: list[str] | None
    mentor_status: bool | None
    company: str | None

class AdminRights(BaseModel):
    right_model: dict[int, str]   # {right_id: имя_права}

class TelegramUser(BaseModel):
    tg_id: int
    first_name: str
    last_name: str | None
    username: str | None
    is_premium: bool
    language_code: str
    is_admin: bool
    profile: UserProfile = UserProfile()
    timestamp: datetime | None = None
    admin_rights: AdminRights = AdminRights(right_model={})
```

`AdminRights.right_model` — словарь «id права → имя права». Проверка прав в
обработчиках идёт по **именам**: например
`"coworking" in tg_user.admin_rights.right_model.values()`.

Используемые имена прав (по разделам): `coworking`, `profiles`, `itam_broadcast`,
`digest`, а также имена клубов (`hack_club`, `design_club`, …).

### coworking (`repositories/coworking/models.py`)

```python
COWORKING_STATUS  = Literal["open", "close"]
COWORKING_ACTIONS = Literal["open", "close", "gain_control"]

@dataclass
class CoworkingStatus:
    OPEN = "open"; CLOSE = "close"; GAIN_CONTROL = "gain_control"
    responsible_mention: str
    status: str
    duration: int | None
    time: datetime
```

### club (`repositories/club/models.py`)

```python
@dataclass
class ButtonLinks:
    button_text: str
    link: str

@dataclass
class ClubInfo:
    key_name: str
    description: str
    link: str
    additional_links: list[ButtonLinks]
```

### activities (`repositories/activities/models.py`)

```python
ACTIVITY_KINDS = Literal["event", "course"]

class ActivitiesError(Exception): ...
class ActivityNotFound(ActivitiesError): ...     # активности нет
class AlreadyRegistered(ActivitiesError): ...    # пользователь уже записан
class NotRegistered(ActivitiesError): ...        # пользователь не записан
class AlreadyCheckedIn(ActivitiesError): ...     # посещение уже отмечено
class ActivityIsFull(ActivitiesError): ...       # свободных мест нет

@dataclass
class Activity:
    id: int
    kind: str                  # event | course
    title: str
    description: str
    place: str
    starts_at: datetime
    ends_at: datetime | None = None
    capacity: int | None = None
    registered_count: int = 0
    # свойства: seats_left, is_full

@dataclass
class ActivityRegistration:
    activity_id: int
    user_id: int
    registered_at: datetime
    checked_in_at: datetime | None = None
    # свойство: is_checked_in

@dataclass
class UserActivity:            # элемент раздела «Мои записи»
    activity: Activity
    registration: ActivityRegistration
```

### services (`repositories/services/models.py`)

```python
@dataclass
class ITAMService:
    key_name: str
    title: str
    description: str
    link: str | None = None
```

## Репозиторий пользователей (`UserRepositoryPostgres`)

Интерфейс — `UserRepositoryBase` (ABC в `users/base.py`). Ключевые методы:

| Метод | Описание |
|-------|----------|
| `get_user(tg_id, include_profile=False)` | Пользователь по id; при `include_profile=True` джойнит `profiles`. Для админа подгружает права |
| `get_user_admin_rights(tg_id)` | `AdminRights` из `admin_rights_users` + `admin_rights` |
| `get_users(limit, offset)` | Список пользователей (для статистики/экспорта) |
| `get_users_after_timestamp(ts)` | Пользователи, зарегистрированные после `timestamp` |
| `save_user(tg_id, first_name, last_name, username, is_premium, language_code)` | Upsert пользователя; при создании новой строки также создаёт запись в `subscriptions` |
| `is_admin(tg_id)` | Булев флаг `is_admin` |
| `get_admins()` | Список id администраторов |
| `create_invite_code(code, admin_id, rights_ids)` | Сохранить пригласительный код |
| `use_invite_code(code, user_id)` | Активировать код: выставляет `is_admin`, добавляет права; возвращает `admin_id` создателя или `-1`; кидает `ValueError` если кода нет и `Exception`, если уже активирован |
| `save_profile_data(tg_id, ...)` | Insert/update строки в `profiles` |
| `get_broadcast_users(auditory)` | Получатели рассылки по аудитории (`all` или имя флага подписки) |

`save_profile_data` принимает все поля `UserProfile` (плюс `company`), обновляя
существующую строку `profiles` или вставляя новую.

## Репозиторий коворкинга (`CoworkingRepositoryPostgres`)

Интерфейс — `CoworkingRepositoryBase`.

| Метод | Описание |
|-------|----------|
| `get_status()` | Последняя запись из `coworking` (по `created_at desc limit 1`), материализуется в `CoworkingStatus` |
| `set_status(tg_id, status, duration=None)` | Вставляет новую запись в `coworking`; валидирует `status ∈ {open, close}` и `duration >= 0` |
| `subscribe(tg_id)` | Устанавливает `subscriptions.coworking = true` |
| `subscribed_users()` | Id подписанных (дублирует `get_coworking_subscribed`) |
| `set_coworking_notifications(tg_id, subscribed)` | Обновляет `subscriptions.coworking` |
| `get_coworking_notifications(tg_id)` | Читает `subscriptions.coworking` |
| `get_coworking_subscribed()` | Все id с `coworking = true` |

История статусов хранится «плоско»: каждое изменение — новая строка; текущий
статус — последняя по `created_at`.

## Репозиторий клубов (`ClubRepositoryPostgres`)

Интерфейс — `ClubRepositoryBase`.

| Метод | Описание |
|-------|----------|
| `get_club_info(club)` | Данные клуба из `clubs` + доп. ссылки из `clubs_additional_links`; `club` — это `clubs.name` |
| `set_club_notifications(tg_id, subscribed, club)` | Обновляет соответствующий флаг в `subscriptions` |
| `get_club_notifications(tg_id, club)` | Читает флаг подписки клуба |
| `get_club_subscribed(club)` | Id подписанных на клуб |

> ⚠️ В `set_club_notifications` и `get_club_notifications` имя колонки
> подставляется через `.format(club)` (динамический SQL). Значение `club` берётся
> из `CallbackData`, ограниченной `Literal`, но при расширении списка клубов это
> надо держать в голове. См. [development.md](development.md#известные-нюансы).

## Репозиторий активностей (`ActivitiesRepositoryPostgres`)

Интерфейс — `ActivitiesRepositoryBase`.

| Метод | Описание |
|-------|----------|
| `get_activities(kind=None, actual_only=True)` | Каталог активностей (`kind` — `event`/`course`); при `actual_only` только предстоящие; сортировка по `starts_at` |
| `get_activity(activity_id)` | Карточка активности или `None` |
| `search_activities(search_query, actual_only=True)` | Поиск по `title` / `description` / `place` через `ilike` |
| `get_registration(activity_id, tg_id)` | Запись пользователя или `None` |
| `get_user_registrations(tg_id)` | Список `UserActivity` (раздел «Мои записи») |
| `register_user(activity_id, tg_id)` | Запись на активность: блокирует строку `activities` (`for update`), проверяет дубль и лимит мест; кидает `ActivityNotFound` / `AlreadyRegistered` / `ActivityIsFull` |
| `cancel_registration(activity_id, tg_id)` | Удаляет запись; кидает `NotRegistered`, если записи нет |
| `check_in_user(activity_id, tg_id)` | Проставляет `checked_in_at`; кидает `NotRegistered` / `AlreadyCheckedIn` |

Все методы, меняющие данные, делают `commit` при успехе и `rollback` при
исключении (иначе `for update`-блокировка осталась бы висеть в транзакции).

## Репозиторий сервисов ITAM (`ITAMServicesRepositoryPostgres`)

Интерфейс — `ITAMServicesRepositoryBase`.

| Метод | Описание |
|-------|----------|
| `get_services()` | Активные сервисы (`is_active = true`) в порядке `sort_order`, `title` |
| `get_service(key_name)` | Сервис по ключу или `None` |

## Контроллеры

### `CoworkingController` (`controllers/coworking.py`)

Тонкая обёртка над двумя репозиториями:

- `get_status()` → `CoworkingStatus | None`;
- `set_status(tg_id, status, duration=None)` — проверяет, что пользователь админ
  (иначе `ValueError`), вызывает репозиторий и возвращает `CoworkingStatus` с
  mention ответственного;
- `is_subscribed(tg_id)` / `subscribe_user(tg_id, subscribed)`;
- `get_subscribed_ids()` — кому слать уведомления о статусе.

### `ClubController` (`controllers/club.py`)

- `get_club_info(club)`;
- `is_subscribed(tg_id, club)` / `set_club_notifications(...)`;
- `get_club_subscribed(club)`.

### `ActivitiesController` (`controllers/activities.py`)

Тонкая обёртка над `ActivitiesRepositoryBase` (в конструкторе также принимает
`UserRepositoryBase`): `get_activities(kind)`, `search(query)`,
`get_activity(id)`, `get_registration(id, tg_id)`, `get_my_activities(tg_id)`,
`register(id, tg_id)`, `cancel(id, tg_id)`, `check_in(id, tg_id)`.
Исключения домена (`ActivityIsFull`, `AlreadyRegistered`, …) пробрасываются в
обработчики без изменений.

### `UserController` (`controllers/user.py`)

Заглушка: все методы (`save_user`, `get_users`, `get_user_admin_rights`,
`save_profile_data`, `get_user`, `get_broadcast_users`) кидают
`NotImplementedError`. По факту используется не контроллер, а `UserRepositoryBase`
напрямую (в `profile.py` и `broadcast.py`).

