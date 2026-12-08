# Callback-данные и клавиатуры

Вся навигация построена на `CallbackData`-схемах aiogram
(`aiogram.filters.callback_data.CallbackData`). Обработчики фильтруют по
`CallbackXxx.filter(...)`, а `callback_data` приходит в обработчик уже
распакованным объектом.

Клавиатуры собираются через `InlineKeyboardBuilder` (inline) и
`ReplyKeyboardBuilder`/`ReplyKeyboardMarkup` (reply). Тексты кнопок обёрнуты в
`_()` для локализации.

## CallbackData-схемы

### Главное меню и разделы (`src/bot/keyboards/menu.py`)

| Класс | `prefix` | Поля | Значения |
|-------|----------|------|----------|
| `MainMenuCallback` | `menu` | `next_menu_prefix` | `menu`, `coworking`, `activities`, `services`, `profile`, `help`, `clubs`, `ITAM` |
| `CoworkingMenuCallback` | `coworking` | `action` | `info`, `status`, `subscribe`, `unsubscribe`, `admin_menu` |
| `SubscriptionCallback` | `coworking_subscription` | `subscribed: bool` | подписка на коворкинг |
| `ClubsMenuCallback` | `clubs` | `club` | `hack_club`, `design_club`, `gamedev_club`, `ai_club`, `robot_club`, `acm_club` |

`AVALIABLE_MENUS`, `COWORKING_ACTIONS`, `AVALIABLE_CLUBS` — `Literal`-типы,
ограничивающие допустимые значения.

### Коворкинг (`src/bot/keyboards/coworking_admin.py`)

| Класс | `prefix` | Поля |
|-------|----------|------|
| `CoworkingStatusCallback` | `coworking_status` | `action: Optional[COWORKING_ACTIONS]=None`, `gain_control: bool=False`, `duration: Optional[int]=None`, `input_duration: bool=False` |

- `duration = -1` — «закрыть до завтра» (снять все автозакрытия);
- `duration = 30 / 60` — закрытие на N минут;
- `input_duration = True` — переход в FSM ввода времени;
- `action = None` — возврат в меню администратора статуса.

> В `src/bot/keyboards/coworking.py` есть дублирующий класс
> `SubscriptionCallback` (тот же prefix), а также функция
> `coworking_subscription(...)`. В обработчиках используется версия из `menu.py`;
> файл `keyboards/coworking.py`, по сути, устарел.

### Клубы (`src/bot/keyboards/clubs.py`)

| Класс | `prefix` | Поля |
|-------|----------|------|
| `SubscriptionCallback` | `club_subscription` | `subscribed: bool`, `club: str` |

### Профиль (`src/bot/keyboards/profile.py`)

| Класс | `prefix` | Поля |
|-------|----------|------|
| `ProfileMenuCallback` | `profile` | `action: PROFILE_ACTIONS\|None`, `field: PROFILE_EDITABLE_FIELD\|None` |
| `MajorCallback` | `pf_mj` | `value: str\|None`, `confirms: str\|None` |
| `MentorStatusCallback` | `mentor_status` | `ready: bool\|None` |
| `ProfileAdminMenuCallback` | `profile_admin` | `action` |
| `AddAdminCallback` | `add_admin` | `value: str\|None`, `confirms: str\|None` |

- `PROFILE_ACTIONS` = `user_form`, `editing`, `admin_menu`, `save`;
- `PROFILE_EDITABLE_FIELD` = `fio`, `email`, `educational_group`,
  `portfolio_link`, `majors`, `skills`, `external_links`, `mentor_status`,
  `company`;
- `ADMIN_PROFILE_ACTIONS` (для `ProfileAdminMenuCallback`) = `export`,
  `change_status`, `add_admin`;
- `value` у `MajorCallback`/`AddAdminCallback` кодирует действие: `add_<key>`,
  `rm_<key>` или `save`. Множественный выбор переносится через `confirms`
  (строка вида `"12,15,17"`).

### Активности (`src/bot/keyboards/activities.py`)

| Класс | `prefix` | Поля | Значения |
|-------|----------|------|----------|
| `ActivitiesMenuCallback` | `activities` | `action: ACTIVITIES_ACTIONS`, `kind: str = "all"` | `menu`, `list`, `find`, `my`; `kind` — `all` / `event` / `course` |
| `ActivityCallback` | `activity` | `activity_id: int`, `action: ACTIVITY_ACTIONS`, `kind: str = "all"` | `card`, `register`, `cancel`, `checkin` |

`kind` переносится через callback, чтобы «Назад» из карточки возвращал в тот же
список (мероприятия/курсы/результаты поиска).

### Сервисы ITAM (`src/bot/keyboards/services.py`)

| Класс | `prefix` | Поля | Значения |
|-------|----------|------|----------|
| `ITAMServicesCallback` | `itam_services` | `action: SERVICES_ACTIONS`, `key_name: str` | `menu`, `card`; `key_name` — значение `itam_services.key_name` |

### ITAM (`src/bot/keyboards/itam.py`) и рассылки (`broadcast.py`)

| Класс | `prefix` | Поля |
|-------|----------|------|
| `ITAMMenuCallback` | `itam` | `action: str` (`contacts`, `about`) |
| `DigestMenuCallback` | `digest` | `action` (`view`, `subscribe`, `unsubscribe`, `admin_menu`) |
| `BroadcastCallback` | `broadcast` | `action: str`, `auditory: str` |

- `DigestMenuCallback`/`digest_keyborad` — задел под дайджест; кнопки дайджеста в
  меню закомментированы, обработчики дайджеста не реализованы.
- `BroadcastCallback.action`: `menu`, `send`, `schedule`, `confirm`, `reject`,
  `cancel_<job_id>`; `auditory`: `all`, `coworking` или имя колонки-клуба
  (`hack_club`, …).

## Клавиатуры

### `menu.py`

| Функция | Тип | Назначение |
|---------|-----|------------|
| `base_menu_reply_key()` | Reply | Кнопка «🏠 Главное меню» |
| `menu_keyboard()` | Inline | Главное меню: Коворкинг, Активности, ITAM, Сервисы ITAM, Клубы, Профиль (кнопка «Что это такое?» закомментирована) |
| `coworking_menu_keyboard(is_admin, subscribed, in_status=False)` | Inline | Статус/О коворкинге, Подписаться/Отписаться, Назад; при `is_admin` — «Меню администратора» |
| `clubs_menu_keyboard()` | Inline | Сетка из 6 клубов + Назад |

### `coworking_admin.py`

| Функция | Назначение |
|---------|------------|
| `coworking_admin_keyboard(coworking_data)` | Кнопка рассылки подписчикам + кнопки управления статусом (открыть/взять ответственность/закрыть на 30/60/до завтра/ввести время) в зависимости от `action`/`duration`/`gain_control` |
| `coworking_admin_input_duration_keyboard()` | Кнопка «Назад» в меню администратора (для FSM ввода времени) |

### `clubs.py`

| Функция | Назначение |
|---------|------------|
| `club_subscription_and_info(subscribed, club, club_link, additional_links, is_admin)` | Подписка/отписка, «📢 Чат клуба», доп. ссылки клуба, при `is_admin` — «Рассылка для подписчиков», «Назад» |

### `profile.py`

| Функция | Назначение |
|---------|------------|
| `profile_menu_keyboard(is_admin=False)` | «Изменить данные», «Назад», при `is_admin` — «Меню администратора» |
| `field_selector_menu()` | Список редактируемых полей профиля |
| `editing_keyboard(next_input=False)` | Кнопка «Назад» при вводе значения |
| `majors_keyboard(confirms='')` | Мультивыбор направлений (`AVALIABLE_PROFESSIONS`) с ✅, «Подтвердить», «Назад» |
| `mentor_status_keyboard()` | «Готов/Не готов помогать», «Назад» |
| `admin_menu_keyboard(is_admin)` | «Экспортировать» (если админ), «Добавить админа», «Назад» |
| `select_admin_rights_keyboard(admin_options, confirms='')` | Мультивыбор прав администратора (аналогично `majors_keyboard`) |

Направления (`AVALIABLE_PROFESSIONS`) — словарь `сокр.ключ → подпись`:
`Flstk→Fullstack`, `Bd→Backend`, `Fd→Frontend`, `Gdv→GameDev`, `Mob→Mobile`,
`DO→DevOps`, `ML→ML Engineer`, `UI→UI/UX Designer`, `CD→Communication Design`,
`PM→Project Manager`.

### `activities.py`

| Функция | Назначение |
|---------|------------|
| `activities_menu_keyboard()` | «Мероприятия», «Курсы», «Найти активность», «Мои записи», «Назад» |
| `activities_list_keyboard(activities, kind)` | Кнопка на каждую активность (название + дата) + «Назад» |
| `activity_card_keyboard(activity, registration, kind)` | «✅ Записаться» (если есть места и нет записи), «🎟 Отметить посещение» / «❌ Отменить запись» (если записан), «Назад» |
| `activities_my_keyboard(user_activities)` | Записи пользователя (✅ — посещение отмечено) + «Назад» |

### `services.py`

| Функция | Назначение |
|---------|------------|
| `itam_services_keyboard(services)` | По кнопке на каждый сервис ITAM + «Назад» |
| `itam_service_card_keyboard(service)` | «🚀 Перейти» (если у сервиса есть ссылка) + «Назад» |

### `itam.py` и `broadcast.py`

| Функция | Назначение |
|---------|------------|
| `itam_menu(in_contacts=False, is_admin=False)` | «Наши возможности» (ссылка), «Контакты»/«О нас», при `is_admin` — «Рассылка всем», «Назад» |
| `digest_keyborad(subscribed, is_admin=False)` | Клавиатура дайджеста (задел; не подключена) |
| `broadcast_keyboard(auditory, back_callback, scheduled_messages)` | Запланированные рассылки (🗑️ отмена), «Отправить сейчас», «Запланировать», «Назад» |
| `confirm_broadcast_keyboard(auditory, back_callback)` | «Отправить», «Отменить» |

## Как связаны кнопки и обработчики

Обработчики «ловят» конкретные callback-данные фильтрами:

```python
@router.callback_query(MainMenuCallback.filter(F.next_menu_prefix == "coworking"))
@router.callback_query(CoworkingStatusCallback.filter(F.action == CoworkingStatus.OPEN))
@router.callback_query(BroadcastCallback.filter(F.action.startswith("cancel_")))
```

Возврат «Назад» реализуется через `MainMenuCallback(next_menu_prefix="menu")`
или через back-callback соответствующего раздела (`get_correct_back_callback` в
`broadcast.py`).

