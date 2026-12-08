import typing as tp
from aiogram import BaseMiddleware
from aiogram import types

from repositories.services import ITAMServicesRepositoryBase


class ITAMServicesMiddleware(BaseMiddleware):
    """Кладёт в data репозиторий сервисов ITAM (`services_repo`)"""

    def __init__(self, services_repo: ITAMServicesRepositoryBase) -> None:
        self.services_repo = services_repo

    async def __call__(
        self,
        handler: tp.Callable[
            [types.TelegramObject, tp.Dict[str, tp.Any]], tp.Awaitable[tp.Any]
        ],
        event: types.TelegramObject,
        data: tp.Dict[str, tp.Any],
    ) -> tp.Any:
        data["services_repo"] = self.services_repo

        result = await handler(event, data)

        return result
