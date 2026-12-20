# Postman theo service

Bốn bộ (account, energy, copilot, notification), mỗi bộ tự tạo một khách demo ở đầu và đăng xuất ở cuối; khách tự bị xóa sau 24 giờ. Đi qua gateway (`http://localhost:21093`).

Compose bật `CONSENT_ENFORCED` mặc định; chỉ cần stack đã seed nhà demo.

```sh
docker compose up -d --wait api account copilot
for s in account energy copilot notification; do
  npx newman run $s.postman_collection.json -e local.postman_environment.json \
    --env-var demoSecret="$WATTPRINT_WEB_CLIENT_SECRET"
done
```

Kết quả lần chạy gần nhất: `../newman-run.txt`.
