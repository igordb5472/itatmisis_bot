from dataclasses import dataclass


@dataclass
class ITAMService:
    """Сервис ITAM, доступный с главного экрана

    Attributes
    ----------
    key_name : str
        Уникальный ключ сервиса (например, mentorship)
    title : str
        Название сервиса
    description : str
        Описание сервиса для карточки
    link : str | None
        Ссылка на сервис (None — сервис описан только текстом)
    """

    key_name: str
    title: str
    description: str
    link: str | None = None
