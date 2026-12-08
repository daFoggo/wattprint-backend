from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, Response
from wattprint_common.exceptions import errors

from ..dependencies import get_glossary_service
from ..schemas.schema_glossary import (
    GlossaryCreate,
    GlossaryOut,
    GlossaryUpdate,
    ReviewIn,
    RevisionOut,
)
from ..services import GlossaryService

router = APIRouter(
    prefix="/api/v1/glossary",
    tags=["glossary-management"],
    responses=errors(
        {400: "glossary_invalid", 404: "glossary_not_found", 409: "glossary_conflict"}
    ),
)
ServiceDep = Annotated[GlossaryService, Depends(get_glossary_service)]


@router.get("", response_model=list[GlossaryOut])
async def list_terms(connection_id: UUID, service: ServiceDep) -> list[dict[str, Any]]:
    return await service.list_terms(connection_id)


@router.get("/discovery")
async def discover_terms(connection_id: UUID, service: ServiceDep) -> dict[str, Any]:
    return {"terms": await service.discovery(connection_id)}


@router.post("", response_model=GlossaryOut, status_code=201)
async def create_term(body: GlossaryCreate, service: ServiceDep) -> dict[str, Any]:
    result = await service.create_term(body.model_dump())
    await service.session.commit()
    return result


@router.get("/{term_id}", response_model=GlossaryOut)
async def get_term(term_id: UUID, service: ServiceDep) -> dict[str, Any]:
    return await service.get_term(term_id)


@router.get("/{term_id}/revisions", response_model=list[RevisionOut])
async def list_revisions(term_id: UUID, service: ServiceDep) -> list[dict[str, Any]]:
    return await service.list_revisions(term_id)


@router.put("/{term_id}/draft", response_model=GlossaryOut)
async def update_term(term_id: UUID, body: GlossaryUpdate, service: ServiceDep) -> dict[str, Any]:
    result = await service.update_term(term_id, body.model_dump())
    await service.session.commit()
    return result


@router.post("/{term_id}/approve", response_model=GlossaryOut)
async def approve_term(term_id: UUID, body: ReviewIn, service: ServiceDep) -> dict[str, Any]:
    result = await service.approve(term_id, body.expected_revision)
    await service.session.commit()
    return result


@router.post("/{term_id}/revoke", response_model=GlossaryOut)
async def revoke_term(term_id: UUID, body: ReviewIn, service: ServiceDep) -> dict[str, Any]:
    result = await service.revoke(term_id, body.expected_revision)
    await service.session.commit()
    return result


@router.delete("/{term_id}", status_code=204)
async def delete_term(term_id: UUID, service: ServiceDep) -> Response:
    await service.delete_term(term_id)
    await service.session.commit()
    return Response(status_code=204)
