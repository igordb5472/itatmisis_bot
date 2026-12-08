import typing as tp
import datetime as dt
from dataclasses import dataclass

ACTIVITY_KINDS = tp.Literal["event", "course"]


class ActivitiesError(Exception):
    """Базовое исключение домена активностей"""


class ActivityNotFound(ActivitiesError):
    """Активность не найдена"""


class AlreadyRegistered(ActivitiesError):
    """Пользователь уже записан на активность"""


class NotRegistered(ActivitiesError):
    """Пользователь не записан на активность"""


class AlreadyCheckedIn(ActivitiesError):
    """Посещение уже отмечено"""


class ActivityIsFull(ActivitiesError):
    """Свободных мест больше нет"""


@dataclass
class Activity:
    """Мероприятие или курс ITAM

    Attributes
    ----------
    id : int
        Идентификатор активности
    kind : str
        Тип активности: event (мероприятие) или course (курс)
    title : str
        Название активности
    description : str
        Описание для карточки активности
    place : str
        Место проведения
    starts_at : datetime
        Дата и время начала
    ends_at : datetime | None
        Дата и время окончания (опционально)
    capacity : int | None
        Максимальное количество участников (None — без ограничения)
    registered_count : int
        Сколько пользователей уже записано
    """

    id: int
    kind: tp.Annotated[str, ACTIVITY_KINDS]
    title: str
    description: str
    place: str
    starts_at: dt.datetime
    ends_at: dt.datetime | None = None
    capacity: int | None = None
    registered_count: int = 0

    @property
    def seats_left(self) -> int | None:
        """Сколько осталось свободных мест (None — количество не ограничено)"""
        if self.capacity is None:
            return None
        return max(self.capacity - self.registered_count, 0)

    @property
    def is_full(self) -> bool:
        """Заняты ли все места"""
        return self.capacity is not None and self.registered_count >= self.capacity


@dataclass
class ActivityRegistration:
    """Запись пользователя на активность

    Attributes
    ----------
    activity_id : int
        Идентификатор активности
    user_id : int
        id пользователя в телеграме
    registered_at : datetime
        Когда пользователь записался
    checked_in_at : datetime | None
        Когда отмечено посещение (None — посещение не отмечено)
    """

    activity_id: int
    user_id: int
    registered_at: dt.datetime
    checked_in_at: dt.datetime | None = None

    @property
    def is_checked_in(self) -> bool:
        """Отмечено ли посещение"""
        return self.checked_in_at is not None


@dataclass
class UserActivity:
    """Активность вместе с записью пользователя (раздел «Мои записи»)"""

    activity: Activity
    registration: ActivityRegistration
