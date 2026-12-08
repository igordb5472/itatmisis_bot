import typing as tp
from aiogram import types

from aiogram.filters.callback_data import CallbackData
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.utils.i18n import gettext as _

from .menu import MainMenuCallback
from repositories.services.models import ITAMService

SERVICES_ACTIONS = tp.Literal["menu", "card"]


class ITAMServicesCallback(CallbackData, prefix="itam_services"):
    action: SERVICES_ACTIONS
    key_name: str = ""


def itam_services_keyboard(services: list[ITAMService]) -> types.InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for service in services:
        builder.row(
            types.InlineKeyboardButton(
                text=service.title,
                callback_data=ITAMServicesCallback(
                    action="card", key_name=service.key_name
                ).pack(),
            ),
        )
    builder.row(
        types.InlineKeyboardButton(
            text=_("↩️ Назад"),
            callback_data=MainMenuCallback(next_menu_prefix="menu").pack(),
        ),
    )
    return builder.as_markup()


def itam_service_card_keyboard(service: ITAMService) -> types.InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    if service.link:
        builder.row(
            types.InlineKeyboardButton(
                text=_("🚀 Перейти"),
                url=service.link,
            ),
        )
    builder.row(
        types.InlineKeyboardButton(
            text=_("↩️ Назад"),
            callback_data=ITAMServicesCallback(action="menu").pack(),
        ),
    )
    return builder.as_markup()
