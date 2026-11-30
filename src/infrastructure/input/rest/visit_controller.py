from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException

from application.dto.request.visit_request_dto import VisitRequestDto
from application.dto.response.visit_response_dto import (
    VisitOptionResponseDto,
    VisitResponseDto,
)
from application.handler.visit_handler_interface import VisitHandlerInterface
from domain.exception.visit_exception import VisitCancelledError, VisitNotFoundError
from domain.model.authorization_action import AuthorizationAction
from domain.util.constants import ResourceType
from infrastructure.configuration.dependencies import get_visit_handler
from infrastructure.input.rest.security.authorization import require_permission
from infrastructure.input.rest.security.resource_actions import (
    register_collection_actions,
)

router = APIRouter(prefix="/visits", tags=["Visits"])
register_collection_actions(router, ResourceType.VISIT)


VisitHandlerDependency = Annotated[VisitHandlerInterface, Depends(get_visit_handler)]


@router.get(
    "",
    dependencies=[
        Depends(require_permission(AuthorizationAction.READ, ResourceType.VISIT))
    ],
)
async def list_visits(handler: VisitHandlerDependency) -> list[VisitResponseDto]:
    return await handler.list_visits()


@router.get(
    "/collectors",
    dependencies=[
        Depends(require_permission(AuthorizationAction.CREATE, ResourceType.VISIT))
    ],
)
async def list_collectors(
    handler: VisitHandlerDependency,
) -> list[VisitOptionResponseDto]:
    return await handler.list_collectors()


@router.get(
    "/clients",
    dependencies=[
        Depends(require_permission(AuthorizationAction.CREATE, ResourceType.VISIT))
    ],
)
async def list_clients(handler: VisitHandlerDependency) -> list[VisitOptionResponseDto]:
    return await handler.list_clients()


@router.get(
    "/{visit_id}",
    dependencies=[
        Depends(require_permission(AuthorizationAction.READ, ResourceType.VISIT))
    ],
)
async def get_visit(
    visit_id: UUID, handler: VisitHandlerDependency
) -> VisitResponseDto:
    try:
        return await handler.get_visit(visit_id)
    except VisitNotFoundError as exc:
        raise HTTPException(404, str(exc)) from exc


@router.post(
    "",
    status_code=201,
    dependencies=[
        Depends(require_permission(AuthorizationAction.CREATE, ResourceType.VISIT))
    ],
)
async def create_visit(
    request: VisitRequestDto, handler: VisitHandlerDependency
) -> VisitResponseDto:
    return await handler.create_visit(request)


@router.put(
    "/{visit_id}",
    dependencies=[
        Depends(require_permission(AuthorizationAction.UPDATE, ResourceType.VISIT))
    ],
)
async def update_visit(
    visit_id: UUID, request: VisitRequestDto, handler: VisitHandlerDependency
) -> VisitResponseDto:
    try:
        return await handler.reschedule_visit(visit_id, request)
    except VisitNotFoundError as exc:
        raise HTTPException(404, str(exc)) from exc
    except VisitCancelledError as exc:
        raise HTTPException(409, str(exc)) from exc


@router.delete(
    "/{visit_id}",
    dependencies=[
        Depends(require_permission(AuthorizationAction.DELETE, ResourceType.VISIT))
    ],
)
async def cancel_visit(
    visit_id: UUID, handler: VisitHandlerDependency
) -> VisitResponseDto:
    try:
        return await handler.cancel_visit(visit_id)
    except VisitNotFoundError as exc:
        raise HTTPException(404, str(exc)) from exc
