from repositories.activities import ActivitiesRepositoryBase
from repositories.activities.models import (
    Activity,
    ActivityRegistration,
    UserActivity,
)
from repositories.users import UserRepositoryBase


class ActivitiesController:
    """Бизнес-логика каталога активностей, записи и чек-ина

    - каталог мероприятий и курсов;
    - поиск по названию/описанию/месту;
    - запись на активность, отмена записи и отметка посещения.
    """

    def __init__(
        self,
        activities_repo: ActivitiesRepositoryBase,
        user_repo: UserRepositoryBase,
    ) -> None:
        self.activities_repo = activities_repo
        self.user_repo = user_repo

    def get_activities(self, kind: str | None = None) -> list[Activity]:
        """Каталог предстоящих активностей (kind=None — и мероприятия, и курсы)"""
        return self.activities_repo.get_activities(kind=kind)

    def search(self, search_query: str) -> list[Activity]:
        """Поиск предстоящих активностей по названию, описанию и месту"""
        return self.activities_repo.search_activities(search_query)

    def get_activity(self, activity_id: int) -> Activity | None:
        """Карточка активности по id"""
        return self.activities_repo.get_activity(activity_id)

    def get_registration(
        self, activity_id: int, tg_id: int
    ) -> ActivityRegistration | None:
        """Запись пользователя на активность (None — не записан)"""
        return self.activities_repo.get_registration(activity_id, tg_id)

    def get_my_activities(self, tg_id: int) -> list[UserActivity]:
        """Активности, на которые записан пользователь"""
        return self.activities_repo.get_user_registrations(tg_id)

    def register(self, activity_id: int, tg_id: int) -> ActivityRegistration:
        """Запись на активность

        Raises:
            ActivityNotFound: активности не существует
            AlreadyRegistered: пользователь уже записан
            ActivityIsFull: свободных мест больше нет
        """
        return self.activities_repo.register_user(activity_id, tg_id)

    def cancel(self, activity_id: int, tg_id: int) -> None:
        """Отмена записи на активность

        Raises:
            NotRegistered: пользователь не записан на активность
        """
        self.activities_repo.cancel_registration(activity_id, tg_id)

    def check_in(self, activity_id: int, tg_id: int) -> ActivityRegistration:
        """Отметка посещения активности

        Raises:
            NotRegistered: пользователь не записан на активность
            AlreadyCheckedIn: посещение уже отмечено
        """
        return self.activities_repo.check_in_user(activity_id, tg_id)
