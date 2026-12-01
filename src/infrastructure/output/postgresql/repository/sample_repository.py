from datetime import UTC, datetime

from asyncpg.exceptions import ForeignKeyViolationError
from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from domain.exception.domain_exception import DomainError
from domain.exception.sample_exception import (
    SampleClientChangeWithApprovedReportError,
    SampleInUseError,
    SampleNotFoundError,
)
from domain.exception.visit_exception import VisitNotFoundError
from domain.util.constants import (
    VISIT_SAMPLE_CANCELLED_MESSAGE,
    VISIT_SAMPLE_CLIENT_MISMATCH_MESSAGE,
    VISIT_SAMPLE_EXPIRED_MESSAGE,
    ReportStatus,
)
from infrastructure.output.postgresql.entity.report_entity import ReportEntity
from infrastructure.output.postgresql.entity.sample_entity import SampleEntity
from infrastructure.output.postgresql.entity.visit_entity import VisitEntity


class SamplePostgreSQLRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_samples(self, has_report: bool | None = None) -> list[SampleEntity]:
        statement = (
            select(SampleEntity)
            .options(
                selectinload(SampleEntity.sample_type),
                selectinload(SampleEntity.client),
            )
            .order_by(SampleEntity.sample_code)
        )
        if has_report is not None:
            report_exists = (
                select(ReportEntity.id)
                .where(ReportEntity.sample_id == SampleEntity.id)
                .exists()
            )
            statement = statement.where(report_exists if has_report else ~report_exists)
        result = await self.session.execute(statement)
        return result.scalars().all()

    async def get_sample_by_id(self, sample_id: str) -> SampleEntity | None:
        result = await self.session.execute(
            select(SampleEntity)
            .options(
                selectinload(SampleEntity.sample_type),
                selectinload(SampleEntity.client),
            )
            .where(SampleEntity.id == sample_id)
        )
        return result.scalar_one_or_none()

    async def get_sample_by_sample_code(self, sample_code: str) -> SampleEntity | None:
        result = await self.session.execute(
            select(SampleEntity)
            .options(
                selectinload(SampleEntity.sample_type),
                selectinload(SampleEntity.client),
            )
            .where(SampleEntity.sample_code == sample_code)
        )
        return result.scalar_one_or_none()

    async def get_sample_by_sample_code_excluding_id(
        self, sample_code: str, sample_id: str
    ) -> SampleEntity | None:
        result = await self.session.execute(
            select(SampleEntity)
            .options(
                selectinload(SampleEntity.sample_type),
                selectinload(SampleEntity.client),
            )
            .where(
                (SampleEntity.sample_code == sample_code)
                & (SampleEntity.id != sample_id)
            )
        )
        return result.scalar_one_or_none()

    async def save_sample(self, entity: SampleEntity) -> SampleEntity:
        if entity.visit_id is not None:
            await self._check_visit(entity)
        self.session.add(entity)
        await self.session.commit()
        return await self.get_sample_by_id(str(entity.id))

    async def update_sample(self, entity: SampleEntity) -> SampleEntity:
        try:
            result = await self.session.execute(
                select(SampleEntity.client_id)
                .where(SampleEntity.id == entity.id)
                .with_for_update(key_share=True)
            )
            current_client_id = result.scalar_one_or_none()
            if current_client_id is None:
                raise SampleNotFoundError()
            if current_client_id != entity.client_id:
                approved = select(ReportEntity.id).where(
                    ReportEntity.sample_id == entity.id,
                    func.lower(ReportEntity.status) == ReportStatus.APPROVED.value,
                )
                result = await self.session.execute(select(approved.exists()))
                if result.scalar_one():
                    raise SampleClientChangeWithApprovedReportError()
            if entity.visit_id is not None and current_client_id != entity.client_id:
                raise DomainError(VISIT_SAMPLE_CLIENT_MISMATCH_MESSAGE)
            await self.session.merge(entity)
            await self.session.commit()
        except Exception:
            await self.session.rollback()
            raise
        return await self.get_sample_by_id(str(entity.id))

    async def _check_visit(self, entity: SampleEntity) -> None:
        visit = await self.session.scalar(
            select(VisitEntity)
            .where(VisitEntity.id == entity.visit_id)
            .with_for_update()
        )
        if visit is None:
            raise VisitNotFoundError()
        if visit.client_id != entity.client_id:
            raise DomainError(VISIT_SAMPLE_CLIENT_MISMATCH_MESSAGE)
        if visit.cancelled:
            raise DomainError(VISIT_SAMPLE_CANCELLED_MESSAGE)
        if visit.ends_at <= datetime.now(UTC):
            raise DomainError(VISIT_SAMPLE_EXPIRED_MESSAGE)

    async def delete_sample(self, sample_id: str) -> None:
        try:
            await self.session.execute(
                delete(SampleEntity).where(SampleEntity.id == sample_id)
            )
            await self.session.commit()
        except IntegrityError as error:
            await self.session.rollback()
            if (
                getattr(error.orig, "sqlstate", None)
                == ForeignKeyViolationError.sqlstate
            ):
                raise SampleInUseError() from error
            raise
