from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response
from wattprint_common.exceptions import errors

from ..dependencies import get_connection_service
from ..schemas.schema_database_connection import (
    ConnectionCreateIn,
    ConnectionOut,
    ConnectionPatchIn,
    ConnectionTestIn,
    ConnectionTestOut,
    DialectOut,
)
from ..services import ConnectionService

router = APIRouter(
    prefix="/api/v1",
    tags=["database-connections"],
    responses=errors(
        {
            404: "database_connection_not_found",
            409: "database_connection_exists, database_connection_inactive",
        }
    ),
)
SOURCE_DOWN = errors({503: "source_database_unavailable"})
ConnectionServiceDep = Annotated[ConnectionService, Depends(get_connection_service)]


@router.get("/database-connections", response_model=list[ConnectionOut])
async def list_connections(
    service: ConnectionServiceDep,
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 100,
) -> list[ConnectionOut]:
    return [
        ConnectionOut.model_validate(item)
        for item in await service.list_connections(offset=offset, limit=limit)
    ]


@router.get("/database-connections/dialects", response_model=list[DialectOut])
async def list_dialects() -> list[DialectOut]:
    return [DialectOut(dialect="postgresql", driver="psycopg", label="PostgreSQL")]


@router.post("/database-connections/test", response_model=ConnectionTestOut, responses=SOURCE_DOWN)
async def test_connection(
    body: ConnectionTestIn, service: ConnectionServiceDep
) -> ConnectionTestOut:
    await service.test_connection(body.uri)
    return ConnectionTestOut(ok=True, message="Kết nối thành công.")


@router.post(
    "/database-connections", response_model=ConnectionOut, status_code=201, responses=SOURCE_DOWN
)
async def create_connection(
    body: ConnectionCreateIn, service: ConnectionServiceDep
) -> ConnectionOut:
    result = await service.register(
        name=body.name,
        uri=body.uri,
        schema_includes=body.schema_includes,
        schema_excludes=body.schema_excludes,
        table_includes=body.table_includes,
        table_excludes=body.table_excludes,
    )
    response = ConnectionOut.model_validate(result)
    await service.session.commit()
    return response


@router.get("/database-connections/{connection_id}", response_model=ConnectionOut)
async def get_connection(connection_id: UUID, service: ConnectionServiceDep) -> ConnectionOut:
    return ConnectionOut.model_validate(await service.get_connection(connection_id))


@router.patch(
    "/database-connections/{connection_id}", response_model=ConnectionOut, responses=SOURCE_DOWN
)
async def update_connection(
    connection_id: UUID, body: ConnectionPatchIn, service: ConnectionServiceDep
) -> ConnectionOut:
    result = await service.update(connection_id, body.model_dump(exclude_unset=True))
    response = ConnectionOut.model_validate(result)
    await service.session.commit()
    return response


@router.delete("/database-connections/{connection_id}", status_code=204)
async def delete_connection(connection_id: UUID, service: ConnectionServiceDep) -> Response:
    await service.delete(connection_id)
    await service.session.commit()
    return Response(status_code=204)
