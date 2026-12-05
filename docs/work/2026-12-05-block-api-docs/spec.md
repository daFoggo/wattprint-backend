# Block API docs at the gateway

Intent: the user never wants /docs, /redoc or /openapi.json served through Envoy.
Spec: Envoy answers 404 (direct_response, any method, no token check) for ^/(docs|redoc|openapi[.]json)(/.*)?$.
Test: tests/contract/test_envoy_config.py (open-route list, 404 + regex test).
Base: 5983182 (tree also holds the uncommitted domain-config edits).
