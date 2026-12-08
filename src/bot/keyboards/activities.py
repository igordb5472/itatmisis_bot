import typing as tp
from aiogram import types

from aiogram.filters.callback_data import CallbackData
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.utils.i18n import gettext as _

from .menu import MainMenuCallback
from repositories.activities.models import (
    Activity,
    ActivityRegistration,
    UserActivity,
)

ACTIVITIES_ACTIONS = tp.Literal["menu", "list", "find", "my"]
ACTIVITY_ACTIONS = tp.Literal["card", "register", "cancel", "checkin"]


class ActivitiesMenuCallback(CallbackData, prefix="activities"):
    action: ACTIVITIES_ACTIONS
    kind: str = "all"


class ActivityCallback(CallbackData, prefix="activity"):
    activity_id: int
    action: ACTIVITY_ACTIONS
    kind: str = "all"


def activities_menu_keyboard() -> types.InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(
        types.InlineKeyboardButton(
            text=_("🗓 Мероприятия"),
            callback_data=ActivitiesMenuCallback(action="list", kind="event").pack(),
        ),
    )
    builder.row(
        types.InlineKeyboardButton(
            text=_("📚 Курсы"),
            callback_data=ActivitiesMenuCallback(action="list", kind="course").pack(),
        ),
    )
    builder.row(
        types.InlineKeyboardButton(
            text=_("🔎 Найти активность"),
            callback_data=ActivitiesMenuCallback(action="find").pack(),
        ),
    )
    builder.row(
        types.InlineKeyboardButton(
            text=_("📝 Мои записи"),
            callback_data=ActivitiesMenuCallback(action="my").pack(),
        ),
    )
    builder.row(
        types.InlineKeyboardButton(
            text=_("↩️ Назад"),
            callback_data=MainMenuCallback(next_menu_prefix="menu").pack(),
        ),
    )
    return builder.as_markup()


def activities_list_keyboard(
    activities: list[Activity], kind: str = "all"
) -> types.InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for activity in activities:
        builder.row(
            types.InlineKeyboardButton(
                text=(
                    f"{activity.title} — "
                    f"{activity.starts_at.strftime('%d.%m %H:%M')}"
                ),
                callback_data=ActivityCallback(
                    activity_id=activity.id, action="card", kind=kind
                ).pack(),
            )
        )
    builder.row(
        types.InlineKeyboardButton(
            text=_("↩️ Назад"),
            callback_data=ActivitiesMenuCallback(action="menu").pack(),
        ),
    )
    return builder.as_markup()


def activity_card_keyboard(
    activity: Activity,
    registration: ActivityRegistration | None,
    kind: str = "all",
) -> types.InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    if registration is None:
        if not activity.is_full:
            builder.row(
                types.InlineKeyboardButton(
                    text=_("✅ Записаться"),
                    callback_data=ActivityCallback(
                        activity_id=activity.id, action="register", kind=kind
                    ).pack(),
                ),
            )
    elif not registration.is_checked_in:
        builder.row(
            types.InlineKeyboardButton(
                text=_("🎟 Отметить посещение"),
                callback_data=ActivityCallback(
                    activity_id=activity.id, action="checkin", kind=kind
                ).pack(),
            ),
        )
        builder.row(
            types.InlineKeyboardButton(
                text=_("❌ Отменить запись"),
                callback_data=ActivityCallback(
                    activity_id=activity.id, action="cancel", kind=kind
                ).pack(),
            ),
        )
    builder.row(
        types.InlineKeyboardButton(
            text=_("↩️ Назад"),
            callback_data=ActivitiesMenuCallback(action="list", kind=kind).pack(),
        ),
    )
    return builder.as_markup()


def activities_my_keyboard(
    user_activities: list[UserActivity],
) -> types.InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for user_activity in user_activities:
        activity = user_activity.activity
        mark = "✅" if user_activity.registration.is_checked_in else "📝"
        builder.row(
            types.InlineKeyboardButton(
                text=(
                    f"{mark} {activity.title} — "
                    f"{activity.starts_at.strftime('%d.%m %H:%M')}"
                ),
                callback_data=ActivityCallback(
                    activity_id=activity.id, action="card"
                ).pack(),
            )
        )
    builder.row(
        types.InlineKeyboardButton(
            text=_("↩️ Назад"),
            callback_data=ActivitiesMenuCallback(action="menu").pack(),
        ),
    )
    return builder.as_markup()
