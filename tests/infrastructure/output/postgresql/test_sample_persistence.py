from datetime import date
from unittest.mock import AsyncMock
from uuid import UUID

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from domain.model.client import Client as DomainClient
from domain.model.sample import Sample as DomainSample
from domain.model.sample_type import SampleType as DomainSampleType
from infrastructure.output.postgresql.adapter.sample_persistence_adapter import (
    SamplePersistenceAdapter as PersistenceAdapter,
)
from infrastructure.output.postgresql.entity.client_entity import (
    ClientEntity,
)
from infrastructure.output.postgresql.entity.sample_entity import (
    SampleEntity as PersistenceEntity,
)
from infrastructure.output.postgresql.entity.sample_type_entity import (
    SampleTypeEntity,
)
from infrastructure.output.postgresql.mapper.client_entity_mapper import (
    ClientEntityMapper,
)
from infrastructure.output.postgresql.mapper.sample_entity_mapper import (
    SampleEntityMapper as PersistenceMapper,
)
from infrastructure.output.postgresql.mapper.sample_type_entity_mapper import (
    SampleTypeEntityMapper,
)

SAMPLE_ID = UUID("7c4972a5-ace8-434e-99cf-f61f21912e4a")
SAMPLE_TYPE_ID = UUID("d52f2988-24a1-4e61-976a-cffe1838025b")
CLIENT_ID = UUID("b078281c-ccee-4f44-a4f4-a05745aa70f3")


def mapper() -> PersistenceMapper:
    return PersistenceMapper(SampleTypeEntityMapper(), ClientEntityMapper())


def domain_sample() -> DomainSample:
    return DomainSample(
        id=SAMPLE_ID,
        sample_code="1001",
        sample_type=DomainSampleType(id=SAMPLE_TYPE_ID, name="Bottled water"),
        client=DomainClient(
            id=CLIENT_ID,
            name="Maximum Hotel",
            email="hotel@example.com",
            phone="5551234",
            nit="123456",
            address="Main street",
        ),
        get_sample_date=date(2024, 7, 2),
        reception_date=date(2023, 10, 1),
        analysis_date=date(2023, 10, 2),
        sample_location="Hotel's restaurant",
        responsable="John Lenon",
    )


def sample_entity() -> PersistenceEntity:
    entity = PersistenceEntity(
        id=SAMPLE_ID,
        sample_code="1001",
        sample_type_id=SAMPLE_TYPE_ID,
        client_id=CLIENT_ID,
        get_sample_date=date(2024, 7, 2),
        reception_date=date(2023, 10, 1),
        analysis_date=date(2023, 10, 2),
        sample_location="Hotel's restaurant",
        responsable="John Lenon",
    )
    entity.sample_type = SampleTypeEntity(id=SAMPLE_TYPE_ID, name="Bottled water")
    entity.client = ClientEntity(
        id=CLIENT_ID,
        name="Maximum Hotel",
        email="hotel@example.com",
        phone="5551234",
        nit="123456",
        address="Main street",
    )
    return entity


def test_sample_entity_mapper_maps_both_directions_and_lists():
    domain = domain_sample()
    entity = sample_entity()
    persistence_mapper = mapper()

    mapped_entity = persistence_mapper.to_entity(domain)
    assert mapped_entity.id == SAMPLE_ID
    assert mapped_entity.sample_type_id == SAMPLE_TYPE_ID
    assert mapped_entity.client_id == CLIENT_ID
    assert persistence_mapper.to_domain(entity) == domain
    assert persistence_mapper.to_domain_list([entity]) == [domain]


@pytest.mark.asyncio
async def test_sample_adapter_maps_and_delegates_all_operations():
    entity = sample_entity()
    domain = domain_sample()
    repository = AsyncMock()
    repository.get_samples.return_value = [entity]
    repository.get_sample_by_id.return_value = entity
    repository.get_sample_by_sample_code.return_value = entity
    repository.get_sample_by_sample_code_excluding_id.return_value = entity
    repository.save_sample.return_value = entity
    repository.update_sample.return_value = entity
    adapter = PersistenceAdapter(repository, mapper())

    assert await adapter.get_samples() == [domain]
    assert await adapter.get_sample_by_id(str(SAMPLE_ID)) == domain
    assert await adapter.get_sample_by_sample_code("1001") == domain
    assert (
        await adapter.get_sample_by_sample_code_excluding_id("1001", str(SAMPLE_ID))
        == domain
    )
    assert await adapter.save_sample(domain) == domain
    assert await adapter.update_sample(domain) == domain
    assert await adapter.delete_sample(str(SAMPLE_ID)) is None
    repository.delete_sample.assert_awaited_once_with(str(SAMPLE_ID))


@pytest.mark.asyncio
async def test_sample_adapter_returns_none_for_missing_entities():
    repository = AsyncMock()
    repository.get_sample_by_id.return_value = None
    repository.get_sample_by_sample_code.return_value = None
    repository.get_sample_by_sample_code_excluding_id.return_value = None
    adapter = PersistenceAdapter(repository, mapper())

    assert await adapter.get_sample_by_id(str(SAMPLE_ID)) is None
    assert await adapter.get_sample_by_sample_code("missing") is None
    assert (
        await adapter.get_sample_by_sample_code_excluding_id("missing", str(SAMPLE_ID))
        is None
    )


@pytest.mark.parametrize(
    ("changes_client", "has_approved_report", "blocked"),
    [(True, True, True), (True, False, False), (False, True, False)],
)
async def test_sample_repository_guards_client_reassignment(
    changes_client, has_approved_report, blocked
):
    from unittest.mock import Mock
    from uuid import uuid4

    from sqlalchemy.dialects import postgresql

    from domain.exception.sample_exception import (
        SampleClientChangeWithApprovedReportError,
    )
    from infrastructure.output.postgresql.repository.sample_repository import (
        SamplePostgreSQLRepository,
    )

    session = AsyncMock()
    current_sample, approved = Mock(), Mock()
    current_sample.scalar_one_or_none.return_value = CLIENT_ID
    approved.scalar_one.return_value = has_approved_report
    session.execute.side_effect = [current_sample, approved]
    repository = SamplePostgreSQLRepository(session)
    entity = PersistenceEntity(
        id=SAMPLE_ID, client_id=uuid4() if changes_client else CLIENT_ID
    )
    repository.get_sample_by_id = AsyncMock(return_value=entity)

    if blocked:
        with pytest.raises(SampleClientChangeWithApprovedReportError):
            await repository.update_sample(entity)
        session.merge.assert_not_awaited()
        session.commit.assert_not_awaited()
        session.rollback.assert_awaited_once()
    else:
        assert await repository.update_sample(entity) is entity
        session.merge.assert_awaited_once_with(entity)
        session.commit.assert_awaited_once()

    first_query = session.execute.await_args_list[0].args[0]
    assert "FOR NO KEY UPDATE" in str(first_query.compile(dialect=postgresql.dialect()))
    assert session.execute.await_count == (2 if changes_client else 1)


async def test_delete_sample_translates_foreign_key_conflict():
    from asyncpg.exceptions import ForeignKeyViolationError
    from sqlalchemy.exc import IntegrityError

    from domain.exception.sample_exception import SampleInUseError
    from infrastructure.output.postgresql.repository.sample_repository import (
        SamplePostgreSQLRepository,
    )

    session = AsyncMock()
    session.execute.side_effect = IntegrityError(None, None, ForeignKeyViolationError())
    repository = SamplePostgreSQLRepository(session)

    with pytest.raises(SampleInUseError):
        await repository.delete_sample(str(SAMPLE_ID))

    session.rollback.assert_awaited_once()
    session.commit.assert_not_awaited()


async def test_available_samples_excludes_any_report_using_correlated_query():
    from unittest.mock import Mock

    from infrastructure.output.postgresql.repository.sample_repository import (
        SamplePostgreSQLRepository,
    )

    session = AsyncMock()
    result = Mock()
    result.scalars.return_value.all.return_value = []
    session.execute.return_value = result
    repository = SamplePostgreSQLRepository(session)

    assert await repository.get_samples(False) == []
    statement = str(session.execute.await_args.args[0])
    assert "NOT (EXISTS" in statement
    assert "reports.sample_id = samples.id" in statement
    assert "reports.status" not in statement


@pytest.mark.parametrize(
    "cancelled, matching_client, expired",
    [
        (True, True, False),
        (False, False, False),
        (False, True, False),
        (False, True, True),
    ],
)
async def test_sample_can_only_be_registered_for_an_active_visit_of_its_client(
    cancelled, matching_client, expired
):
    from datetime import UTC, datetime, timedelta

    from domain.exception.domain_exception import DomainError
    from infrastructure.output.postgresql.entity.visit_entity import VisitEntity
    from infrastructure.output.postgresql.repository.sample_repository import (
        SamplePostgreSQLRepository,
    )

    entity = sample_entity()
    entity.visit_id = UUID("81d28f34-cb89-46f1-aca4-e94846790c84")
    session = AsyncMock(spec=AsyncSession)
    session.scalar.return_value = VisitEntity(
        id=entity.visit_id,
        client_id=CLIENT_ID if matching_client else SAMPLE_ID,
        cancelled=cancelled,
        ends_at=datetime.now(UTC) + timedelta(days=-1 if expired else 1),
    )
    repository = SamplePostgreSQLRepository(session)
    repository.get_sample_by_id = AsyncMock(return_value=entity)

    if cancelled or not matching_client or expired:
        with pytest.raises(DomainError):
            await repository.save_sample(entity)
        session.commit.assert_not_awaited()
    else:
        assert (await repository.save_sample(entity)).visit_id == entity.visit_id
        session.commit.assert_awaited_once()
