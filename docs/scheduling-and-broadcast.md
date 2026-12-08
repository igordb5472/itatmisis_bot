# Планировщик задач и рассылки

Планирование построено на **APScheduler** (`AsyncIOScheduler`), создаваемом в
`src/bot/main.py`. Экземпляр планировщика внедряется в обработчики через
`SchedulerMiddleware` (в `data["scheduler"]`). Хранилище задач — в памяти
процесса (без jobstore и persistence), т.е. **запланированные задачи теряются при
рестарте бота**.

## Доставка сообщений (`src/utils/broadcast.py`)

| Функция | Назначение |
|---------|------------|
| `send_message(bot, user_id, text, disable_notification=False)` | Безопасная отправка одного сообщения; ловит `TelegramAPIError`/`AiogramError`, возвращает `bool` |
| `send_broadcast(bot, message, users, disable_notification=False)` | Цикл по пользователям с задержкой `0.05s` (≈20 сообщений/сек, лимит Telegram — 30/сек) |
| `schedule_coworking_status_broadcast(bot, scheduler, date_time_exec, message, users, ...)` | Планирует `send_broadcast` на конкретное время с `id="coworking_status_broadcast"` (replace_existing) |
| `schedule_custom_broadcast(bot, scheduler, date_time_exec, message, users, schedule_id, ...)` | Планирует произвольную рассылку с заданным `id=schedule_id` |
| `get_all_jobs(scheduler, prefix)` | Возвращает `{job_id: next_run_time}` для задач, чей `id` начинается с `prefix` (используется в меню рассылки) |

## Служебные задачи коворкинга (`src/utils/schedule_jobs.py`)

| Функция | Что делает |
|---------|------------|
| `schedule_coworking_status(scheduler, controller, tg_id, status)` | Через `status.duration` минут вызывает `controller.set_status(tg_id, status.status, None)` — авто-переключение статуса (например, авто-открытие). `id="coworking_status"` |
| `schedule_autoclose_coworking(bot, scheduler, controller, tg_user)` | Планирует закрытие коворкинга в **22:00** (`id="coworking_autoclose"`), рассылку подписчикам о закрытии (`coworking_autoclose_broadcast`) и уведомление фиксированным админам (`coworking_autoclose_broadcast_admins`, id-шники захардкожены в коде) |
| `cancel_autoclose_coworking(scheduler)` | Отменяет `coworking_autoclose`, `coworking_autoclose_broadcast`, `coworking_autoclose_broadcast_admins` |
| `cancel_schedule_job(scheduler, job_id)` | Снимает задачу по `id`, устойчиво к `JobLookupError` |

### Идентификаторы задач

| `id` | Кто создаёт | Смысл |
|------|-------------|-------|
| `coworking_status` | `schedule_coworking_status` | Смена статуса по истечении `duration` |
| `coworking_status_broadcast` | `schedule_coworking_status_broadcast` | Рассылка «коворкинг открыт» по окончании закрытия |
| `coworking_autoclose` | `schedule_autoclose_coworking` | Автозакрытие в 22:00 |
| `coworking_autoclose_broadcast` | `schedule_autoclose_coworking` | Рассылка подписчикам об автозакрытии |
| `coworking_autoclose_broadcast_admins` | `schedule_autoclose_coworking` | Уведомление админам |
| `{auditory}_{YYYY-MM-DD HH-MM}` | `schedule_custom_broadcast` | Пользовательская запланированная рассылка |

## Жизненный цикл планировщика

В `src/bot/main.py`:

```python
scheduler = AsyncIOScheduler()
...
scheduler.start()
try:
    await dp.start_polling(bot)
finally:
    pg_connection.close()
    scheduler.shutdown()
    await bot.session.close()
```

## Аудитории рассылки

`user_repo.get_broadcast_users(auditory)` возвращает id получателей:

- `auditory == "all"` → все строки `subscriptions`;
- иначе → `select id from subscriptions where {auditory} = true` — т.е. `auditory`
  должно совпадать с именем флага-колонки (`coworking`, `hack_club`,
  `design_club`, `gamedev_club`, `ai_club`, `robot_club`, `itam_digest`).

> ⚠️ Значение `auditory` подставляется в SQL как имя колонки. Для клубов
> используется значение из `ClubsMenuCallback` (`hack_club`, …). Колонки
> `acm_club` в `subscriptions` нет — рассылка по `acm_club` завершится ошибкой SQL
> (см. [development.md](development.md#известные-нюансы)).

## Ручные и запланированные рассылки (`handlers/broadcast.py`)

- **Сейчас** — подтверждение → `send_broadcast` (без сохранения задачи).
- **По расписанию** — подтверждение → `schedule_custom_broadcast`; задача
  появляется в меню и может быть отменена кнопкой `cancel_<job_id>`.
