from abc import ABC, abstractmethod

from .models import Activity, ActivityRegistration, UserActivity


class ActivitiesRepositoryBase(ABC):
    @abstractmethod
    def get_activities(
        self, kind: str | None = None, actual_only: bool = True
    ) -> list[Activity]:
        """Каталог активностей

        Args:
            kind (str | None, optional): event/course, None — мероприятия и курсы
            actual_only (bool, optional): только предстоящие активности

        Returns:
            list[Activity]: список активностей, отсортированный по дате начала
        """
        raise NotImplementedError

    @abstractmethod
    def get_activity(self, activity_id: int) -> Activity | None:
        """Карточка активности по id

        Args:
            activity_id (int): идентификатор активности

        Returns:
            Activity | None: активность или None, если её нет
        """
        raise NotImplementedError

    @abstractmethod
    def search_activities(
        self, search_query: str, actual_only: bool = True
    ) -> list[Activity]:
        """Поиск активностей по названию, описанию и месту

        Args:
            search_query (str): строка поиска
            actual_only (bool, optional): только предстоящие активности

        Returns:
            list[Activity]: найденные активности
        """
        raise NotImplementedError

    @abstractmethod
    def get_registration(
        self, activity_id: int, tg_id: int
    ) -> ActivityRegistration | None:
        """Запись пользователя на конкретную активность

        Args:
            activity_id (int): идентификатор активности
            tg_id (int): id пользователя в телеграме

        Returns:
            ActivityRegistration | None: запись или None, если пользователь не записан
        """
        raise NotImplementedError

    @abstractmethod
    def get_user_registrations(self, tg_id: int) -> list[UserActivity]:
        """Все активности, на которые записан пользователь

        Args:
            tg_id (int): id пользователя в телеграме

        Returns:
            list[UserActivity]: активности вместе с записями
        """
        raise NotImplementedError

    @abstractmethod
    def register_user(self, activity_id: int, tg_id: int) -> ActivityRegistration:
        """Запись пользователя на активность

        Args:
            activity_id (int): идентификатор активности
            tg_id (int): id пользователя в телеграме

        Raises:
            ActivityNotFound: активности не существует
            AlreadyRegistered: пользователь уже записан
            ActivityIsFull: свободных мест больше нет

        Returns:
            ActivityRegistration: созданная запись
        """
        raise NotImplementedError

    @abstractmethod
    def cancel_registration(self, activity_id: int, tg_id: int) -> None:
        """Отмена записи на активность

        Args:
            activity_id (int): идентификатор активности
            tg_id (int): id пользователя в телеграме

        Raises:
            NotRegistered: пользователь не записан на активность
        """
        raise NotImplementedError

    @abstractmethod
    def check_in_user(self, activity_id: int, tg_id: int) -> ActivityRegistration:
        """Отметка посещения активности

        Args:
            activity_id (int): идентификатор активности
            tg_id (int): id пользователя в телеграме

        Raises:
            NotRegistered: пользователь не записан на активность
            AlreadyCheckedIn: посещение уже отмечено

        Returns:
            ActivityRegistration: обновлённая запись
        """
        raise NotImplementedError
