from ..models import ColumnAggregation
from .repo_child import ChildRepository


class ColumnAggregationRepository(ChildRepository[ColumnAggregation]):
    parent_key = "column_dictionary_id"

    model = ColumnAggregation
