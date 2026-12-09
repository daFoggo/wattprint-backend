Bạn là worker K. Hoàn tất bộ kiểm kê ở D:\Dev_Projects\project-wattprint\docs\business (đọc _work\spec.md). 9 thư mục do worker khác viết, chưa audit.
1. Audit đối nghịch với code thật: mọi decorator FastAPI (gồm api_route /authz/{rest:path}) có dòng trong bảng; mọi page.tsx/route.ts/layout.tsx của apps/dashboard và apps/web, mọi dialog/sheet/tab trong features/ và theme Keycloak (apps/keycloak-theme) có màn hoặc được nhắc; kiểm ngẫu nhiên ít nhất 5 quy tắc nghiệp vụ mỗi thư mục. Sửa chỗ sai/thiếu trực tiếp. Ghi chú lỗi đã biết: 01 README dòng ~86 nói mobile mở được đăng ký/reset là sai (app ép kc_idp_hint=google).
2. Mở PNG từng sơ đồ, sửa lỗi nhìn thấy; luồng nghiệp vụ chính nào đáng có sơ đồ mà thiếu thì vẽ thêm, tuân thủ 100% skill diagram-design (đường dẫn trong spec), self_check.py và verify_geometry.py sạch.
3. Viết docs\business\00-tong-quan\README.md: mục lục, bản đồ route, ma trận API-màn tóm tắt, khoảng thiếu mobile xếp ưu tiên.
Chỉ ghi trong docs\business. Không sửa code, không commit.
worker_done: danh sách lỗi đã sửa theo thư mục, số liệu đối chiếu, phần chưa kiểm.
Placement: this machine (local), the user named it.
