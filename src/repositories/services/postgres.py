import psycopg2

from .base import ITAMServicesRepositoryBase
from .models import ITAMService

SERVICE_FIELDS = """
    s.key_name,
    s.title,
    s.description,
    s.link
"""


class ITAMServicesRepositoryPostgres(ITAMServicesRepositoryBase):
    def __init__(self, connection: psycopg2.extensions.connection) -> None:
        self.conn = connection

    @staticmethod
    def _service_from_row(row: tuple) -> ITAMService:
        key_name, title, description, link = row
        return ITAMService(
            key_name=key_name,
            title=title,
            description=description,
            link=link,
        )

    def get_services(self) -> list[ITAMService]:
        cur = self.conn.cursor()
        cur.execute(
            f"""
            select {SERVICE_FIELDS}
            from itam_services s
            where s.is_active = true
            order by s.sort_order, s.title;
            """
        )
        result = cur.fetchall()
        cur.close()
        return [self._service_from_row(row) for row in result]

    def get_service(self, key_name: str) -> ITAMService | None:
        cur = self.conn.cursor()
        cur.execute(
            f"""
            select {SERVICE_FIELDS}
            from itam_services s
            where s.key_name = %s and s.is_active = true;
            """,
            (key_name,),
        )
        result = cur.fetchone()
        cur.close()
        if result is None:
            return None
        return self._service_from_row(result)
