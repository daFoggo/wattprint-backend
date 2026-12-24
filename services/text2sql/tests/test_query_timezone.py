from datetime import UTC, datetime

from text2sql_service.modules.text2sql.repositories.source_query_repository import local_row
from text2sql_service.modules.text2sql.services.agent_tools import json_cell


def test_query_times_are_in_the_local_zone_the_question_uses():
    """asyncpg hands timestamptz back in UTC: a day starting 00:00 in Vietnam read as the day
    before, and the agent kept re-checking hours that did not match its own filter."""
    naive = datetime(2026, 12, 24, 19)
    day, same, number = local_row((datetime(2026, 12, 23, 17, tzinfo=UTC), naive, 5))
    assert json_cell(day) == "2026-12-24T00:00:00+07:00"
    assert (same, number) == (naive, 5)


def test_times_inside_an_array_move_too_and_a_far_sentinel_stays():
    far = datetime(9999, 12, 31, 23, 59, tzinfo=UTC)
    times, end = local_row(([datetime(2026, 12, 23, 17, tzinfo=UTC), None], far))
    assert json_cell(times) == ["2026-12-24T00:00:00+07:00", None]
    assert end == far
