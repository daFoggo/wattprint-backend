# Postman theo service

Bốn bộ (account, energy, copilot, notification), mỗi bộ tự tạo một khách demo ở đầu và xóa ở cuối. Đi qua gateway (`http://localhost:11093`).

Cần stack chạy với `CONSENT_ENFORCED=true` (nếu không, ca `consent_required` và `no_email_consent` đỏ) và đã seed nhà demo.

```sh
CONSENT_ENFORCED=true docker compose up -d --wait api account copilot
for s in account energy copilot notification; do
  npx newman run $s.postman_collection.json -e local.postman_environment.json \
    --env-var demoSecret="$WATTPRINT_WEB_CLIENT_SECRET"
done
```

Kết quả lần chạy gần nhất: `../newman-run.txt`.
