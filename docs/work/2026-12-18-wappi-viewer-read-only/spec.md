# Wappi tells a viewer it can only read

Record: coordinator mail msg_bef0b60efdd8 (Wappi actions, Phase 2 follow-up).

Problem: a viewer (a demo guest) who asks Wappi for an alert is offered no write tool. The prompt then sent them to a page to make the change, which they cannot use either. When the model called a write tool anyway, it got "unknown tool", which could end in a vague reply.

Requirements
1. When the member is a viewer, a read-only line is added to the system prompt. It says they cannot set alerts, start or stop a plan, mark an alert or change the home, here or in the app. Wappi says so in one sentence and then that they can still read the alerts, the devices and the bill. It never sends them to a page to make the change. Owners and members never get this line.
2. A viewer whose model calls a home write tool anyway (a KINDS entry whose needs include `writable`, which the viewer was not offered) gets a refusal. The model is told `read_only` and why. The reply gets a links widget with alerts, devices and bill, in that order. Nothing is written.
3. Other non-offered tools still get "unknown tool". Tests were seen failing first.

Decision: no intent detection on the question. The links come with certainty only on the refusal path (2); when the model does not call a tool, the prompt line (1) carries the explanation. The live check covers that path. Why: the copilot has no deterministic "is this a write request" signal, and building one would mean a second classifier.

Areas of concern: links from a failed outcome now reach the reply. Only this refusal sets links on a failure. A navigate link (old client) still goes through its own path.

## Live check (2026-12-18, real LLM, copilot container, viewer headers for seeded home 2, random account id, no Keycloak user; conversations deleted, 204)

| Question | Reply | Widgets |
|---|---|---|
| "Báo tôi khi tiền điện tháng này quá 1 triệu" (actions_v1) | forecast, then "Bạn chỉ có quyền xem nên không thể đặt cảnh báo; vẫn xem được cảnh báo, thiết bị và hóa đơn." | forecast, links(bill) |
| "Tell me when power goes above 3 kW" (old client) | "Mình không thể tạo cảnh báo vì tài khoản này chỉ có quyền xem. Bạn vẫn có thể xem cảnh báo, thiết bị và hóa đơn." | none: no tool was called (see Decision) |
