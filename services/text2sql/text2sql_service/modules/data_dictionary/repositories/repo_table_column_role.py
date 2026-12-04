from ..models import TableColumnRole
from .repo_child import ChildRepository


class TableColumnRoleRepository(ChildRepository[TableColumnRole]):
    parent_key = "table_dictionary_id"

    model = TableColumnRole
