from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from domain.exception.client_exception import ClientNotFoundError
from domain.exception.domain_exception import DomainError
from domain.exception.visit_exception import (
    VisitCancelledError,
    VisitCollectorNotFoundError,
    VisitNotFoundError,
)
from domain.spi.visit_calendar_job_port import VISIT_CALENDAR_JOB
from domain.util.constants import VISIT_CLIENT_CHANGE_MESSAGE
from infrastructure.output.postgresql.database.visit_notifications import (
    notify_visit_sync,
)
from infrastructure.output.postgresql.entity.background_job_entity import (
    BackgroundJobEntity,
)
from infrastructure.output.postgresql.entity.client_entity import ClientEntity
from infrastructure.output.postgresql.entity.sample_entity import SampleEntity
from infrastructure.output.postgresql.entity.user_entity import UserEntity
from infrastructure.output.postgresql.entity.visit_entity import VisitEntity
from infrastructure.output.postgresql.entity.visit_record import VisitRecord
from infrastructure.output.postgresql.repository.background_job_repository import (
    BackgroundJobRepository,
)


class VisitRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    @staticmethod
    def _query():
        return (
            select(
                VisitEntity,
                ClientEntity.name,
                UserEntity.name,
                BackgroundJobEntity.available_at,
            )
            .outerjoin(
                BackgroundJobEntity,
                and_(
                    BackgroundJobEntity.subject_id == VisitEntity.id,
                    BackgroundJobEntity.kind == VISIT_CALENDAR_JOB,
                ),
            )
            .join(ClientEntity, VisitEntity.client_id == ClientEntity.id)
            .join(UserEntity, VisitEntity.collector_id == UserEntity.id)
        )

    async def list_visits(self) -> list[VisitRecord]:
        result = await self.session.execute(
            self._query().order_by(VisitEntity.starts_at, VisitEntity.id)
        )
        return [VisitRecord(*row) for row in result]

    async def get_visit(self, visit_id: UUID) -> VisitRecord:
        result = await self.session.execute(
            self._query().where(VisitEntity.id == visit_id)
        )
        row = result.one_or_none()
        if row is None:
            raise VisitNotFoundError()
        return VisitRecord(*row)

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

    async def create_visit(self, entity: VisitEntity) -> VisitRecord:
        await self._check_relations(entity)
        self.session.add(entity)
        return await self._save(entity)

    async def reschedule_visit(
        self, visit_id: UUID, changes: VisitEntity
    ) -> VisitRecord:
        entity = await self._lock(visit_id)
        if entity.cancelled:
            raise VisitCancelledError()
        await self._check_relations(changes)
        if entity.client_id != changes.client_id and await self.session.scalar(
            select(SampleEntity.id).where(SampleEntity.visit_id == visit_id).limit(1)
        ):
            raise DomainError(VISIT_CLIENT_CHANGE_MESSAGE)
        entity.client_id = changes.client_id
        entity.collector_id = changes.collector_id
        entity.location = changes.location
        entity.starts_at = changes.starts_at
        entity.ends_at = changes.ends_at
        return await self._save(entity)

    async def cancel_visit(self, visit_id: UUID) -> VisitRecord:
        entity = await self._lock(visit_id)
        if entity.cancelled:
            return await self.get_visit(entity.id)
        entity.cancelled = True
        return await self._save(entity)

    async def _save(self, entity: VisitEntity) -> VisitRecord:
        await self.session.flush()
        await BackgroundJobRepository(self.session).schedule(
            VISIT_CALENDAR_JOB, entity.id, datetime.now(UTC)
        )
        visit = await self.get_visit(entity.id)
        await notify_visit_sync(self.session)
        await self.session.commit()
        return visit

    async def _lock(self, visit_id: UUID) -> VisitEntity:
        entity = await self.session.scalar(
            select(VisitEntity).where(VisitEntity.id == visit_id).with_for_update()
        )
        if entity is None:
            raise VisitNotFoundError()
        return entity

    async def _check_relations(self, changes: VisitEntity) -> None:
        if await self.session.get(ClientEntity, changes.client_id) is None:
            raise ClientNotFoundError()
        collector = await self.session.get(UserEntity, changes.collector_id)
        if collector is None or collector.client_id is not None:
            raise VisitCollectorNotFoundError()
