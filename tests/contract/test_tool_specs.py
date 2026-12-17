"""Copilot shows the model a copy of energy's tool specs (energy_tool_specs.json): it must equal
energy's registry, or the model would call tools that do not exist or miss new ones."""

from app.modules.tools.api import TOOLS, WRITES
from app.modules.tools.services import tools as energy_tools
from copilot_service.services import actions
from copilot_service.services import tools as copilot_tools
from copilot_service.services.toolkit import ENERGY_SPECS
from copilot_service.services.toolkit import WRITES as COPILOT_WRITES


def test_the_specs_copy_equals_energys_registry():
    assert ENERGY_SPECS == [spec for _, spec in TOOLS.values()]


def test_copilot_offers_the_energy_names_plus_its_two_own():
    names = [s["function"]["name"] for s in copilot_tools.SPECS]
    assert names == [*TOOLS, "query_data", "search_documents"]


def test_the_write_tools_agree():
    assert COPILOT_WRITES == WRITES


def test_copilot_reads_energys_not_there_answers():
    # copilot maps these texts to not_found and treats an undo of a plan already gone as done
    assert actions.NO_PLAN == energy_tools.NO_PLAN and actions.NO_ALERT == energy_tools.NO_ALERT
    assert actions.GONE == "unknown watch_id; call list_watches"
