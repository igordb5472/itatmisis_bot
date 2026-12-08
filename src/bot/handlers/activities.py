"""
Каталог активностей ITAM: мероприятия и курсы.

- просмотр каталога и карточки активности (дата, место, описание);
- поиск по названию, описанию и месту;
- запись на активность, отмена записи и отметка посещения (чек-ин);
- раздел «Мои записи» с подтверждением записи и посещения.
"""

import typing as tp

from aiogram import types, Router, F
from aiogram.utils.i18n import gettext as _
from aiogram.fsm.state import StatesGroup, State
from aiogram.fsm.context import FSMContext

from controllers.activities import ActivitiesController
from repositories.activities.models import (
    Activity,
    ActivityIsFull,
    ActivityNotFound,
    ActivityRegistration,
    AlreadyCheckedIn,
    AlreadyRegistered,
    NotRegistered,
    UserActivity,
)
from repositories.users.models import TelegramUser

from ..keyboards.menu import MainMenuCallback
from ..keyboards.activities import (
    ActivitiesMenuCallback,
    ActivityCallback,
    activities_menu_keyboard,
    activities_list_keyboard,
    activities_my_keyboard,
    activity_card_keyboard,
)

router: tp.Final[Router] = Router(name="activities")


class ActivitiesSearchForm(StatesGroup):
    query = State()


def activity_kind_label(kind: str) -> str:
    """Человекочитаемый тип активности"""
    if kind == "course":
        return _("📚 Курс")
    return _("🗓 Мероприятие")


def format_activity_date(activity: Activity) -> str:
    """Дата и время активности: 07.12.2026 18:00–20:00"""
    starts = activity.starts_at.strftime("%d.%m.%Y %H:%M")
    if activity.ends_at is None:
        return starts
    if activity.ends_at.date() == activity.starts_at.date():
        return f"{starts}–{activity.ends_at.strftime('%H:%M')}"
    return f"{starts}–{activity.ends_at.strftime('%d.%m.%Y %H:%M')}"


def format_seats(activity: Activity) -> str:
    """Строка о количестве участников"""
    if activity.capacity is None:
        return _("Записалось: {count}").format(count=activity.registered_count)
    if activity.is_full:
        return _("Мест нет ({registered}/{capacity})").format(
            registered=activity.registered_count,
            capacity=activity.capacity,
        )
    return _("Свободных мест: {left} из {capacity}").format(
        left=activity.seats_left,
        capacity=activity.capacity,
    )


def format_registration_status(registration: ActivityRegistration | None) -> str:
    """Статус записи пользователя на активность"""
    if registration is None:
        return _("Ты пока не записан(а)")
    if registration.is_checked_in:
        return _("✅ Запись есть, посещение отмечено")
    return _("✅ Ты записан(а)")


def activity_card_text(
    activity: Activity,
    registration: ActivityRegistration | None,
    confirmation: str | None = None,
) -> str:
    """Текст карточки активности: тип, дата, место и описание"""
    text = _(
        "<b>{kind}</b>: {title}\n\n"
        "📅 <b>Когда:</b> {date}\n"
        "📍 <b>Где:</b> {place}\n\n"
        "{description}\n\n"
        "👥 {seats}\n"
        "📝 <b>Твоя запись:</b> {status}"
    ).format(
        kind=activity_kind_label(activity.kind),
        title=activity.title,
        date=format_activity_date(activity),
        place=activity.place,
        description=activity.description,
        seats=format_seats(activity),
        status=format_registration_status(registration),
    )
    if confirmation:
        return f"{confirmation}\n\n{text}"
    return text


def activity_card(
    activity: Activity,
    registration: ActivityRegistration | None,
    kind: str,
    confirmation: str | None = None,
) -> tuple[str, types.InlineKeyboardMarkup]:
    """Текст и клавиатура карточки активности"""
    return (
        activity_card_text(activity, registration, confirmation),
        activity_card_keyboard(activity, registration, kind),
    )


async def edit_or_answer(
    callback: types.CallbackQuery,
    text: str,
    markup: types.InlineKeyboardMarkup,
    answer_text: str | None = None,
) -> None:
    """Обновляет сообщение с меню (в inline-режиме отвечает на callback)"""
    if callback.message:
        await callback.message.edit_text(text, reply_markup=markup)
        await callback.answer(text=answer_text)
    else:
        await callback.answer(text=text, reply_markup=markup)


@router.callback_query(MainMenuCallback.filter(F.next_menu_prefix == "activities"))
@router.callback_query(ActivitiesMenuCallback.filter(F.action == "menu"))
async def activities_menu(callback: types.CallbackQuery) -> None:
    await edit_or_answer(
        callback,
        _(
            "🗓 <b>Активности ITAM</b>\n\n"
            "Здесь можно найти мероприятия и курсы, посмотреть дату, место и "
            "описание, записаться и отметить посещение."
        ),
        activities_menu_keyboard(),
    )


@router.callback_query(ActivitiesMenuCallback.filter(F.action == "list"))
async def activities_list(
    callback: types.CallbackQuery,
    callback_data: ActivitiesMenuCallback,
    activities_controller: ActivitiesController,
) -> None:
    kind = callback_data.kind
    activities = activities_controller.get_activities(
        kind=None if kind == "all" else kind
    )
    if activities:
        msg_text = _(
            "🗓 <b>Каталог активностей</b>\n\n"
            "Выбери активность, чтобы открыть карточку:"
        )
        markup = activities_list_keyboard(activities, kind)
    else:
        msg_text = _("Пока нет предстоящих активностей в этом разделе. Загляни позже!")
        markup = activities_menu_keyboard()
    await edit_or_answer(callback, msg_text, markup)


@router.callback_query(ActivitiesMenuCallback.filter(F.action == "find"))
async def activities_find(
    callback: types.CallbackQuery,
    state: FSMContext,
) -> None:
    await state.set_state(ActivitiesSearchForm.query)
    await edit_or_answer(
        callback,
        _(
            "🔎 Отправь название мероприятия, курса или место проведения — "
            "я поищу по каталогу."
        ),
        activities_menu_keyboard(),
    )


@router.message(ActivitiesSearchForm.query)
async def activities_search(
    message: types.Message,
    state: FSMContext,
    activities_controller: ActivitiesController,
) -> None:
    await state.clear()
    search_query = (message.text or "").strip()
    if len(search_query) < 2:
        await message.answer(
            _("Слишком короткий запрос: нужно минимум 2 символа"),
            reply_markup=activities_menu_keyboard(),
        )
        return
    activities = activities_controller.search(search_query)
    if not activities:
        await message.answer(
            _("По запросу «{query}» ничего не найдено").format(query=search_query),
            reply_markup=activities_menu_keyboard(),
        )
        return
    await message.answer(
        _("🔎 Результаты поиска по запросу «{query}»:").format(query=search_query),
        reply_markup=activities_list_keyboard(activities, "all"),
    )


def my_activities_text(user_activities: list[UserActivity]) -> str:
    """Список записей пользователя"""
    lines = [_("📝 <b>Мои записи</b>")]
    for user_activity in user_activities:
        activity = user_activity.activity
        status = (
            _("посещение отмечено")
            if user_activity.registration.is_checked_in
            else _("посещение не отмечено")
        )
        lines.append(
            _("• {title} — {date}\n   {place}, {status}").format(
                title=activity.title,
                date=format_activity_date(activity),
                place=activity.place,
                status=status,
            )
        )
    return "\n".join(lines)


@router.callback_query(ActivitiesMenuCallback.filter(F.action == "my"))
async def activities_my(
    callback: types.CallbackQuery,
    tg_user: TelegramUser,
    activities_controller: ActivitiesController,
) -> None:
    user_activities = activities_controller.get_my_activities(tg_user.tg_id)
    if user_activities:
        msg_text = my_activities_text(user_activities)
        markup = activities_my_keyboard(user_activities)
    else:
        msg_text = _(
            "📝 У тебя пока нет записей. Выбери активность в каталоге и запишись!"
        )
        markup = activities_menu_keyboard()
    await edit_or_answer(callback, msg_text, markup)


@router.callback_query(ActivityCallback.filter(F.action == "card"))
async def activity_card_handler(
    callback: types.CallbackQuery,
    callback_data: ActivityCallback,
    tg_user: TelegramUser,
    activities_controller: ActivitiesController,
) -> None:
    activity = activities_controller.get_activity(callback_data.activity_id)
    if activity is None:
        await callback.answer(text=_("Активность не найдена"), show_alert=True)
        return
    registration = activities_controller.get_registration(activity.id, tg_user.tg_id)
    text, markup = activity_card(activity, registration, callback_data.kind)
    await edit_or_answer(callback, text, markup)


@router.callback_query(ActivityCallback.filter(F.action == "register"))
async def activity_register(
    callback: types.CallbackQuery,
    callback_data: ActivityCallback,
    tg_user: TelegramUser,
    activities_controller: ActivitiesController,
) -> None:
    activity = activities_controller.get_activity(callback_data.activity_id)
    if activity is None:
        await callback.answer(text=_("Активность не найдена"), show_alert=True)
        return
    try:
        activities_controller.register(activity.id, tg_user.tg_id)
    except ActivityIsFull:
        await callback.answer(text=_("Свободных мест больше нет 😔"), show_alert=True)
        return
    except ActivityNotFound:
        await callback.answer(text=_("Активность не найдена"), show_alert=True)
        return
    except AlreadyRegistered:
        confirmation = _("Ты уже записан(а) на эту активность")
        answer_text = _("Ты уже записан(а)")
    else:
        confirmation = _("✅ <b>Запись подтверждена!</b>\n{title} — {date}").format(
            title=activity.title,
            date=format_activity_date(activity),
        )
        answer_text = _("Запись подтверждена ✅")
    # перечитываем активность: обновились счётчик мест и статус записи
    activity = activities_controller.get_activity(activity.id) or activity
    registration = activities_controller.get_registration(activity.id, tg_user.tg_id)
    text, markup = activity_card(
        activity, registration, callback_data.kind, confirmation
    )
    await edit_or_answer(callback, text, markup, answer_text=answer_text)


@router.callback_query(ActivityCallback.filter(F.action == "cancel"))
async def activity_cancel(
    callback: types.CallbackQuery,
    callback_data: ActivityCallback,
    tg_user: TelegramUser,
    activities_controller: ActivitiesController,
) -> None:
    activity = activities_controller.get_activity(callback_data.activity_id)
    if activity is None:
        await callback.answer(text=_("Активность не найдена"), show_alert=True)
        return
    try:
        activities_controller.cancel(activity.id, tg_user.tg_id)
    except NotRegistered:
        confirmation = _("Ты не был(а) записан(а) на эту активность")
        answer_text = _("Ты не записан(а)")
    else:
        confirmation = _("❌ <b>Запись отменена:</b> {title}").format(
            title=activity.title
        )
        answer_text = _("Запись отменена")
    activity = activities_controller.get_activity(activity.id) or activity
    registration = activities_controller.get_registration(activity.id, tg_user.tg_id)
    text, markup = activity_card(
        activity, registration, callback_data.kind, confirmation
    )
    await edit_or_answer(callback, text, markup, answer_text=answer_text)


@router.callback_query(ActivityCallback.filter(F.action == "checkin"))
async def activity_check_in(
    callback: types.CallbackQuery,
    callback_data: ActivityCallback,
    tg_user: TelegramUser,
    activities_controller: ActivitiesController,
) -> None:
    activity = activities_controller.get_activity(callback_data.activity_id)
    if activity is None:
        await callback.answer(text=_("Активность не найдена"), show_alert=True)
        return
    try:
        activities_controller.check_in(activity.id, tg_user.tg_id)
    except NotRegistered:
        await callback.answer(text=_("Сначала запишись на активность"), show_alert=True)
        return
    except AlreadyCheckedIn:
        confirmation = _("Посещение уже было отмечено ранее")
        answer_text = _("Посещение уже отмечено")
    else:
        confirmation = _("✅ <b>Посещение отмечено!</b>\n{title} — {date}").format(
            title=activity.title,
            date=format_activity_date(activity),
        )
        answer_text = _("Посещение отмечено ✅")
    activity = activities_controller.get_activity(activity.id) or activity
    registration = activities_controller.get_registration(activity.id, tg_user.tg_id)
    text, markup = activity_card(
        activity, registration, callback_data.kind, confirmation
    )
    await edit_or_answer(callback, text, markup, answer_text=answer_text)
