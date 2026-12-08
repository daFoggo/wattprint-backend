from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Response
from wattprint_common.exceptions import errors

from ..dependencies import get_metric_service
from ..schemas.schema_metric import MetricIn, MetricOut, MetricPatch
from ..services import MetricService

router = APIRouter(
    prefix="/api/v1/metrics",
    tags=["metric-management"],
    responses=errors({400: "invalid_metric", 404: "metric_not_found", 409: "metric_exists"}),
)
ServiceDep = Annotated[MetricService, Depends(get_metric_service)]


@router.get("", response_model=list[MetricOut])
async def list_metrics(service: ServiceDep, connection_id: UUID | None = None) -> list[MetricOut]:
    return [MetricOut.model_validate(row) for row in await service.list_metrics(connection_id)]


@router.post("", response_model=MetricOut, status_code=201)
async def create_metric(body: MetricIn, service: ServiceDep) -> MetricOut:
    response = MetricOut.model_validate(await service.create_metric(body.model_dump()))
    await service.session.commit()
    return response


@router.get("/{metric_id}", response_model=MetricOut)
async def get_metric(metric_id: UUID, service: ServiceDep) -> MetricOut:
    return MetricOut.model_validate(await service.get_metric(metric_id))


@router.patch("/{metric_id}", response_model=MetricOut)
async def update_metric(metric_id: UUID, body: MetricPatch, service: ServiceDep) -> MetricOut:
    response = MetricOut.model_validate(
        await service.update_metric(metric_id, body.model_dump(exclude_unset=True))
    )
    await service.session.commit()
    return response


@router.delete("/{metric_id}", status_code=204)
async def delete_metric(metric_id: UUID, service: ServiceDep) -> Response:
    await service.delete_metric(metric_id)
    await service.session.commit()
    return Response(status_code=204)
