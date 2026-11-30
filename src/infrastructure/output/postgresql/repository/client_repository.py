from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from domain.exception.domain_exception import DomainError
from domain.util.constants import CLIENT_HAS_VISITS_MESSAGE
from infrastructure.output.postgresql.entity.client_entity import ClientEntity


class ClientPostgreSQLRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_clients(self) -> list[ClientEntity]:
        result = await self.session.execute(select(ClientEntity))
        return result.scalars().all()

    async def get_client_by_id(self, client_id: str) -> ClientEntity | None:
        result = await self.session.execute(
            select(ClientEntity).where(ClientEntity.id == client_id)
        )
        return result.scalar_one_or_none()

    async def save_client(self, client_entity: ClientEntity) -> ClientEntity:
        self.session.add(client_entity)
        await self.session.commit()
        await self.session.refresh(client_entity)

        return client_entity

    async def get_client_by_email_or_nit(
        self, email: str, nit: str
    ) -> ClientEntity | None:
        result = await self.session.execute(
            select(ClientEntity).where(
                (ClientEntity.email == email) | (ClientEntity.nit == nit)
            )
        )

        return result.scalars().first()

    async def get_client_by_email_or_nit_excluding_client_id(
        self,
        email: str,
        nit: str,
        client_id: str,
    ) -> ClientEntity | None:
        result = await self.session.execute(
            select(ClientEntity).where(
                ((ClientEntity.email == email) | (ClientEntity.nit == nit))
                & (ClientEntity.id != client_id)
            )
        )

        return result.scalars().first()

    async def update_client(self, client_entity: ClientEntity) -> ClientEntity:
        merged_client = await self.session.merge(client_entity)

        await self.session.commit()
        await self.session.refresh(merged_client)
        return merged_client

    async def delete_client(self, client_id: str) -> None:
        try:
            await self.session.execute(
                delete(ClientEntity).where(ClientEntity.id == client_id)
            )
            await self.session.commit()
        except IntegrityError as error:
            await self.session.rollback()
            if (
                getattr(error.orig.__cause__, "constraint_name", None)
                == "visits_client_id_fkey"
            ):
                raise DomainError(CLIENT_HAS_VISITS_MESSAGE) from error
            raise
