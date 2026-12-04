from ..models import IndicatorAggregation
from .repo_child import ChildRepository


class IndicatorAggregationRepository(ChildRepository[IndicatorAggregation]):
    parent_key = "table_dictionary_id"

    model = IndicatorAggregation
