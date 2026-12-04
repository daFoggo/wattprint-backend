from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Response

from ..dependencies import get_metric_service
from ..schemas.schema_metric import MetricIn, MetricOut, MetricPatch
from ..services import MetricService

router = APIRouter(prefix="/api/v1/metrics", tags=["metric-management"])
ServiceDep = Annotated[MetricService, Depends(get_metric_service)]


@router.get("", response_model=list[MetricOut])
def list_metrics(
    service: ServiceDep, connection_id: UUID | None = None
) -> list[MetricOut]:
    return [
        MetricOut.model_validate(row) for row in service.list_metrics(connection_id)
    ]


@router.post("", response_model=MetricOut, status_code=201)
def create_metric(body: MetricIn, service: ServiceDep) -> MetricOut:
    response = MetricOut.model_validate(service.create_metric(body.model_dump()))
    service.session.commit()
    return response


@router.get("/{metric_id}", response_model=MetricOut)
def get_metric(metric_id: UUID, service: ServiceDep) -> MetricOut:
    return MetricOut.model_validate(service.get_metric(metric_id))


@router.patch("/{metric_id}", response_model=MetricOut)
def update_metric(metric_id: UUID, body: MetricPatch, service: ServiceDep) -> MetricOut:
    response = MetricOut.model_validate(
        service.update_metric(metric_id, body.model_dump(exclude_unset=True))
    )
    service.session.commit()
    return response


@router.delete("/{metric_id}", status_code=204)
def delete_metric(metric_id: UUID, service: ServiceDep) -> Response:
    service.delete_metric(metric_id)
    service.session.commit()
    return Response(status_code=204)
