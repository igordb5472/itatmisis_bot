from abc import ABC, abstractmethod

from .models import ITAMService


class ITAMServicesRepositoryBase(ABC):
    @abstractmethod
    def get_services(self) -> list[ITAMService]:
        """Список активных сервисов ITAM в порядке отображения

        Returns:
            list[ITAMService]: сервисы ITAM
        """
        raise NotImplementedError

    @abstractmethod
    def get_service(self, key_name: str) -> ITAMService | None:
        """Сервис ITAM по ключу

        Args:
            key_name (str): ключ сервиса (например, mentorship)

        Returns:
            ITAMService | None: сервис или None, если его нет
        """
        raise NotImplementedError
