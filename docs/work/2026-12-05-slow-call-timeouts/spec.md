# Spec
- R1: Envoy không cắt stream speech (timeout 0s, idle 60s); transcribe được 90s.
- R2: `DELETE /api/v1/homes/current/history` được 120s, không retry.
- R3: ext_authz cho `/copilot/*` trả trong hạn 2s của Envoy: core chậm thì mức "daily" (mức ít chi tiết nhất).
Areas of concern: route mới có giữ jwt_authn và ext_authz không; huỷ lời gọi giữa chừng có làm hỏng breaker/bulkhead của ServiceClient không.
