from functools import lru_cache
from pathlib import Path
from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from application.handler.analysis_method_handler_interface import (
    AnalysisMethodHandlerInterface,
)
from application.handler.analyte_handler_interface import AnalyteHandlerInterface
from application.handler.authentication_handler_interface import (
    AuthenticationHandlerInterface,
)
from application.handler.client_handler_interface import ClientHandlerInterface
from application.handler.criteria_handler_interface import CriteriaHandlerInterface
from application.handler.impl.analysis_method_handler import AnalysisMethodHandler
from application.handler.impl.analyte_handler import AnalyteHandler
from application.handler.impl.authentication_handler import AuthenticationHandler
from application.handler.impl.client_handler import ClientHandler
from application.handler.impl.criteria_handler import CriteriaHandler
from application.handler.impl.report_handler import ReportHandler
from application.handler.impl.role_handler import RoleHandler
from application.handler.impl.sample_handler import SampleHandler
from application.handler.impl.sample_type_handler import SampleTypeHandler
from application.handler.impl.test_handler import TestHandler
from application.handler.impl.test_type_handler import TestTypeHandler
from application.handler.impl.user_handler import UserHandler
from application.handler.impl.visit_handler import VisitHandler
from application.handler.report_handler_interface import ReportHandlerInterface
from application.handler.role_handler_interface import RoleHandlerInterface
from application.handler.sample_handler_interface import SampleHandlerInterface
from application.handler.sample_type_handler_interface import SampleTypeHandlerInterface
from application.handler.test_handler_interface import TestHandlerInterface
from application.handler.test_type_handler_interface import TestTypeHandlerInterface
from application.handler.user_handler_interface import UserHandlerInterface
from application.handler.visit_handler_interface import VisitHandlerInterface
from application.mapper.analysis_method_mapper import AnalysisMethodMapper
from application.mapper.analyte_mapper import AnalyteMapper
from application.mapper.client_mapper import ClientMapper
from application.mapper.criteria_mapper import CriteriaMapper
from application.mapper.login_mapper import LoginMapper
from application.mapper.report_mapper import ReportMapper
from application.mapper.role_mapper import RoleMapper
from application.mapper.sample_mapper import SampleMapper
from application.mapper.sample_type_mapper import SampleTypeMapper
from application.mapper.test_mapper import TestMapper
from application.mapper.test_type_mapper import TestTypeMapper
from application.mapper.user_mapper import UserMapper
from application.mapper.visit_mapper import VisitMapper
from domain.api.analysis_method_service_port import AnalysisMethodServicePort
from domain.api.analyte_service_port import AnalyteServicePort
from domain.api.client_service_port import ClientServicePort
from domain.api.criteria_service_port import CriteriaServicePort
from domain.api.report_service_port import ReportServicePort
from domain.api.role_service_port import RoleServicePort
from domain.api.sample_service_port import SampleServicePort
from domain.api.sample_type_service_port import SampleTypeServicePort
from domain.api.test_service_port import TestServicePort
from domain.api.test_type_service_port import TestTypeServicePort
from domain.api.user_service_port import UserServicePort
from domain.api.visit_service_port import VisitServicePort
from domain.policy.action_policy import ActionPolicy
from domain.spi.analysis_method_persistence_port import AnalysisMethodPersistencePort
from domain.spi.analyte_persistence_port import AnalytePersistencePort
from domain.spi.authentication_service_port import AuthenticationServicePort
from domain.spi.authorization_port import AuthorizationPort
from domain.spi.challenge_verification_port import ChallengeVerificationPort
from domain.spi.client_persistence_port import ClientPersistencePort
from domain.spi.criteria_persistence_port import CriteriaPersistencePort
from domain.spi.password_hasher_port import PasswordHasherPort
from domain.spi.refresh_token_persistence_port import RefreshTokenPersistencePort
from domain.spi.refresh_token_port import RefreshTokenPort
from domain.spi.report_pdf_port import ReportPdfPort
from domain.spi.report_persistence_port import ReportPersistencePort
from domain.spi.report_test_persistence_port import ReportTestPersistencePort
from domain.spi.role_persistence_port import RolePersistencePort
from domain.spi.sample_persistence_port import SamplePersistencePort
from domain.spi.sample_type_persistence_port import SampleTypePersistencePort
from domain.spi.test_persistence_port import TestPersistencePort
from domain.spi.test_type_persistence_port import TestTypePersistencePort
from domain.spi.token_port import TokenPort
from domain.spi.user_persistence_port import UserPersistencePort
from domain.spi.visit_ports import VisitPersistencePort
from domain.usecase.analysis_method_use_case import AnalysisMethodUseCase
from domain.usecase.analyte_use_case import AnalyteUseCase
from domain.usecase.authentication_use_case import AuthenticationUseCase
from domain.usecase.client_use_case import ClientUseCase
from domain.usecase.criteria_use_case import CriteriaUseCase
from domain.usecase.report_use_case import ReportUseCase
from domain.usecase.report_verification_use_case import ReportVerificationUseCase
from domain.usecase.role_usecase import RoleUseCase
from domain.usecase.sample_type_use_case import SampleTypeUseCase
from domain.usecase.sample_use_case import SampleUseCase
from domain.usecase.test_type_use_case import TestTypeUseCase
from domain.usecase.test_use_case import TestUseCase
from domain.usecase.user_use_case import UserUseCase
from domain.usecase.visit_use_case import VisitUseCase
from infrastructure.configuration.settings import Settings, get_settings
from infrastructure.output.authorization.casbin_authorization_adapter import (
    CasbinAuthorizationAdapter,
)
from infrastructure.output.observability.logger_adapter import (
    LoggerAdapter,
)
from infrastructure.output.pdf.report_pdf_adapter import ReportPdfAdapter
from infrastructure.output.postgresql.adapter.analysis_method_persistence_adapter import (
    AnalysisMethodPersistenceAdapter,
)
from infrastructure.output.postgresql.adapter.analyte_persistence_adapter import (
    AnalytePersistenceAdapter,
)
from infrastructure.output.postgresql.adapter.client_persistence_adapter import (
    ClientPersistenceAdapter,
)
from infrastructure.output.postgresql.adapter.criteria_persistence_adapter import (
    CriteriaPersistenceAdapter,
)
from infrastructure.output.postgresql.adapter.refresh_token_persistence_adapter import (
    RefreshTokenPersistenceAdapter,
)
from infrastructure.output.postgresql.adapter.report_persistence_adapter import (
    ReportPersistenceAdapter,
)
from infrastructure.output.postgresql.adapter.report_test_persistence_adapter import (
    ReportTestPersistenceAdapter,
)
from infrastructure.output.postgresql.adapter.role_persistence_adapter import (
    RolePersistenceAdapter,
)
from infrastructure.output.postgresql.adapter.sample_persistence_adapter import (
    SamplePersistenceAdapter,
)
from infrastructure.output.postgresql.adapter.sample_type_persistence_adapter import (
    SampleTypePersistenceAdapter,
)
from infrastructure.output.postgresql.adapter.test_persistence_adapter import (
    TestPersistenceAdapter,
)
from infrastructure.output.postgresql.adapter.test_type_persistence_adapter import (
    TestTypePersistenceAdapter,
)
from infrastructure.output.postgresql.adapter.user_persistence_adapter import (
    UserPersistenceAdapter,
)
from infrastructure.output.postgresql.adapter.visit_persistence_adapter import (
    VisitPersistenceAdapter,
)
from infrastructure.output.postgresql.database.session import get_db_session
from infrastructure.output.postgresql.mapper.analysis_method_entity_mapper import (
    AnalysisMethodEntityMapper,
)
from infrastructure.output.postgresql.mapper.analyte_entity_mapper import (
    AnalyteEntityMapper,
)
from infrastructure.output.postgresql.mapper.client_entity_mapper import (
    ClientEntityMapper,
)
from infrastructure.output.postgresql.mapper.criteria_entity_mapper import (
    CriteriaEntityMapper,
)
from infrastructure.output.postgresql.mapper.report_entity_mapper import (
    ReportEntityMapper,
)
from infrastructure.output.postgresql.mapper.role_entity_mapper import RoleEntityMapper
from infrastructure.output.postgresql.mapper.sample_entity_mapper import (
    SampleEntityMapper,
)
from infrastructure.output.postgresql.mapper.sample_type_entity_mapper import (
    SampleTypeEntityMapper,
)
from infrastructure.output.postgresql.mapper.test_entity_mapper import (
    TestEntityMapper,
)
from infrastructure.output.postgresql.mapper.test_type_entity_mapper import (
    TestTypeEntityMapper,
)
from infrastructure.output.postgresql.mapper.user_entity_mapper import UserEntityMapper
from infrastructure.output.postgresql.mapper.visit_entity_mapper import (
    VisitEntityMapper,
)
from infrastructure.output.postgresql.repository.analysis_method_repository import (
    AnalysisMethodPostgreSQLRepository,
)
from infrastructure.output.postgresql.repository.analyte_repository import (
    AnalytePostgreSQLRepository,
)
from infrastructure.output.postgresql.repository.client_repository import (
    ClientPostgreSQLRepository,
)
from infrastructure.output.postgresql.repository.criteria_repository import (
    CriteriaPostgreSQLRepository,
)
from infrastructure.output.postgresql.repository.refresh_token_repository import (
    RefreshTokenPostgreSQLRepository,
)
from infrastructure.output.postgresql.repository.report_issue_repository import (
    ReportIssueRepository,
)
from infrastructure.output.postgresql.repository.report_repository import (
    ReportPostgreSQLRepository,
)
from infrastructure.output.postgresql.repository.role_repository import (
    RolePostgreSQLRepository,
)
from infrastructure.output.postgresql.repository.sample_repository import (
    SamplePostgreSQLRepository,
)
from infrastructure.output.postgresql.repository.sample_type_repository import (
    SampleTypePostgreSQLRepository,
)
from infrastructure.output.postgresql.repository.test_repository import (
    TestPostgreSQLRepository,
)
from infrastructure.output.postgresql.repository.test_type_repository import (
    TestTypePostgreSQLRepository,
)
from infrastructure.output.postgresql.repository.user_repository import (
    UserPostgreSQLRepository,
)
from infrastructure.output.postgresql.repository.visit_repository import VisitRepository
from infrastructure.output.security.bcrypt_password_hasher import BcryptPasswordHasher
from infrastructure.output.security.jwt_adapter import JwtAdapter
from infrastructure.output.security.refresh_token_adapter import RefreshTokenAdapter
from infrastructure.output.security.turnstile_adapter import TurnstileAdapter
from infrastructure.output.storage.s3_report_pdf_storage import S3ReportPdfStorage
from infrastructure.util.constants import (
    TURNSTILE_LOGIN_ACTION,
    TURNSTILE_REPORT_VERIFICATION_ACTION,
)


@lru_cache
def get_authorization_port() -> AuthorizationPort:
    policy_directory = (
        Path(__file__).resolve().parents[1] / "output" / "authorization" / "policies"
    )
    return CasbinAuthorizationAdapter(
        str(policy_directory / "model.conf"),
        str(policy_directory / "policy.csv"),
    )


def get_criteria_mapper() -> CriteriaMapper:
    return CriteriaMapper()


def get_role_mapper() -> RoleMapper:
    return RoleMapper()


def get_role_entity_mapper() -> RoleEntityMapper:
    return RoleEntityMapper()


def get_role_repository(
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> RolePostgreSQLRepository:
    return RolePostgreSQLRepository(session)


def get_role_persistence_adapter(
    repository: Annotated[RolePostgreSQLRepository, Depends(get_role_repository)],
    mapper: Annotated[RoleEntityMapper, Depends(get_role_entity_mapper)],
) -> RolePersistencePort:
    return RolePersistenceAdapter(repository, mapper)


def get_role_usecase(
    port: Annotated[RolePersistencePort, Depends(get_role_persistence_adapter)],
) -> RoleServicePort:
    return RoleUseCase(port, LoggerAdapter("mkapi.role"))


def get_role_handler(
    mapper: Annotated[RoleMapper, Depends(get_role_mapper)],
    service: Annotated[RoleServicePort, Depends(get_role_usecase)],
) -> RoleHandlerInterface:
    return RoleHandler(mapper, service)


def get_user_mapper() -> UserMapper:
    return UserMapper()


def get_user_entity_mapper(
    role_mapper: Annotated[RoleEntityMapper, Depends(get_role_entity_mapper)],
) -> UserEntityMapper:
    return UserEntityMapper(role_mapper)


def get_user_repository(
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> UserPostgreSQLRepository:
    return UserPostgreSQLRepository(session)


def get_user_persistence_adapter(
    repository: Annotated[UserPostgreSQLRepository, Depends(get_user_repository)],
    mapper: Annotated[UserEntityMapper, Depends(get_user_entity_mapper)],
    role_repository: Annotated[RolePostgreSQLRepository, Depends(get_role_repository)],
) -> UserPersistencePort:
    return UserPersistenceAdapter(repository, mapper, role_repository)


def get_password_hasher() -> PasswordHasherPort:
    return BcryptPasswordHasher()


def get_client_mapper() -> ClientMapper:
    return ClientMapper()


def get_client_entity_mapper() -> ClientEntityMapper:
    return ClientEntityMapper()


def get_client_repository(
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> ClientPostgreSQLRepository:
    return ClientPostgreSQLRepository(session)


def get_client_persistence_adapter(
    client_repository: Annotated[
        ClientPostgreSQLRepository,
        Depends(get_client_repository),
    ],
    client_entity_mapper: Annotated[
        ClientEntityMapper,
        Depends(get_client_entity_mapper),
    ],
) -> ClientPersistencePort:
    return ClientPersistenceAdapter(
        client_repository=client_repository,
        client_entity_mapper=client_entity_mapper,
    )


def get_jwt_adapter() -> TokenPort:
    settings = get_settings()
    return JwtAdapter(
        settings.jwt_secret_key,
        settings.jwt_algorithm,
        settings.jwt_expiration_seconds,
    )


def get_refresh_token_repository(
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> RefreshTokenPostgreSQLRepository:
    return RefreshTokenPostgreSQLRepository(session)


def get_refresh_token_persistence_adapter(
    repository: Annotated[
        RefreshTokenPostgreSQLRepository, Depends(get_refresh_token_repository)
    ],
) -> RefreshTokenPersistencePort:
    return RefreshTokenPersistenceAdapter(repository)


def get_refresh_token_adapter() -> RefreshTokenPort:
    return RefreshTokenAdapter()


def get_user_usecase(
    user_persistence_port: Annotated[
        UserPersistencePort, Depends(get_user_persistence_adapter)
    ],
    role_persistence_port: Annotated[
        RolePersistencePort, Depends(get_role_persistence_adapter)
    ],
    password_hasher: Annotated[PasswordHasherPort, Depends(get_password_hasher)],
    client_persistence_port: Annotated[
        ClientPersistencePort, Depends(get_client_persistence_adapter)
    ],
) -> UserServicePort:
    return UserUseCase(
        user_persistence_port,
        role_persistence_port,
        password_hasher,
        client_persistence_port,
        LoggerAdapter("mkapi.user"),
    )


def get_user_handler(
    mapper: Annotated[UserMapper, Depends(get_user_mapper)],
    service: Annotated[UserServicePort, Depends(get_user_usecase)],
) -> UserHandlerInterface:
    return UserHandler(mapper, service)


def get_criteria_entity_mapper() -> CriteriaEntityMapper:
    return CriteriaEntityMapper()


def get_criteria_repository(
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> CriteriaPostgreSQLRepository:
    return CriteriaPostgreSQLRepository(session)


def get_criteria_persistence_adapter(
    repository: Annotated[
        CriteriaPostgreSQLRepository, Depends(get_criteria_repository)
    ],
    entity_mapper: Annotated[CriteriaEntityMapper, Depends(get_criteria_entity_mapper)],
) -> CriteriaPersistencePort:
    return CriteriaPersistenceAdapter(repository, entity_mapper)


def get_criteria_usecase(
    persistence_port: Annotated[
        CriteriaPersistencePort, Depends(get_criteria_persistence_adapter)
    ],
) -> CriteriaServicePort:
    return CriteriaUseCase(persistence_port, LoggerAdapter("mkapi.criteria"))


def get_criteria_handler(
    mapper: Annotated[CriteriaMapper, Depends(get_criteria_mapper)],
    service: Annotated[CriteriaServicePort, Depends(get_criteria_usecase)],
) -> CriteriaHandlerInterface:
    return CriteriaHandler(mapper, service)


def get_sample_type_mapper() -> SampleTypeMapper:
    return SampleTypeMapper()


def get_sample_type_entity_mapper() -> SampleTypeEntityMapper:
    return SampleTypeEntityMapper()


def get_sample_type_repository(
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> SampleTypePostgreSQLRepository:
    return SampleTypePostgreSQLRepository(session)


def get_sample_type_persistence_adapter(
    repository: Annotated[
        SampleTypePostgreSQLRepository, Depends(get_sample_type_repository)
    ],
    entity_mapper: Annotated[
        SampleTypeEntityMapper, Depends(get_sample_type_entity_mapper)
    ],
) -> SampleTypePersistencePort:
    return SampleTypePersistenceAdapter(repository, entity_mapper)


def get_sample_type_usecase(
    persistence_port: Annotated[
        SampleTypePersistencePort, Depends(get_sample_type_persistence_adapter)
    ],
) -> SampleTypeServicePort:
    return SampleTypeUseCase(persistence_port, LoggerAdapter("mkapi.sample_type"))


def get_sample_type_handler(
    mapper: Annotated[SampleTypeMapper, Depends(get_sample_type_mapper)],
    service: Annotated[SampleTypeServicePort, Depends(get_sample_type_usecase)],
) -> SampleTypeHandlerInterface:
    return SampleTypeHandler(mapper, service)


def get_test_type_mapper() -> TestTypeMapper:
    return TestTypeMapper()


def get_test_type_entity_mapper() -> TestTypeEntityMapper:
    return TestTypeEntityMapper()


def get_test_type_repository(
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> TestTypePostgreSQLRepository:
    return TestTypePostgreSQLRepository(session)


def get_test_type_persistence_adapter(
    repository: Annotated[
        TestTypePostgreSQLRepository, Depends(get_test_type_repository)
    ],
    entity_mapper: Annotated[
        TestTypeEntityMapper, Depends(get_test_type_entity_mapper)
    ],
) -> TestTypePersistencePort:
    return TestTypePersistenceAdapter(repository, entity_mapper)


def get_test_type_usecase(
    persistence_port: Annotated[
        TestTypePersistencePort, Depends(get_test_type_persistence_adapter)
    ],
) -> TestTypeServicePort:
    return TestTypeUseCase(persistence_port, LoggerAdapter("mkapi.test_type"))


def get_test_type_handler(
    mapper: Annotated[TestTypeMapper, Depends(get_test_type_mapper)],
    service_port: Annotated[TestTypeServicePort, Depends(get_test_type_usecase)],
) -> TestTypeHandlerInterface:
    return TestTypeHandler(mapper, service_port)


def get_analyte_mapper() -> AnalyteMapper:
    return AnalyteMapper()


def get_analyte_entity_mapper(
    test_type_entity_mapper: Annotated[
        TestTypeEntityMapper, Depends(get_test_type_entity_mapper)
    ],
) -> AnalyteEntityMapper:
    return AnalyteEntityMapper(test_type_entity_mapper)


def get_analyte_repository(
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> AnalytePostgreSQLRepository:
    return AnalytePostgreSQLRepository(session)


def get_analyte_persistence_adapter(
    repository: Annotated[AnalytePostgreSQLRepository, Depends(get_analyte_repository)],
    entity_mapper: Annotated[AnalyteEntityMapper, Depends(get_analyte_entity_mapper)],
) -> AnalytePersistencePort:
    return AnalytePersistenceAdapter(repository, entity_mapper)


def get_analyte_usecase(
    analyte_persistence_port: Annotated[
        AnalytePersistencePort, Depends(get_analyte_persistence_adapter)
    ],
    test_type_persistence_port: Annotated[
        TestTypePersistencePort, Depends(get_test_type_persistence_adapter)
    ],
) -> AnalyteServicePort:
    return AnalyteUseCase(
        analyte_persistence_port,
        test_type_persistence_port,
        LoggerAdapter("mkapi.analyte"),
    )


def get_analyte_handler(
    mapper: Annotated[AnalyteMapper, Depends(get_analyte_mapper)],
    service: Annotated[AnalyteServicePort, Depends(get_analyte_usecase)],
) -> AnalyteHandlerInterface:
    return AnalyteHandler(mapper, service)


def get_analysis_method_mapper() -> AnalysisMethodMapper:
    return AnalysisMethodMapper()


def get_analysis_method_entity_mapper() -> AnalysisMethodEntityMapper:
    return AnalysisMethodEntityMapper()


def get_analysis_method_repository(
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> AnalysisMethodPostgreSQLRepository:
    return AnalysisMethodPostgreSQLRepository(session)


def get_analysis_method_persistence_adapter(
    repository: Annotated[
        AnalysisMethodPostgreSQLRepository,
        Depends(get_analysis_method_repository),
    ],
    entity_mapper: Annotated[
        AnalysisMethodEntityMapper,
        Depends(get_analysis_method_entity_mapper),
    ],
) -> AnalysisMethodPersistencePort:
    return AnalysisMethodPersistenceAdapter(repository, entity_mapper)


def get_analysis_method_usecase(
    persistence_port: Annotated[
        AnalysisMethodPersistencePort,
        Depends(get_analysis_method_persistence_adapter),
    ],
) -> AnalysisMethodServicePort:
    return AnalysisMethodUseCase(
        persistence_port, LoggerAdapter("mkapi.analysis_method")
    )


def get_analysis_method_handler(
    mapper: Annotated[AnalysisMethodMapper, Depends(get_analysis_method_mapper)],
    service_port: Annotated[
        AnalysisMethodServicePort,
        Depends(get_analysis_method_usecase),
    ],
) -> AnalysisMethodHandlerInterface:
    return AnalysisMethodHandler(mapper, service_port)


def get_client_usecase(
    client_persistence_port: Annotated[
        ClientPersistencePort,
        Depends(get_client_persistence_adapter),
    ],
) -> ClientServicePort:
    return ClientUseCase(
        client_persistence_port=client_persistence_port,
        logger=LoggerAdapter("mkapi.client"),
    )


def get_client_handler(
    client_mapper: Annotated[
        ClientMapper,
        Depends(get_client_mapper),
    ],
    client_service_port: Annotated[
        ClientServicePort,
        Depends(get_client_usecase),
    ],
) -> ClientHandlerInterface:
    return ClientHandler(
        client_mapper=client_mapper,
        client_service_port=client_service_port,
    )


def get_sample_mapper() -> SampleMapper:
    return SampleMapper()


def get_sample_entity_mapper(
    sample_type_entity_mapper: Annotated[
        SampleTypeEntityMapper, Depends(get_sample_type_entity_mapper)
    ],
    client_entity_mapper: Annotated[
        ClientEntityMapper, Depends(get_client_entity_mapper)
    ],
) -> SampleEntityMapper:
    return SampleEntityMapper(sample_type_entity_mapper, client_entity_mapper)


def get_sample_repository(
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> SamplePostgreSQLRepository:
    return SamplePostgreSQLRepository(session)


def get_sample_persistence_adapter(
    repository: Annotated[SamplePostgreSQLRepository, Depends(get_sample_repository)],
    entity_mapper: Annotated[SampleEntityMapper, Depends(get_sample_entity_mapper)],
) -> SamplePersistencePort:
    return SamplePersistenceAdapter(repository, entity_mapper)


def get_sample_usecase(
    sample_persistence_port: Annotated[
        SamplePersistencePort, Depends(get_sample_persistence_adapter)
    ],
    sample_type_persistence_port: Annotated[
        SampleTypePersistencePort, Depends(get_sample_type_persistence_adapter)
    ],
    client_persistence_port: Annotated[
        ClientPersistencePort, Depends(get_client_persistence_adapter)
    ],
) -> SampleServicePort:
    return SampleUseCase(
        sample_persistence_port,
        sample_type_persistence_port,
        client_persistence_port,
        LoggerAdapter("mkapi.sample"),
    )


def get_sample_handler(
    mapper: Annotated[SampleMapper, Depends(get_sample_mapper)],
    service: Annotated[SampleServicePort, Depends(get_sample_usecase)],
) -> SampleHandlerInterface:
    return SampleHandler(mapper, service)


def get_test_mapper() -> TestMapper:
    return TestMapper()


def get_test_entity_mapper(
    test_type_entity_mapper: Annotated[
        TestTypeEntityMapper, Depends(get_test_type_entity_mapper)
    ],
    analyte_entity_mapper: Annotated[
        AnalyteEntityMapper, Depends(get_analyte_entity_mapper)
    ],
    analysis_method_entity_mapper: Annotated[
        AnalysisMethodEntityMapper, Depends(get_analysis_method_entity_mapper)
    ],
    criteria_entity_mapper: Annotated[
        CriteriaEntityMapper, Depends(get_criteria_entity_mapper)
    ],
) -> TestEntityMapper:
    return TestEntityMapper(
        test_type_entity_mapper,
        analyte_entity_mapper,
        analysis_method_entity_mapper,
        criteria_entity_mapper,
    )


def get_test_repository(
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> TestPostgreSQLRepository:
    return TestPostgreSQLRepository(session)


def get_test_persistence_adapter(
    repository: Annotated[TestPostgreSQLRepository, Depends(get_test_repository)],
    entity_mapper: Annotated[TestEntityMapper, Depends(get_test_entity_mapper)],
) -> TestPersistencePort:
    return TestPersistenceAdapter(repository, entity_mapper)


def get_test_usecase(
    test_persistence_port: Annotated[
        TestPersistencePort, Depends(get_test_persistence_adapter)
    ],
    test_type_persistence_port: Annotated[
        TestTypePersistencePort, Depends(get_test_type_persistence_adapter)
    ],
    sample_persistence_port: Annotated[
        SamplePersistencePort, Depends(get_sample_persistence_adapter)
    ],
    analyte_persistence_port: Annotated[
        AnalytePersistencePort, Depends(get_analyte_persistence_adapter)
    ],
    analysis_method_persistence_port: Annotated[
        AnalysisMethodPersistencePort,
        Depends(get_analysis_method_persistence_adapter),
    ],
    criteria_persistence_port: Annotated[
        CriteriaPersistencePort, Depends(get_criteria_persistence_adapter)
    ],
) -> TestServicePort:
    return TestUseCase(
        test_persistence_port,
        test_type_persistence_port,
        sample_persistence_port,
        analyte_persistence_port,
        analysis_method_persistence_port,
        criteria_persistence_port,
        LoggerAdapter("mkapi.test"),
    )


def get_test_handler(
    mapper: Annotated[TestMapper, Depends(get_test_mapper)],
    service: Annotated[TestServicePort, Depends(get_test_usecase)],
) -> TestHandlerInterface:
    return TestHandler(mapper, service)


def get_authentication_use_case(
    user_persistence_port: Annotated[
        UserPersistencePort, Depends(get_user_persistence_adapter)
    ],
    token_port: Annotated[TokenPort, Depends(get_jwt_adapter)],
    password_hasher_port: Annotated[PasswordHasherPort, Depends(get_password_hasher)],
    refresh_token_persistence_port: Annotated[
        RefreshTokenPersistencePort,
        Depends(get_refresh_token_persistence_adapter),
    ],
    refresh_token_port: Annotated[RefreshTokenPort, Depends(get_refresh_token_adapter)],
) -> AuthenticationServicePort:
    settings = get_settings()
    return AuthenticationUseCase(
        user_persistence_port=user_persistence_port,
        token_port=token_port,
        password_hasher_port=password_hasher_port,
        refresh_token_persistence_port=refresh_token_persistence_port,
        refresh_token_port=refresh_token_port,
        refresh_token_expiration_seconds=settings.refresh_token_expiration_seconds,
    )


def get_login_verifier() -> ChallengeVerificationPort | None:
    settings = get_settings()
    secret = (
        settings.turnstile_secret_key.get_secret_value().strip()
        if settings.turnstile_secret_key is not None
        else ""
    )
    if not secret and not settings.turnstile_required:
        return None
    return TurnstileAdapter(
        secret=secret,
        siteverify_url=str(settings.turnstile_siteverify_url),
        hostname=settings.turnstile_hostname.strip(),
        action=TURNSTILE_LOGIN_ACTION,
    )


def get_authentication_handler(
    service: Annotated[AuthenticationServicePort, Depends(get_authentication_use_case)],
    mapper: Annotated[LoginMapper, Depends(LoginMapper)],
    verifier: Annotated[ChallengeVerificationPort | None, Depends(get_login_verifier)],
) -> AuthenticationHandlerInterface:
    return AuthenticationHandler(
        login_mapper=mapper, authentication_service=service, login_verifier=verifier
    )


def get_report_mapper() -> ReportMapper:
    return ReportMapper()


def get_report_entity_mapper(
    sample_mapper: Annotated[SampleEntityMapper, Depends(get_sample_entity_mapper)],
    test_mapper: Annotated[TestEntityMapper, Depends(get_test_entity_mapper)],
) -> ReportEntityMapper:
    return ReportEntityMapper(sample_mapper, test_mapper)


def get_report_repository(
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> ReportPostgreSQLRepository:
    return ReportPostgreSQLRepository(session)


def get_report_persistence_adapter(
    repository: Annotated[ReportPostgreSQLRepository, Depends(get_report_repository)],
    mapper: Annotated[ReportEntityMapper, Depends(get_report_entity_mapper)],
) -> ReportPersistencePort:
    return ReportPersistenceAdapter(repository, mapper)


def get_report_test_persistence_adapter(
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> ReportTestPersistencePort:
    return ReportTestPersistenceAdapter(session)


def get_action_policy(
    authorization_port: Annotated[AuthorizationPort, Depends(get_authorization_port)],
) -> ActionPolicy:
    return ActionPolicy(authorization_port)


@lru_cache
def get_report_pdf_storage() -> S3ReportPdfStorage:
    settings = get_settings()
    return S3ReportPdfStorage(
        settings.report_pdf_bucket,
        settings.report_pdf_region,
        settings.report_pdf_endpoint_url,
    )


def get_report_issue_repository(
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> ReportIssueRepository:
    return ReportIssueRepository(session)


def get_report_verification_usecase(
    issues: Annotated[ReportIssueRepository, Depends(get_report_issue_repository)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> ReportVerificationUseCase:
    verifier = None
    if settings.report_turnstile_enabled:
        secret = settings.report_verification_turnstile_secret_key
        verifier = TurnstileAdapter(
            secret=secret.get_secret_value().strip()
            if settings.report_turnstile_configured and secret is not None
            else "",
            siteverify_url=str(settings.turnstile_siteverify_url),
            hostname=settings.report_verification_turnstile_hostname.strip(),
            action=TURNSTILE_REPORT_VERIFICATION_ACTION,
        )
    return ReportVerificationUseCase(issues, verifier)


def get_report_pdf_port(
    storage: Annotated[S3ReportPdfStorage, Depends(get_report_pdf_storage)],
    issues: Annotated[ReportIssueRepository, Depends(get_report_issue_repository)],
) -> ReportPdfPort:
    settings = get_settings()
    return ReportPdfAdapter(storage, issues, str(settings.report_verification_base_url))


def get_report_usecase(
    report_pdf_port: Annotated[ReportPdfPort, Depends(get_report_pdf_port)],
    reports_persistence_port: Annotated[
        ReportPersistencePort, Depends(get_report_persistence_adapter)
    ],
    sample_persistence_port: Annotated[
        SamplePersistencePort, Depends(get_sample_persistence_adapter)
    ],
    analyte_persistence_port: Annotated[
        AnalytePersistencePort, Depends(get_analyte_persistence_adapter)
    ],
    analysis_method_persistence_port: Annotated[
        AnalysisMethodPersistencePort, Depends(get_analysis_method_persistence_adapter)
    ],
    criteria_persistence_port: Annotated[
        CriteriaPersistencePort, Depends(get_criteria_persistence_adapter)
    ],
    test_type_persistence_port: Annotated[
        TestTypePersistencePort, Depends(get_test_type_persistence_adapter)
    ],
    authorization_port: Annotated[AuthorizationPort, Depends(get_authorization_port)],
    action_policy: Annotated[ActionPolicy, Depends(get_action_policy)],
    report_test_persistence_port: Annotated[
        ReportTestPersistencePort, Depends(get_report_test_persistence_adapter)
    ],
) -> ReportServicePort:
    return ReportUseCase(
        report_persistence_port=reports_persistence_port,
        report_pdf_port=report_pdf_port,
        sample_persistence_port=sample_persistence_port,
        analyte_persistence_port=analyte_persistence_port,
        analysis_method_persistence_port=analysis_method_persistence_port,
        criteria_persistence_port=criteria_persistence_port,
        test_type_persistence_port=test_type_persistence_port,
        report_test_persistence_port=report_test_persistence_port,
        authorization_port=authorization_port,
        action_policy=action_policy,
        logger=LoggerAdapter("mkapi.report"),
    )


def get_report_handler(
    mapper: Annotated[ReportMapper, Depends(get_report_mapper)],
    service: Annotated[ReportServicePort, Depends(get_report_usecase)],
) -> ReportHandlerInterface:
    return ReportHandler(mapper, service)


def get_visit_entity_mapper() -> VisitEntityMapper:
    return VisitEntityMapper()


def get_visit_repository(
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> VisitRepository:
    return VisitRepository(session)


def get_visit_persistence_adapter(
    repository: Annotated[VisitRepository, Depends(get_visit_repository)],
    entity_mapper: Annotated[VisitEntityMapper, Depends(get_visit_entity_mapper)],
) -> VisitPersistencePort:
    return VisitPersistenceAdapter(repository, entity_mapper)


def get_visit_usecase(
    persistence: Annotated[
        VisitPersistencePort, Depends(get_visit_persistence_adapter)
    ],
) -> VisitServicePort:
    return VisitUseCase(persistence)


def get_visit_handler(
    service: Annotated[VisitServicePort, Depends(get_visit_usecase)],
) -> VisitHandlerInterface:
    return VisitHandler(VisitMapper(), service)
