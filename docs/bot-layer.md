# Слой бота: обработчики и сценарии

Каждый раздел бота — отдельный файл-роутер в `src/bot/handlers/`, собираемый в
`router: tp.Final[Router]`. Всё вместе подключается в `src/bot/main.py`:

```python
dp.include_routers(
    common.router, coworking.router, activities.router, services.router,
    profile.router, club.router, itam.router, broadcast.router,
)
```

Порядок важен: обработчики в aiogram проверяются в порядке регистрации, поэтому
`common` идёт первым (ловит `/start`, `/help` и reply-кнопку меню).

## common (`handlers/common.py`)

- **`/start [args]`** (`command_start_handler`):
  - если в deep-link есть `args` и это не `broadcast`, аргумент трактуется как
    пригласительный код → `user_repo.use_invite_code(code, tg_id)`; при успехе —
    поздравление, при ошибке — «Упс, что-то пошло не так»;
  - приветствие с упоминанием пользователя (`hbold`);
  - два сообщения-инструкции (заполнить профиль, подписаться на клубы);
  - выводит главное меню `menu_keyboard()` с reply-клавиатурой
    `base_menu_reply_key()`.
- **`F.text == "🏠 Главное меню"`** — повторный показ главного меню.
- **callback `MainMenuCallback(menu)`** — редактирует сообщение на главное меню.
- **callback `MainMenuCallback(help)`** и **`/help`** — текст помощи.

## coworking (`handlers/coworking.py`)

Управление статусом коворкинга и подписками. Проверка админ-прав —
`has_admin_rights(tg_user)`: `"coworking"` в `admin_rights.right_model.values()`.

Сценарии:

1. **Меню коворкинга** — callback `MainMenuCallback(coworking)` →
   `coworking_menu_keyboard(is_admin, subscribed)`.
2. **Статус** — callback `CoworkingMenuCallback(status)`:
   - статус отсутствует → текст-заглушка;
   - есть `duration` → «закрыт до HH:MM, ответственный …»;
   - иначе `open`/`close` с упоминанием ответственного.
3. **Подписка** — callbacks `SubscriptionCallback(subscribed=True/False)`:
   отписаться/подписаться от уведомлений о статусе
   (`coworking_controller.subscribe_user`).
4. **Меню администратора** — callback `CoworkingMenuCallback(admin_menu)`:
   - сбрасывает незавершённый FSM;
   - вычисляет `gain_control` (становится `True`, если текущий ответственный
     отличается от пользователя);
   - открывает `coworking_admin_keyboard(...)`.
5. **Взять ответственность** — `CoworkingStatusCallback(gain_control)`:
   `set_status(tg_id, OPEN)`, планирует `schedule_autoclose_coworking`.
6. **Ввод времени закрытия** — `CoworkingStatusCallback(input_duration=True)`
   переводит в `CoworkingStatusState.duration`; обработчик сообщения парсит
   минуты, запрещает время после 20:00 (`OverTimeDuration`), затем вызывает
   закрытие.
7. **Закрыть на N минут / до завтра** —
   `CoworkingStatusCallback(CLOSE, duration=±N)`:
   - `duration == -1` → «закрыть до завтра»: отменяются `coworking_status`,
     `coworking_status_broadcast`, автозакрытие; статус `close`;
   - иначе → `set_status`, планируются `schedule_coworking_status` (авто-открытие
     через N минут), `schedule_coworking_status_broadcast`, автозакрытие и
     немедленная рассылка подписчикам.
8. **Открыть** — `CoworkingStatusCallback(OPEN)`: `set_status(OPEN)`, отмена
   запланированных автозакрытий/рассылок, повторный `schedule_autoclose_coworking`,
   рассылка подписчикам.

Подробнее о задачах планировщика — в
[scheduling-and-broadcast.md](scheduling-and-broadcast.md).

## Вспомогательные утилиты, используемые обработчиками

Из `utils/__init__.py` реэкспортируются: `users_table`, `get_admin_invite_link`,
`get_user_mention`, `create_invite_code`, `send_broadcast`,
`schedule_coworking_status`, `cancel_schedule_job`,
`schedule_coworking_status_broadcast`, `schedule_custom_broadcast`,
`schedule_autoclose_coworking`, `cancel_autoclose_coworking`, `get_all_jobs`.

## profile (`handlers/profile.py`)

Профиль пользователя + админ-панель профиля. Работает с `UserRepositoryBase`
напрямую (без `UserController`). Проверка прав — `"profiles"` в правах.

Структура данных формы — `ProfileForm` (FSM) с состояниями под каждое поле;
админ-экспорт — `ProfileAdminForm.timestamp`.

Сценарии:

1. **Меню профиля** — callback `MainMenuCallback(profile)` и
   `ProfileMenuCallback(action=None)`: показывает текст профиля
   (`get_profifle_text`) и `profile_menu_keyboard(is_admin)`. Все поля, которых
   нет, отображаются как «Не указано».
2. **Изменить данные** — `ProfileMenuCallback(action="user_form")`: список полей
   (`field_selector_menu`) + текст текущих значений.
3. **Редактирование поля** — `ProfileMenuCallback(action="editing", field=...)`:
   `process_editing` устанавливает нужное состояние FSM и подсказку:
   - `fio` — ФИО через пробел (минимум 2 слова, капитализация);
   - `email` — должен заканчиваться на `@edu.misis.ru`;
   - `educational_group` — проверка `check_group` (формат `Б/М...-...-...`);
   - `portfolio_link` — должно начинаться с `http`;
   - `majors` — мультивыбор `majors_keyboard` (`MajorCallback`);
   - `skills` — список через запятую;
   - `external_links` — ссылки через запятую, каждая с `http`;
   - `mentor_status` — `mentor_status_keyboard` (`MentorStatusCallback`);
   - `company` — свободный текст.
   Введённые значения складываются в `state["tg_user"].profile`, а по «Назад»/
   сохранению выгружаются в БД через `sync_profile_data` →
   `user_repo.save_profile_data(...)`.
4. **Сохранить** — `ProfileMenuCallback(action="save")` синхронизирует данные.
5. **Меню администратора** — `ProfileMenuCallback(action="admin_menu")` →
   `admin_menu_keyboard(is_admin)`:
   - **Экспорт** (`ProfileAdminMenuCallback(export)`): ввод даты-среза
     `yyyy-mm-dd HH:MM:SS` → `user_repo.get_users_after_timestamp(timestamp)` →
     CSV через `utils.users_table` → отправка документа;
   - **Добавить админа** (`ProfileAdminMenuCallback(add_admin)`): выбор прав
     (`select_admin_rights_keyboard` / `AddAdminCallback`), затем генерация
     пригласительного кода (`create_invite_code`, `user_repo.create_invite_code`)
     и выдача ссылки `get_admin_invite_link(bot_name, code)`.
6. **`/cancel`** и reply-кнопка «cancel» — сброс FSM (`cancel_handler`).

> `ProfileAdminMenuCallback` содержит также значение `change_status`, но
> соответствующая ветка в `process_admin_callback` не реализована.

## club (`handlers/club.py`)

Список клубов и подписка. `has_admin_rights(tg_user, club)` проверяет, есть ли имя
клуба среди прав.

1. **Меню клубов** — `MainMenuCallback(clubs)` → `clubs_menu_keyboard()`
   (6 клубов: hacking, design, gamedev, ai, robot, acm).
2. **Инфо о клубе** — `ClubsMenuCallback(club=...)`:
   `club_controller.get_club_info(club)` (данные из БД),
   `is_subscribed`, текст с `hide_link(club_info.link)` и клавиатура
   `club_subscription_and_info(...)`.
3. **Подписка/отписка** — `SubscriptionCallback(club_subscription)`:
   `set_club_notifications` + перерисовка клавиатуры.

> Информация о клубе берётся из таблицы `clubs` по `name`, совпадающему со
> значением `club` в callback (например `hack_club`). Значит, строки клубов в БД
> должны иметь `name`, совпадающие с этими ключами.

## activities (`handlers/activities.py`)

Каталог активностей ITAM: мероприятия и курсы, запись и чек-ин. Работает через
`ActivitiesController` (кладётся middleware `ActivitiesMiddleware`).

FSM: `ActivitiesSearchForm.query` — ввод поискового запроса.

Сценарии:

1. **Меню** — `MainMenuCallback(activities)` и `ActivitiesMenuCallback(menu)`:
   `activities_menu_keyboard()` — «Мероприятия», «Курсы», «Найти активность»,
   «Мои записи», «Назад».
2. **Каталог** — `ActivitiesMenuCallback(list, kind=event|course)`:
   `activities_controller.get_activities(kind)` → `activities_list_keyboard(...)`
   (по кнопке на активность).
3. **Поиск** — `ActivitiesMenuCallback(find)` → состояние
   `ActivitiesSearchForm.query` → `activities_controller.search(query)` (по
   названию, описанию и месту); результаты выводятся списком, при пустом
   результате — сообщение «ничего не найдено».
4. **Карточка** — `ActivityCallback(card)`: тип активности, дата и время, место,
   описание, количество мест и статус записи (`activity_card_text`).
5. **Запись** — `ActivityCallback(register)`: `activities_controller.register(...)`;
   при успехе в карточку добавляется блок «✅ Запись подтверждена!» и toast;
   `ActivityIsFull` / `AlreadyRegistered` показываются пользователю.
6. **Чек-ин** — `ActivityCallback(checkin)`: проставляет `checked_in_at`, в
   карточке появляется «✅ Посещение отмечено!»; отдельно обрабатываются
   повторный чек-ин (`AlreadyCheckedIn`) и чек-ин без записи (`NotRegistered`).
7. **Отмена записи** — `ActivityCallback(cancel)`.
8. **Мои записи** — `ActivitiesMenuCallback(my)`:
   `get_my_activities(tg_id)` → `my_activities_text` + `activities_my_keyboard`.

## services (`handlers/services.py`)

Сервисы ITAM, доступные с главного экрана. Работает напрямую с
`ITAMServicesRepositoryBase` (middleware `ITAMServicesMiddleware` кладёт
`services_repo` в `data`), без контроллера — как `profile.py` с `user_repo`.

1. **Меню** — `MainMenuCallback(services)` и `ITAMServicesCallback(menu)`:
   `itam_services_keyboard(services)` — по кнопке на сервис (менторская
   программа, стажировки, коворкинг, дайджест).
2. **Карточка сервиса** — `ITAMServicesCallback(card, key_name)`: заголовок и
   описание; если у сервиса есть `link` — кнопка-ссылка «🚀 Перейти».

## itam (`handlers/itam.py`)

Информационный раздел: `MainMenuCallback(ITAM)` → `itam_menu(...)`;
`ITAMMenuCallback(contacts)` — контакты; `ITAMMenuCallback(about)` — «О нас»
(сейчас отдаёт тот же текст, что и главное меню ITAM). При наличии права
`itam_broadcast` появляется кнопка «Рассылка всем пользователям».

## broadcast (`handlers/broadcast.py`)

Полноценный мастер рассылки с FSM `BroadcastStates` (`get_text → get_date →
confirm`).

1. Вход: `BroadcastCallback(action="menu", auditory=...)` из админ-меню
   коворкинга/клуба/ITAM. Показывает `broadcast_keyboard(...)` со списком уже
   запланированных рассылок (`get_all_jobs`).
2. **Отправить сейчас** (`action="send"`) — ввод текста → подтверждение.
3. **Запланировать** (`action="schedule"`) — ввод текста → ввод даты
   `YYYY-MM-DD HH:MM` → подтверждение.
4. **Подтверждение** (`action="confirm"`) — `user_repo.get_broadcast_users(auditory)`
   и:
   - `send` → `send_broadcast(...)` немедленно;
   - `schedule` → `schedule_custom_broadcast(..., schedule_id=f'{auditory}_{date}')`.
5. **Отмена** (`action="reject"`) — очистка FSM и возврат в меню рассылки.
6. **Удаление запланированной** (`action="cancel_<job_id>"`) —
   `scheduler.remove_job(job_id)`.

Возврат «Назад» вычисляет `get_correct_back_callback(auditory)`: для клубов —
`ClubsMenuCallback`, иначе — `MainMenuCallback(next_menu_prefix="ITAM")`.

Подробности о доставке и планировании — в
[scheduling-and-broadcast.md](scheduling-and-broadcast.md).

