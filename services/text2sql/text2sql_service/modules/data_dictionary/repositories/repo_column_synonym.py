from ..models import ColumnSynonym
from .repo_child import ChildRepository


class ColumnSynonymRepository(ChildRepository[ColumnSynonym]):
    parent_key = "column_dictionary_id"

    model = ColumnSynonym
