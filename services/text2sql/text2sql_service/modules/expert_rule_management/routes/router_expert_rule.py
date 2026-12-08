from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, Response
from wattprint_common.exceptions import errors

from ..dependencies import get_expert_rule_service
from ..schemas.schema_expert_rule import (
    DiscoveryRule,
    ReviewIn,
    RevisionOut,
    RuleCreate,
    RuleOut,
    RuleUpdate,
)
from ..services import ExpertRuleService

router = APIRouter(
    prefix="/api/v1/expert-rules",
    tags=["expert-rule-management"],
    responses=errors(
        {400: "expert_rule_invalid", 404: "expert_rule_not_found", 409: "expert_rule_conflict"}
    ),
)
ServiceDep = Annotated[ExpertRuleService, Depends(get_expert_rule_service)]


@router.get("", response_model=list[RuleOut])
async def list_rules(connection_id: UUID, service: ServiceDep) -> list[dict[str, Any]]:
    return await service.list_rules(connection_id)


@router.get("/options")
async def rule_options(connection_id: UUID, service: ServiceDep) -> dict[str, Any]:
    return {"tables": await service.options(connection_id)}


@router.get("/discovery", response_model=dict[str, list[DiscoveryRule]])
async def discover_rules(connection_id: UUID, service: ServiceDep) -> dict[str, Any]:
    return {"rules": await service.discovery(connection_id)}


@router.post("", response_model=RuleOut, status_code=201)
async def create_rule(body: RuleCreate, service: ServiceDep) -> dict[str, Any]:
    result = await service.create_rule(body.model_dump())
    await service.session.commit()
    return result


@router.get("/{rule_id}", response_model=RuleOut)
async def get_rule(rule_id: UUID, service: ServiceDep) -> dict[str, Any]:
    return await service.get_rule(rule_id)


@router.get("/{rule_id}/revisions", response_model=list[RevisionOut])
async def list_revisions(rule_id: UUID, service: ServiceDep) -> list[dict[str, Any]]:
    return await service.list_revisions(rule_id)


@router.put("/{rule_id}/draft", response_model=RuleOut)
async def update_rule(rule_id: UUID, body: RuleUpdate, service: ServiceDep) -> dict[str, Any]:
    result = await service.update_rule(rule_id, body.model_dump())
    await service.session.commit()
    return result


@router.post("/{rule_id}/approve", response_model=RuleOut)
async def approve_rule(rule_id: UUID, body: ReviewIn, service: ServiceDep) -> dict[str, Any]:
    result = await service.approve(rule_id, body.expected_revision)
    await service.session.commit()
    return result


@router.post("/{rule_id}/revoke", response_model=RuleOut)
async def revoke_rule(rule_id: UUID, body: ReviewIn, service: ServiceDep) -> dict[str, Any]:
    result = await service.revoke(rule_id, body.expected_revision)
    await service.session.commit()
    return result


@router.delete("/{rule_id}", status_code=204)
async def delete_rule(rule_id: UUID, service: ServiceDep) -> Response:
    await service.delete_rule(rule_id)
    await service.session.commit()
    return Response(status_code=204)
