from ..models import TableTimeGrain
from .repo_child import ChildRepository


class TableTimeGrainRepository(ChildRepository[TableTimeGrain]):
    parent_key = "table_dictionary_id"

    model = TableTimeGrain
