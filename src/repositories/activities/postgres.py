import typing as tp

import psycopg2

from .base import ActivitiesRepositoryBase
from .models import (
    ActivitiesError,
    Activity,
    ActivityIsFull,
    ActivityNotFound,
    ActivityRegistration,
    AlreadyCheckedIn,
    AlreadyRegistered,
    NotRegistered,
    UserActivity,
)

# Набор колонок карточки активности (последняя — количество записавшихся)
ACTIVITY_FIELDS = """
    a.id,
    a.kind,
    a.title,
    a.description,
    a.place,
    a.starts_at,
    a.ends_at,
    a.capacity,
    (
        select count(*)
        from activity_registrations ar
        where ar.activity_id = a.id
    ) as registered_count
"""

REGISTRATION_FIELDS = """
    ar.activity_id,
    ar.user_id,
    ar.registered_at,
    ar.checked_in_at
"""

# Колонки для insert/update ... returning (без алиаса таблицы)
REGISTRATION_RETURNING_FIELDS = """
    activity_id,
    user_id,
    registered_at,
    checked_in_at
"""


class ActivitiesRepositoryPostgres(ActivitiesRepositoryBase):
    def __init__(self, connection: psycopg2.extensions.connection) -> None:
        self.conn = connection

    @staticmethod
    def _activity_from_row(row: tuple) -> Activity:
        (
            activity_id,
            kind,
            title,
            description,
            place,
            starts_at,
            ends_at,
            capacity,
            registered_count,
        ) = row
        return Activity(
            id=activity_id,
            kind=kind,
            title=title,
            description=description,
            place=place,
            starts_at=starts_at,
            ends_at=ends_at,
            capacity=capacity,
            registered_count=registered_count,
        )

    @staticmethod
    def _registration_from_row(row: tuple) -> ActivityRegistration:
        activity_id, user_id, registered_at, checked_in_at = row
        return ActivityRegistration(
            activity_id=activity_id,
            user_id=user_id,
            registered_at=registered_at,
            checked_in_at=checked_in_at,
        )

    def get_activities(
        self, kind: str | None = None, actual_only: bool = True
    ) -> list[Activity]:
        query = f"select {ACTIVITY_FIELDS} from activities a"
        filters: list[str] = []
        params: list[tp.Any] = []
        if kind is not None:
            filters.append("a.kind = %s")
            params.append(kind)
        if actual_only:
            filters.append("a.starts_at >= now()")
        if filters:
            query += " where " + " and ".join(filters)
        query += " order by a.starts_at;"

        cur = self.conn.cursor()
        cur.execute(query, tuple(params))
        result = cur.fetchall()
        cur.close()
        return [self._activity_from_row(row) for row in result]

    def get_activity(self, activity_id: int) -> Activity | None:
        cur = self.conn.cursor()
        cur.execute(
            f"""
            select {ACTIVITY_FIELDS}
            from activities a
            where a.id = %s;
            """,
            (activity_id,),
        )
        result = cur.fetchone()
        cur.close()
        if result is None:
            return None
        return self._activity_from_row(result)

    def search_activities(
        self, search_query: str, actual_only: bool = True
    ) -> list[Activity]:
        pattern = f"%{search_query.strip()}%"
        query = f"""
            select {ACTIVITY_FIELDS}
            from activities a
            where (
                a.title ilike %s
                or a.description ilike %s
                or a.place ilike %s
            )
        """
        if actual_only:
            query += " and a.starts_at >= now()"
        query += " order by a.starts_at;"

        cur = self.conn.cursor()
        cur.execute(query, (pattern, pattern, pattern))
        result = cur.fetchall()
        cur.close()
        return [self._activity_from_row(row) for row in result]

    def get_registration(
        self, activity_id: int, tg_id: int
    ) -> ActivityRegistration | None:
        cur = self.conn.cursor()
        cur.execute(
            f"""
            select {REGISTRATION_FIELDS}
            from activity_registrations ar
            where ar.activity_id = %s and ar.user_id = %s;
            """,
            (activity_id, tg_id),
        )
        result = cur.fetchone()
        cur.close()
        if result is None:
            return None
        return self._registration_from_row(result)

    def get_user_registrations(self, tg_id: int) -> list[UserActivity]:
        cur = self.conn.cursor()
        cur.execute(
            f"""
            select {ACTIVITY_FIELDS}, ar.registered_at, ar.checked_in_at
            from activity_registrations ar
            join activities a on a.id = ar.activity_id
            where ar.user_id = %s
            order by a.starts_at;
            """,
            (tg_id,),
        )
        result = cur.fetchall()
        cur.close()
        return [
            UserActivity(
                activity=self._activity_from_row(row[:9]),
                registration=ActivityRegistration(
                    activity_id=row[0],
                    user_id=tg_id,
                    registered_at=row[9],
                    checked_in_at=row[10],
                ),
            )
            for row in result
        ]

    def register_user(self, activity_id: int, tg_id: int) -> ActivityRegistration:
        cur = self.conn.cursor()
        try:
            # блокируем строку активности, чтобы не превысить количество мест
            cur.execute(
                """
                select id, capacity
                from activities
                where id = %s
                for update;
                """,
                (activity_id,),
            )
            activity = cur.fetchone()
            if activity is None:
                raise ActivityNotFound(f"activity {activity_id} not found")
            capacity = activity[1]

            cur.execute(
                f"""
                select {REGISTRATION_FIELDS}
                from activity_registrations ar
                where ar.activity_id = %s and ar.user_id = %s;
                """,
                (activity_id, tg_id),
            )
            if cur.fetchone() is not None:
                raise AlreadyRegistered(
                    f"user {tg_id} already registered on activity {activity_id}"
                )

            cur.execute(
                """
                select count(*)
                from activity_registrations
                where activity_id = %s;
                """,
                (activity_id,),
            )
            count_row = cur.fetchone()
            registered_count = count_row[0] if count_row is not None else 0
            if capacity is not None and registered_count >= capacity:
                raise ActivityIsFull(f"activity {activity_id} is full")

            cur.execute(
                f"""
                insert into activity_registrations (activity_id, user_id)
                values (%s, %s)
                returning {REGISTRATION_RETURNING_FIELDS};
                """,
                (activity_id, tg_id),
            )
            result = cur.fetchone()
            if result is None:
                raise ActivitiesError(
                    f"failed to register user {tg_id} on activity {activity_id}"
                )
            self.conn.commit()
            return self._registration_from_row(result)
        except Exception:
            self.conn.rollback()
            raise
        finally:
            cur.close()

    def cancel_registration(self, activity_id: int, tg_id: int) -> None:
        cur = self.conn.cursor()
        try:
            cur.execute(
                """
                delete from activity_registrations
                where activity_id = %s and user_id = %s
                returning id;
                """,
                (activity_id, tg_id),
            )
            if cur.fetchone() is None:
                raise NotRegistered(
                    f"user {tg_id} is not registered on activity {activity_id}"
                )
            self.conn.commit()
        except Exception:
            self.conn.rollback()
            raise
        finally:
            cur.close()

    def check_in_user(self, activity_id: int, tg_id: int) -> ActivityRegistration:
        cur = self.conn.cursor()
        try:
            cur.execute(
                f"""
                select {REGISTRATION_FIELDS}
                from activity_registrations ar
                where ar.activity_id = %s and ar.user_id = %s
                for update;
                """,
                (activity_id, tg_id),
            )
            registration = cur.fetchone()
            if registration is None:
                raise NotRegistered(
                    f"user {tg_id} is not registered on activity {activity_id}"
                )
            if registration[3] is not None:
                raise AlreadyCheckedIn(
                    f"user {tg_id} already checked in on activity {activity_id}"
                )

            cur.execute(
                f"""
                update activity_registrations
                set checked_in_at = current_timestamp
                where activity_id = %s and user_id = %s
                returning {REGISTRATION_RETURNING_FIELDS};
                """,
                (activity_id, tg_id),
            )
            result = cur.fetchone()
            if result is None:
                raise ActivitiesError(
                    f"failed to check in user {tg_id} on activity {activity_id}"
                )
            self.conn.commit()
            return self._registration_from_row(result)
        except Exception:
            self.conn.rollback()
            raise
        finally:
            cur.close()
