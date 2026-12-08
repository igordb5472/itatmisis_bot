# Разработка

## Общие правила

См. `CONTRIBUTING.md`:

1. Fork репозитория → ветка `feature/имя-фичи`.
2. Следуй стилю кода проекта.
3. Коммиты с префиксами (`feat:`, `fix:`, `docs:` …).
4. Подробное описание в PR при изменении поведения/интерфейса.
5. Перед отправкой убедись, что проект собирается и запускается.

Инструменты из `requirements/dev.txt`: `black` (форматирование), `mypy`
(типизация), `types-psycopg2`. В коде активно используется `typing`
(`tp.Final[Router]`, аннотации типов), поэтому придерживайтесь этой конвенции.

## Как добавить новый раздел/команду

1. Создайте/дополните обработчик в `src/bot/handlers/<domain>.py`
   (свой `router: tp.Final[Router] = Router(name=...)`).
2. Зарегистрируйте роутер в `src/bot/main.py` в `dp.include_routers(...)`
   (порядок важен: более общие роутеры — раньше).
3. Нужны клавиатуры — добавьте их в `src/bot/keyboards/`, а `CallbackData`-схемы
   там же, рядом с используемыми.
4. Новый `CallbackData`-prefix должен быть уникальным.
5. Зависимости (репозитории/контроллеры/бот/планировщик) получайте как
   именованные аргументы обработчика — они уже кладутся в `data` middleware'ами.

## Как добавить middleware

1. Создайте класс-наследник `aiogram.BaseMiddleware` в `src/bot/middlewares/`.
2. Экспортируйте его в `middlewares/__init__.py`.
3. Подключите в `src/bot/main.py` (`outer_middleware` или `middleware`).

Помните: `outer_middleware` срабатывает раньше (до фильтров) и подходит для
глобальных вещей (пользователь, настройки), обычный `middleware` — для
специфичного контекста (контроллеры, scheduler).

## Как добавить поле в профиль

1. `repositories/users/models.py` — поле в `UserProfile`.
2. `postgres/create_tables.sql` — колонка в `profiles`.
3. `repositories/users/postgres.py` — в `get_user`/`get_users`/
   `get_users_after_timestamp` (select) и `save_profile_data` (insert/update).
4. `keyboards/profile.py` — кнопка в `field_selector_menu`, значение в
   `PROFILE_EDITABLE_FIELD`.
5. `handlers/profile.py` — ветка в `process_editing`, FSM-состояние и обработчик
   сообщения.
6. `utils/stats.py` — колонка в `fieldnames` (если поле нужно в выгрузке).
7. Обновить тексты `get_editing_text`/`get_profifle_text` и переводы.

## Как добавить клуб

1. Строка в таблице `clubs` с `name`, равным ключу клуба.
2. При необходимости — строки в `clubs_additional_links`.
3. Кнопка в `clubs_menu_keyboard()` и значение в `AVALIABLE_CLUBS`
   (`keyboards/menu.py`).
4. Колонка-флаг в `subscriptions` с тем же именем, что и `name` клуба, если
   нужны подписки/рассылки по этому клубу.

## Как добавить активность/сервис

1. Активность (мероприятие/курс) — строка в таблице `activities`
   (`kind` = `event`/`course`, `starts_at`, `place`, `description`,
   `capacity` — опционально). Код менять не нужно: каталог читается из БД.
2. Сервис ITAM — строка в таблице `itam_services`
   (`key_name`, `title`, `description`, `link`, `sort_order`, `is_active`).
3. Каталог и меню обновляются автоматически; в главном меню разделы
   «🗓 Активности» и «🧩 Сервисы ITAM».
4. Новые строки интерфейса — через `_()` + `make i18n-update` →
   `make i18n-compile`.

## Миграции

Проект **не использует** систему миграций (Alembic и т.п.). Схема задаётся
`postgres/create_tables.sql` (`create table if not exists`). При изменении схемы:

1. Отредактируйте `create_tables.sql`.
2. Для существующей БД примените изменения вручную (`ALTER TABLE ...`) — сам
   скрипт новых колонок в уже созданные таблицы не добавит.

## Известные нюансы

Ниже — особенности, выявленные при чтении кода. Полезно знать при доработках.

- **`aiofiles` не в requirements.** `src/utils/stats.py` импортирует `aiofiles`,
  но его нет ни в `base.txt`, ни в `dev.txt`/`production.txt`. Модуль `utils`
  импортирует `stats`, поэтому при отсутствии `aiofiles` упадёт импорт всего
  пакета `utils`. Установите `aiofiles` (`pip install aiofiles`) или добавьте в
  `requirements`.
- **`acm_club` без колонки.** В `AVALIABLE_CLUBS` и меню клубов есть `acm_club`,
  но в `subscriptions` нет колонки `acm_club` → подписка/рассылка по нему упадёт
  на SQL.
- **Динамический SQL по имени клуба/аудитории.** `set_club_notifications`,
  `get_club_notifications`, `get_broadcast_users` подставляют имя колонки через
  `format()`. Значения приходят из `Literal`-ограниченных callback'ов, но
  добавляйте новые значения аккуратно (риск SQL-инъекции при неконтролируемом
  входе).
- **`SECRET` и Redis не используются.** Поля есть в `Settings`, Redis поднимается
  в Docker, но в коде не задействованы (см. [configuration.md](configuration.md)).
- **DSN в логах.** `src/bot/main.py` печатает строку подключения с паролем.
- **`UserController` — заглушка.** `NotImplementedError` во всех методах.
- **Неиспользуемые/устаревшие части.** `keyboards/coworking.py`
  (`coworking_subscription`), дайджест (`DigestMenuCallback`,
  `digest_keyborad`), `ProfileAdminMenuCallback.change_status`,
  `admins = user_repo.get_admins()` в `main()`.
- **Состояние FSM и задачи планировщика — в памяти.** Перезапуск бота сбрасывает
  незавершённые диалоги и запланированные задачи.
- **Рабочая директория.** `.env`, `translations/` и CSV-выгрузки резолвятся
  относительно cwd — запускайте из корня репозитория (Docker: `/code`).

## Проверка работоспособности

- Запуск: `make run` или `python src/main.py`.
- Перед коммитом полезно прогнать `black .` и `mypy src`.
- Автотестов в репозитории нет — проверка ручная, через запуск бота.
