"""
Сервисы ITAM, доступные с главного экрана.

- список сервисов ITAM (менторская программа, стажировки, дайджест и т.д.);
- карточка сервиса с описанием и ссылкой.

Сервисы хранятся в таблице `itam_services` (см. `postgres/create_tables.sql`).
"""

import typing as tp

from aiogram import types, Router, F
from aiogram.utils.i18n import gettext as _

from repositories.services import ITAMServicesRepositoryBase

from ..keyboards.menu import MainMenuCallback
from ..keyboards.services import (
    ITAMServicesCallback,
    itam_services_keyboard,
    itam_service_card_keyboard,
)

router: tp.Final[Router] = Router(name="services")


@router.callback_query(MainMenuCallback.filter(F.next_menu_prefix == "services"))
@router.callback_query(ITAMServicesCallback.filter(F.action == "menu"))
async def services_menu(
    callback: types.CallbackQuery,
    services_repo: ITAMServicesRepositoryBase,
) -> None:
    services = services_repo.get_services()
    if services:
        msg_text = _("🧩 <b>Сервисы ITAM</b>\n\nВыбери сервис, чтобы узнать подробнее:")
    else:
        msg_text = _("🧩 <b>Сервисы ITAM</b>\n\nСписок сервисов скоро появится")
    markup = itam_services_keyboard(services)
    if callback.message:
        await callback.message.edit_text(msg_text, reply_markup=markup)
        await callback.answer()
    else:
        await callback.answer(text=msg_text, reply_markup=markup)


@router.callback_query(ITAMServicesCallback.filter(F.action == "card"))
async def service_card(
    callback: types.CallbackQuery,
    callback_data: ITAMServicesCallback,
    services_repo: ITAMServicesRepositoryBase,
) -> None:
    service = services_repo.get_service(callback_data.key_name)
    if service is None:
        await callback.answer(text=_("Сервис не найден"), show_alert=True)
        return
    msg_text = _("<b>{title}</b>\n\n{description}").format(
        title=service.title,
        description=service.description,
    )
    markup = itam_service_card_keyboard(service)
    if callback.message:
        await callback.message.edit_text(msg_text, reply_markup=markup)
        await callback.answer()
    else:
        await callback.answer(text=msg_text, reply_markup=markup)
