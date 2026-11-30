from dataclasses import asdict
from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from domain.exception.client_exception import ClientNotFoundError
from domain.exception.domain_exception import DomainError
from domain.exception.visit_exception import (
    VisitCancelledError,
    VisitCollectorNotFoundError,
    VisitNotFoundError,
)
from domain.model.visit import Visit, VisitSchedule
from domain.spi.visit_ports import CalendarSyncError, VisitCalendarPort
from domain.util.constants import VISIT_CLIENT_CHANGE_MESSAGE, CalendarSyncStatus
from infrastructure.output.postgresql.entity.client_entity import ClientEntity
from infrastructure.output.postgresql.entity.sample_entity import SampleEntity
from infrastructure.output.postgresql.entity.user_entity import UserEntity
from infrastructure.output.postgresql.entity.visit_entity import VisitEntity


class VisitRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    @staticmethod
    def _query():
        return (
            select(VisitEntity, ClientEntity.name, UserEntity.name)
            .join(ClientEntity, VisitEntity.client_id == ClientEntity.id)
            .join(UserEntity, VisitEntity.collector_id == UserEntity.id)
        )

    @staticmethod
    def _to_domain(entity: VisitEntity, client: str, collector: str) -> Visit:
        return Visit(
            id=entity.id,
            schedule=VisitSchedule(
                entity.client_id,
                entity.collector_id,
                entity.location,
                entity.starts_at,
                entity.ends_at,
            ),
            client_name=client,
            collector_name=collector,
            cancelled=entity.cancelled,
            calendar_sync_status=(
                CalendarSyncStatus.PENDING
                if entity.calendar_sync_at
                else CalendarSyncStatus.SYNCED
            ),
        )

    async def list_visits(self) -> list[Visit]:
        result = await self.session.execute(
            self._query().order_by(VisitEntity.starts_at, VisitEntity.id)
        )
        return [self._to_domain(*row) for row in result]

    async def get_visit(self, visit_id: UUID) -> Visit:
        result = await self.session.execute(
            self._query().where(VisitEntity.id == visit_id)
        )
        row = result.one_or_none()
        if row is None:
            raise VisitNotFoundError()
        return self._to_domain(*row)

    async def list_clients(self) -> list[tuple[UUID, str]]:
        result = await self.session.execute(
            select(ClientEntity.id, ClientEntity.name).order_by(
                ClientEntity.name, ClientEntity.id
            )
        )
        return [(identifier, name) for identifier, name in result]

    async def list_collectors(self) -> list[tuple[UUID, str]]:
        result = await self.session.execute(
            select(UserEntity.id, UserEntity.name)
            .where(UserEntity.client_id.is_(None))
            .order_by(UserEntity.name, UserEntity.id)
        )
        return [(identifier, name) for identifier, name in result]

    async def create_visit(self, schedule: VisitSchedule) -> Visit:
        await self._check_relations(schedule)
        entity = VisitEntity(**asdict(schedule))
        self.session.add(entity)
        return await self._save(entity)

    async def reschedule_visit(self, visit_id: UUID, schedule: VisitSchedule) -> Visit:
        entity = await self._lock(visit_id)
        if entity.cancelled:
            raise VisitCancelledError()
        await self._check_relations(schedule)
        if entity.client_id != schedule.client_id and await self.session.scalar(
            select(SampleEntity.id).where(SampleEntity.visit_id == visit_id).limit(1)
        ):
            raise DomainError(VISIT_CLIENT_CHANGE_MESSAGE)
        for key, value in asdict(schedule).items():
            setattr(entity, key, value)
        return await self._save(entity)

    async def cancel_visit(self, visit_id: UUID) -> Visit:
        entity = await self._lock(visit_id)
        if entity.cancelled:
            return await self.get_visit(entity.id)
        entity.cancelled = True
        return await self._save(entity)

    async def sync_next(self, calendar: VisitCalendarPort) -> bool:
        async with self.session.begin():
            result = await self.session.execute(
                self._query()
                .where(VisitEntity.calendar_sync_at <= datetime.now(UTC))
                .order_by(VisitEntity.calendar_sync_at, VisitEntity.id)
                .limit(1)
                .with_for_update(of=VisitEntity, skip_locked=True)
            )
            row = result.one_or_none()
            if row is None:
                return False
            entity = row[0]
            try:
                await calendar.sync(self._to_domain(*row))
            except CalendarSyncError:
                entity.calendar_sync_at = datetime.now(UTC) + timedelta(seconds=60)
            else:
                entity.calendar_sync_at = None
        return True

    async def _save(self, entity: VisitEntity) -> Visit:
        entity.calendar_sync_at = datetime.now(UTC)
        await self.session.flush()
        visit = await self.get_visit(entity.id)
        await self.session.commit()
        return visit

    async def _lock(self, visit_id: UUID) -> VisitEntity:
        entity = await self.session.scalar(
            select(VisitEntity).where(VisitEntity.id == visit_id).with_for_update()
        )
        if entity is None:
            raise VisitNotFoundError()
        return entity

    async def _check_relations(self, schedule: VisitSchedule) -> None:
        if await self.session.get(ClientEntity, schedule.client_id) is None:
            raise ClientNotFoundError()
        collector = await self.session.get(UserEntity, schedule.collector_id)
        if collector is None or collector.client_id is not None:
            raise VisitCollectorNotFoundError()
