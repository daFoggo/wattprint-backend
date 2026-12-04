"""What other parts of the service may import from database_connection."""

from text2sql_service.modules.database_connection.models import (
    DatabaseColumn,
    DatabaseConnection,
    DatabaseSchema,
    DatabaseTable,
)
from text2sql_service.modules.database_connection.repositories import (
    DatabaseColumnRepository,
    DatabaseConnectionRepository,
    DatabaseSchemaRepository,
    DatabaseTableRepository,
)
from text2sql_service.modules.database_connection.routes.router_database_connection import (
    router as connection_router,
)
from text2sql_service.modules.database_connection.routes.router_database_metadata import (
    router as metadata_router,
)
from text2sql_service.modules.database_connection.services.connection_service import (
    ConnectionService,
)
from text2sql_service.modules.database_connection.services.metadata_scope import (
    MetadataScope,
)
from text2sql_service.modules.database_connection.services.metadata_service import (
    MetadataService,
)

__all__ = [
    "ConnectionService",
    "DatabaseColumn",
    "DatabaseColumnRepository",
    "DatabaseConnection",
    "DatabaseConnectionRepository",
    "DatabaseSchema",
    "DatabaseSchemaRepository",
    "DatabaseTable",
    "DatabaseTableRepository",
    "MetadataScope",
    "MetadataService",
    "connection_router",
    "metadata_router",
]
