import re
from pathlib import Path

import pytest

yaml = pytest.importorskip("yaml")

CONFIG = Path(__file__).parents[2] / "envoy" / "envoy.yaml"
DOCS = "^/(docs|redoc|openapi[.]json)(/.*)?$"


def _routes():
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    hcm = cfg["static_resources"]["listeners"][0]["filter_chains"][0]["filters"][0]["typed_config"]
    return hcm["route_config"]["virtual_hosts"][0]["routes"]


def _open(route):  # no token check
    return (
        route.get("typed_per_filter_config", {})
        .get("envoy.filters.http.jwt_authn", {})
        .get("disabled")
    )


def test_only_the_named_routes_skip_the_token_check():
    open_routes = [r["match"] for r in _routes() if _open(r)]
    paths = [
        m.get("path") or m.get("safe_regex", {}).get("regex") or m["prefix"] for m in open_routes
    ]
    assert paths == [
        "/api/v1/health",
        "/api/v1/homes/provinces",
        "/api/v1/demo/homes",
        "^/api/v1/demo/homes/[^/]+/guest(/mobile)?$",
        "^/api/v1/demo/guest/(refresh|logout)$",
        "/api/v1/users/password-reset",
        DOCS,  # a 404, never forwarded (below)
        "/",  # OPTIONS preflight only (checked below)
        "/api/v1/internal",  # a 404, never forwarded
    ]
    options = next(m for m in open_routes if m.get("prefix") == "/")
    assert options["headers"][0]["string_match"]["exact"] == "OPTIONS"
    reset = next(m for m in open_routes if m.get("path") == "/api/v1/users/password-reset")
    assert reset["headers"][0]["string_match"]["exact"] == "POST"


def test_the_api_docs_are_never_served_through_the_gateway():
    """/docs, /redoc and /openapi.json map the whole API: any method gets a 404 from Envoy."""
    import re

    [route] = [r for r in _routes() if r["match"].get("safe_regex", {}).get("regex") == DOCS]
    assert route["direct_response"]["status"] == 404
    assert "headers" not in route["match"]  # every method, OPTIONS included
    for path in ("/docs", "/docs/oauth2-redirect", "/redoc", "/openapi.json"):
        assert re.match(DOCS, path)
    for path in ("/api/v1/docs", "/docsx", "/openapi.json.bak"):
        assert not re.match(DOCS, path)


def test_paths_are_normalized_before_routing():
    """//docs, /./openapi.json and %2F forms must reach the same route as the plain path."""
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    hcm = cfg["static_resources"]["listeners"][0]["filter_chains"][0]["filters"][0]["typed_config"]
    assert hcm["normalize_path"] is True
    assert hcm["merge_slashes"] is True
    assert hcm["path_with_escaped_slashes_action"] == "UNESCAPE_AND_FORWARD"


def test_the_demo_guest_routes_are_post_only_and_never_retried():
    import re

    guest = [r for r in _routes() if _open(r) and "guest" in str(r["match"])]
    for path in ("homes/2/guest", "homes/2/guest/mobile", "guest/refresh", "guest/logout"):
        [route] = [
            r for r in guest if re.match(r["match"]["safe_regex"]["regex"], f"/api/v1/demo/{path}")
        ]
        assert route["match"]["headers"][0]["string_match"]["exact"] == "POST"
        assert route["route"]["cluster"] == "account"
        assert "retry_policy" not in route["route"]  # a refresh rotates the token
        assert "x-account-id" in route["request_headers_to_remove"]


def test_the_client_ip_comes_from_envoy_with_a_per_environment_hop_count():
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    hcm = cfg["static_resources"]["listeners"][0]["filter_chains"][0]["filters"][0]["typed_config"]
    assert hcm["use_remote_address"] is True
    assert hcm["xff_num_trusted_hops"] == "__XFF_TRUSTED_HOPS__"
    added = hcm["route_config"]["virtual_hosts"][0]["request_headers_to_add"]
    ip = next(h for h in added if h["header"]["key"] == "x-client-ip")
    assert ip["header"]["value"] == "%DOWNSTREAM_REMOTE_ADDRESS_WITHOUT_PORT%"
    assert ip["append_action"] == "OVERWRITE_IF_EXISTS_OR_ADD"  # a client's own value is dropped
    compose = (CONFIG.parents[1] / "docker-compose.yml").read_text(encoding="utf-8")
    assert "XFF_TRUSTED_HOPS: ${XFF_TRUSTED_HOPS:-0}" in compose  # no proxy in front by default
    assert "s|__XFF_TRUSTED_HOPS__|$$XFF_TRUSTED_HOPS|" in compose


def test_internal_routes_never_leave_the_gateway():
    routes = _routes()
    internal = next(
        i for i, r in enumerate(routes) if r["match"].get("prefix") == "/api/v1/internal"
    )
    assert routes[internal]["direct_response"]["status"] == 404
    # it comes before every route that could forward it (prefix "/" or a copilot prefix)
    forwarding = [
        i
        for i, r in enumerate(routes)
        if "route" in r
        and r["match"].get("prefix") in ("/", "/api/v1/copilot")
        and not r["match"].get("headers", [{}])[0].get("string_match", {}).get("exact") == "OPTIONS"
    ]
    assert all(internal < i for i in forwarding)


def test_notification_routes_come_after_the_internal_404_and_before_the_defaults():
    routes = _routes()
    internal = next(
        i for i, r in enumerate(routes) if r["match"].get("prefix") == "/api/v1/internal"
    )
    mine = [i for i, r in enumerate(routes) if r.get("route", {}).get("cluster") == "notification"]
    patterns = {
        routes[i]["match"].get("path") or routes[i]["match"]["safe_regex"]["regex"] for i in mine
    }
    assert patterns == {
        "/api/v1/users/me/preferences",
        "^/api/v1/notifications(/.*)?$",
    }
    assert len(mine) == 4  # GET (retried) and plain, for preferences and notifications
    assert all(routes[i]["route"]["timeout"] == "5s" for i in mine)
    first_default = next(
        i
        for i, r in enumerate(routes)
        if "route" in r and r["match"].get("prefix") in ("/api/v1/copilot", "/") and i > internal
    )
    assert internal < min(mine) and max(mine) < first_default
    assert not any(_open(routes[i]) for i in mine)  # token and home check still apply


def test_every_notification_service_path_has_a_route():
    """Every notification path reaches the notification cluster; anything missed 404s on api."""
    import re

    from notification_service.main import app

    routes = _routes()
    rules = [
        (re.compile(r["match"]["safe_regex"]["regex"]), r["route"]["cluster"])
        for r in routes
        if "safe_regex" in r["match"] and "route" in r
    ]
    exact = {r["match"]["path"]: r["route"]["cluster"] for r in routes if "path" in r["match"]}
    paths = set(app.openapi()["paths"]) - {"/api/v1/health"}
    assert paths
    for path in paths:
        concrete = re.sub(r"\{[^}]+\}", "x", path)
        got = exact.get(concrete) or next((c for rx, c in rules if rx.match(concrete)), None)
        assert got == "notification", (path, got)


def test_streams_match_before_the_general_copilot_and_default_routes():
    routes = _routes()
    at = {r["match"].get("path") or r["match"].get("prefix"): i for i, r in enumerate(routes)}
    assert at["/api/v1/copilot/chat"] < at["/api/v1/copilot"]
    for stream in ("/api/v1/energy/stream", "/api/v1/copilot/chat"):
        assert routes[at[stream]]["route"]["timeout"] == "0s"
        assert "idle_timeout" in routes[at[stream]]["route"]
    assert routes[-1]["match"] == {"prefix": "/"} and "headers" not in routes[-1]["match"]


def test_authz_receives_the_payload_envoy_verified():
    cfg = CONFIG.read_text(encoding="utf-8")
    assert "forward_payload_header: x-jwt-payload" in cfg
    assert "allowed_headers: { patterns: [{ exact: x-jwt-payload }] }" in cfg
    assert "from_headers: [{ name: Authorization" in cfg  # not ?access_token=


def test_every_account_service_path_reaches_the_account_cluster():
    """ext_authz and the account routes go to account; a path the regex misses falls to the api."""
    import re

    from account_service.main import app

    routes = _routes()
    rules = [
        (re.compile(r["match"]["safe_regex"]["regex"]), r["route"]["cluster"])
        for r in routes
        if "safe_regex" in r["match"] and "route" in r
    ]
    exact = {r["match"]["path"]: r["route"]["cluster"] for r in routes if "path" in r["match"]}
    for path in set(app.openapi()["paths"]) - {"/api/v1/health"}:
        concrete = re.sub(r"\{[^}]+\}", "x", path)
        got = exact.get(concrete) or next((c for rx, c in rules if rx.match(concrete)), None)
        assert got == "account", (path, got)


def test_copilot_paths_reach_the_copilot_cluster_and_the_chat_stream_stays_open():
    from copilot_service.main import app

    routes = _routes()
    prefix = next(r for r in routes if r["match"].get("prefix") == "/api/v1/copilot")
    chat = next(r for r in routes if r["match"].get("path") == "/api/v1/copilot/chat")
    assert prefix["route"]["cluster"] == chat["route"]["cluster"] == "copilot"
    assert chat["route"]["timeout"] == "0s" and chat["route"]["idle_timeout"] == "150s"
    paths = set(app.openapi()["paths"]) - {"/api/v1/health"}
    assert paths and all(p.startswith("/api/v1/copilot") for p in paths), paths


def test_gateway_refusals_use_the_api_error_shape():
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    hcm = cfg["static_resources"]["listeners"][0]["filter_chains"][0]["filters"][0]["typed_config"]
    mappers = hcm["local_reply_config"]["mappers"]
    codes = {
        m["filter"]["status_code_filter"]["comparison"]["value"]["default_value"]: m[
            "body_format_override"
        ]["json_format"]
        for m in mappers
    }
    assert len(codes) == len(mappers)  # one mapper per status
    assert {status: body["code"] for status, body in codes.items()} == {
        401: "invalid_credentials",
        429: "gateway_busy",
        503: "gateway_unavailable",
        504: "gateway_timeout",
    }
    assert all(set(body) == {"code", "detail"} for body in codes.values())


def test_slow_calls_get_more_than_the_default_timeout():
    """Voice streams and a history erase outlast the 15s/30s defaults (first match wins)."""
    import re

    routes = _routes()

    def first(method, path):
        for r in routes:
            m = r["match"]
            wanted = [h["string_match"]["exact"] for h in m.get("headers", [])]
            if wanted and method not in wanted:
                continue
            if m.get("path") == path or (
                "safe_regex" in m and re.match(m["safe_regex"]["regex"], path)
            ):
                return r["route"]
            if "prefix" in m and path.startswith(m["prefix"]):
                return r["route"]

    speech = first("GET", "/api/v1/copilot/messages/x/speech")
    assert speech["cluster"] == "copilot" and speech["timeout"] == "0s" and speech["idle_timeout"]
    speak = first("POST", "/api/v1/copilot/voice/speak")
    assert speak == speech
    heard = first("POST", "/api/v1/copilot/voice/transcribe")
    assert heard["cluster"] == "copilot" and heard["timeout"] == "90s"
    erase = first("DELETE", "/api/v1/homes/current/history")
    assert erase["cluster"] == "api" and erase["timeout"] == "120s" and "retry_policy" not in erase


def test_envoy_retries_only_a_get_and_never_on_a_503_answer():
    # unavailable is a gRPC status and does nothing on HTTP; 5xx would double the service retries
    retrying = [r for r in _routes() if "retry_policy" in r.get("route", {})]
    assert retrying
    for r in retrying:
        assert r["match"]["headers"][0]["string_match"]["exact"] == "GET"
        retry_on = r["route"]["retry_policy"]["retry_on"].split(",")
        assert "unavailable" not in retry_on and "connect-failure" in retry_on


def test_an_actions_result_stream_outlives_the_copilot_timeout():
    # GET /copilot/actions/{id}/events waits up to 3 minutes (Phase 3 plan.md P7)
    path = "/api/v1/copilot/actions/0193f000-0000-7000-8000-000000000001/events"

    def methods(r):
        return {h["string_match"]["exact"] for h in r["match"].get("headers", [])}

    routes = [r for r in _routes() if methods(r) <= {"GET"}]
    first = next(
        r
        for r in routes
        if r["match"].get("path") == path
        or path.startswith(r["match"].get("prefix", "\0"))
        or re.fullmatch(r["match"].get("safe_regex", {}).get("regex", "\0"), path)
    )
    assert first["route"]["cluster"] == "copilot"
    assert first["route"]["timeout"] == "0s" and "idle_timeout" in first["route"]
