"""What other parts of the service may import from data_dictionary."""

from text2sql_service.modules.data_dictionary.models import (
    ColumnDictionary,
    ColumnSynonym,
    TableDictionary,
)
from text2sql_service.modules.data_dictionary.repositories import (
    ColumnDictionaryRepository,
    TableDictionaryRepository,
)
from text2sql_service.modules.data_dictionary.routes.router_data_dictionary import (
    router,
)

__all__ = [
    "ColumnDictionary",
    "ColumnDictionaryRepository",
    "ColumnSynonym",
    "TableDictionary",
    "TableDictionaryRepository",
    "router",
]
