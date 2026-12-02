import inspect
import json
import logging
import math
import time
from decimal import Decimal
from typing import Any

import httpx
from sqlalchemy import text
from wattprint_common import outbound

from app.config import settings
from app.modules.tools.api import (
    MAX_ROWS_TO_LLM,
    ChartSeries,
    ChartWidget,
    Ctx,
    Outcome,
    Tool,
    fn_spec,
    vi,
)
from app.modules.tools.api import (
    TOOLS as ENERGY_TOOLS,
)

from . import documents, tool_client

log = logging.getLogger("copilot.tools")

T2S_STREAM = "/api/v1/text2sql/chat/stream"
# text2sql's agent tools, as the steps of query_data the user sees while it runs.
T2S_STEPS = {
    "get_metric": ("Đọc định nghĩa chỉ số", "Read a metric's definition"),
    "get_table": ("Xem mô tả bảng", "Read a table's description"),
    "get_expert_rule": ("Đọc quy tắc", "Read a rule"),
    "get_column_values": ("Tra giá trị cột", "Look up column values"),
    "query_metric": ("Tính chỉ số", "Compute a metric"),
    "run_sql": ("Chạy truy vấn", "Run a query"),
    "make_chart": ("Dựng biểu đồ", "Build a chart"),
    "ask_user": ("Cần hỏi lại", "Needs to ask back"),
}


# text2sql chart types the web draws, by the shape it draws them as; any other → a table.
CHART_TYPES = {
    "line": "line",
    "area": "area",
    "area_stacked": "area",
    "area_stacked_100": "area",
    "bar": "bar",
    "bar_grouped": "bar",
    "bar_horizontal": "bar",
    "lollipop": "bar",
    "pie": "donut",
    "donut": "donut",
    "kpi": "kpi",
}
MAX_CHART_ROWS = 200


def _data_step(steps: list[dict[str, Any]]) -> dict[str, Any]:
    """The last query that ran cleanly: the data behind the answer."""
    return next((st for st in reversed(steps) if st.get("sql") and not st.get("error")), {})


def _num(v: Any) -> float | None:
    if isinstance(v, bool) or not isinstance(v, int | float | Decimal):
        return None
    return float(v) if math.isfinite(v) else None


def _cell(v: Any) -> str | float | None:
    """A table cell: arrays and JSON as text, NaN and infinities (not JSON) as null."""
    if isinstance(v, bool):  # before the number check: a bool is an int in Python
        return str(v).lower()
    if isinstance(v, list | dict):
        return json.dumps(v, ensure_ascii=False)
    if isinstance(v, float) and not math.isfinite(v):
        return None
    return v


def _drawn_as(spec: dict[str, Any] | None, display: str | None) -> str:
    """The chart type the rows can be drawn as without reshaping them (text2sql's prepare step)."""
    if not spec or display == "none":
        return "table"
    enc = spec.get("encoding") or {}
    measures = enc.get("y") or []
    if (
        spec.get("transform")
        or enc.get("series")
        or not enc.get("x")
        or not measures
        or any(m.get("aggregate", "auto") not in ("auto", "none") for m in measures)
    ):
        return "table"
    return CHART_TYPES.get(spec.get("type"), "table")


def chart_widget(
    steps: list[dict[str, Any]], data: dict[str, Any] | None = None
) -> ChartWidget | None:
    """text2sql's result as a chart widget: its own chart, or the agent's later chart of the same
    result; a table when the rows cannot be drawn as they are."""
    data = _data_step(steps) if data is None else data
    rows = data.get("rows") or []
    if not rows:
        return None
    columns = list(data.get("columns") or [])
    rows = [
        [_cell(r[i] if i < len(r) else None) for i in range(len(columns))]
        for r in rows[:MAX_CHART_ROWS]
    ]
    spec = next(
        (
            st["chart"]
            for st in reversed(steps)
            if st.get("tool") == "make_chart"
            and st.get("chart")
            and st.get("result_id") == data.get("result_id")
        ),
        data.get("chart"),
    )
    table = ChartWidget(type="table", title=None, labels=[], series=[], columns=columns, rows=rows)
    drawn = _drawn_as(spec, data.get("display"))
    if drawn == "table":
        return table.model_copy(update={"title": (spec or {}).get("title")})
    enc = spec["encoding"]
    fields = [enc["x"].get("field"), *(m.get("field") for m in enc["y"])]
    if any(f not in columns for f in fields):
        return table
    x = columns.index(fields[0])
    labels = ["" if r[x] is None else str(r[x]) for r in rows]
    if len(set(labels)) < len(labels):  # repeated x: drawing would need text2sql's aggregation
        return table
    return table.model_copy(
        update={
            "type": drawn,
            "title": spec.get("title"),
            "labels": labels,
            "series": [
                ChartSeries(
                    label=m.get("label") or m["field"],
                    unit=(m.get("format") or {}).get("unit"),
                    values=[_num(r[columns.index(m["field"])]) for r in rows],
                )
                for m in enc["y"]
            ],
        }
    )


async def query_data(ctx: Ctx, question: str) -> Outcome:
    """Free-form data question through text2sql, limited to this home by a 5-minute scope token."""
    if not settings.text2sql_connection_id:
        return Outcome({"error": "free-form data questions are not configured"}, "text2sql")
    # 4.3: replaced by energy /internal/tools/query_data/scope (insight owns the table)
    token = (
        await ctx.session.execute(
            text(
                "INSERT INTO public.tb_scope_token (home_id, detail) "
                "VALUES (:h, :d) RETURNING token"
            ),
            {"h": ctx.home_id, "d": ctx.detail},
        )
    ).scalar_one()
    await ctx.session.commit()  # text2sql reads it from its own connection
    headers = (
        {"X-Service-Key": settings.text2sql_service_key} if settings.text2sql_service_key else {}
    )
    body = {
        "connection_id": settings.text2sql_connection_id,
        "question": question[:2000],
        "scope_token": str(token),
    }
    status, answer, steps = "error", "", []
    await outbound.record("openrouter", "wappi", ["question", "home numbers"], ctx.detail)
    try:
        async with (
            outbound.client("text2sql", timeout=120) as client,
            client.stream("POST", T2S_STREAM, json=body, headers=headers) as res,
        ):
            if res.status_code != 200:
                await res.aread()
                return Outcome({"error": f"text2sql answered {res.status_code}"}, "text2sql")
            event = None
            async for line in res.aiter_lines():
                if line.startswith("event: "):
                    event = line[7:]
                    continue
                if not line.startswith("data: "):
                    continue
                d = json.loads(line[6:])
                if event == "tool_started":
                    tool = d.get("tool")
                    label_vi, label_en = T2S_STEPS.get(tool, (tool, tool))
                    ctx.report(vi(ctx, label_vi, label_en), d.get("subject") or "")
                elif event == "tool":
                    steps.append(d)
                elif event == "done":
                    status, answer = d.get("status", "error"), d.get("answer") or ""
    except httpx.HTTPError:
        return Outcome({"error": "text2sql is unreachable"}, "text2sql")
    last = _data_step(steps)
    chart = chart_widget(steps, last)
    sql, columns, rows = last.get("sql"), last.get("columns", []), last.get("rows", [])
    return Outcome(
        data={
            "status": status,
            "columns": columns,
            "rows": rows[:MAX_ROWS_TO_LLM],
            "row_count": last.get("row_count", len(rows)),
            "summary": answer,
            **(
                {}
                if ctx.detail == "hourly"
                else {
                    "detail_note": "the owner set Wappi to daily detail: no hourly or finer data "
                    "was readable; say so if the question needs hours (Settings > Privacy)"
                }
            ),
        },
        detail=vi(ctx, "Truy vấn chỉ đọc dữ liệu nhà bạn", "Read-only query of your home's data"),
        tier="estimated",
        sources=["meter"],
        widgets=[chart] if chart else [],
        sql=sql,
    )


# A stored document's entry in the reply's sources, by key; the key travels in Outcome.sources.
DOC_SOURCES: dict[str, tuple[dict[str, str], str]] = {}
DOC_URL_FALLBACK = (
    "https://vanban.chinhphu.vn"  # the official legal portal, for a document with no page
)


async def search_documents(ctx: Ctx, question: str) -> Outcome:
    """Stored tariff decisions and laws: the passages that answer it, newest tariff first."""
    found = await documents.search(ctx.session, question[:500])
    if not found:
        return Outcome(
            {"passages": [], "note": "no stored document covers this: say you do not have it"},
            vi(ctx, "Không có văn bản phù hợp", "No matching document"),
            tier="inferred",
        )
    keys = []
    for p in found:
        key = f"doc:{p.doc_id}"
        DOC_SOURCES[key] = ({"vi": p.title, "en": p.title}, p.url or DOC_URL_FALLBACK)
        keys.append(key)
    return Outcome(
        data={
            "passages": [{"document": p.title, "version": p.version, "text": p.text} for p in found]
        },
        detail=vi(ctx, "Văn bản pháp luật đã lưu", "Stored legal documents"),
        tier="document",
        sources=list(dict.fromkeys(keys)),
    )


# The two tools that stay in copilot; the other 15 run in energy.
LOCAL: dict[str, tuple[Tool, dict]] = {
    "query_data": (
        query_data,
        fn_spec(
            "query_data",
            "Any other question about this home's own data that the other tools do not answer: "
            "a specific day (or hour, if the home allows hourly detail), peaks, trends. It sees "
            "no minute data and no single device runs. Answered by a read-only SQL query; ask "
            "one precise question.",
            {"question": {"type": "string", "maxLength": 500}},
            ["question"],
        ),
    ),
    "search_documents": (
        search_documents,
        fn_spec(
            "search_documents",
            "Text of the stored Vietnamese electricity tariff decisions, VAT rules and "
            "personal-data or AI laws. Use for which decision or law says what, since when, at "
            "what rate. Quote only what it returns; if it returns nothing you do not have it.",
            {"question": {"type": "string", "maxLength": 500}},
            ["question"],
        ),
    ),
}
# To-do 4.2a: the energy tools' schemas for the model, copied or served; only specs are read here.
SPECS = [spec for _, spec in ENERGY_TOOLS.values()] + [spec for _, spec in LOCAL.values()]


async def run_tool(
    ctx: Ctx, name: str, args: dict[str, Any], key: str | None = None
) -> tuple[Outcome, bool, int]:
    """(outcome, ok, ms): local for query_data and search_documents, else energy over HTTP."""
    if name not in LOCAL:
        return await tool_client.call(ctx, name, args, key)
    started = time.monotonic()
    try:
        inspect.signature(LOCAL[name][0]).bind(ctx, **args)
    except TypeError as e:  # the model sent arguments that do not exist
        return Outcome({"error": f"invalid call: {e}"}, name), False, 0
    try:
        outcome = await LOCAL[name][0](ctx, **args)
    except Exception:
        log.exception("copilot tool %s failed", name)
        await ctx.session.rollback()
        outcome = Outcome({"error": "this tool failed; answer without it"}, name)
    ok = not (isinstance(outcome.data, dict) and "error" in outcome.data)
    return outcome, ok, int((time.monotonic() - started) * 1000)
