"""Copilot rebuilds energy's widgets from JSON: the two copies of the schema must stay equal."""

from pydantic import TypeAdapter

from app.modules.tools.schemas import schema_widget as energy_side
from copilot_service.schemas import schema_widget as copilot_side


def test_widget_schemas_match():
    assert (
        TypeAdapter(energy_side.Widget).json_schema()
        == TypeAdapter(copilot_side.Widget).json_schema()
    )
