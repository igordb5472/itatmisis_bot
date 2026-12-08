import typing as tp
from aiogram import BaseMiddleware
from aiogram import types
from controllers.activities import ActivitiesController

from repositories.users import UserRepositoryBase
from repositories.activities import ActivitiesRepositoryBase


class ActivitiesMiddleware(BaseMiddleware):
    def __init__(
        self,
        user_repo: UserRepositoryBase,
        activities_repo: ActivitiesRepositoryBase,
    ) -> None:
        self.user_repo = user_repo
        self.activities_repo = activities_repo
        self.controller = ActivitiesController(
            activities_repo=self.activities_repo, user_repo=self.user_repo
        )

    async def __call__(
        self,
        handler: tp.Callable[
            [types.TelegramObject, tp.Dict[str, tp.Any]], tp.Awaitable[tp.Any]
        ],
        event: types.TelegramObject,
        data: tp.Dict[str, tp.Any],
    ) -> tp.Any:
        data["activities_controller"] = self.controller

        result = await handler(event, data)

        return result
