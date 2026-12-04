from collections.abc import Sequence

from alembic import op

revision: str = "f1b6d82a4c93"
down_revision: str | Sequence[str] | None = "e5a1c3d97b46"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# Mô tả cho 12 view của copilot_ro: đồng bộ metadata đọc COMMENT của PostgreSQL vào từ điển dữ liệu.
SERIES_COLUMNS = {
    "bucket": "Đầu khoảng thời gian (giờ hoặc ngày, múi giờ Việt Nam).",
    "series_id": "Chuỗi đo; nối với series.series_id để biết là công tơ tổng hay thiết bị.",
    "device_id": "Thiết bị của chuỗi; rỗng với công tơ tổng.",
    "kind": "main là công tơ tổng của cả nhà; device là ước tính của một thiết bị.",
    "avg_w": "Công suất trung bình trong khoảng, W.",
    "min_w": "Công suất nhỏ nhất, W.",
    "max_w": "Công suất lớn nhất, W.",
    "last_w": "Công suất mẫu cuối khoảng, W (rỗng ở mức xem theo ngày).",
    "n": "Số mẫu đo trong khoảng.",
    "energy_wh": "Điện năng trong khoảng, Wh (chia 1000 ra kWh). Tổng cả nhà lấy từ kind = 'main'.",
    "covered_minutes": "Số phút có dữ liệu; phút thiếu tính 0 Wh.",
}
VIEWS = {
    "home": (
        "Thông tin ngôi nhà đang hỏi: tỉnh, loại nhà, diện tích, biểu giá và ngày chốt kỳ.",
        {
            "billing_cycle_day": "Ngày chốt hóa đơn mỗi tháng.",
            "tariff_plan_code": "Mã biểu giá điện áp dụng.",
        },
    ),
    "device": (
        "Thiết bị của nhà (do NILM tách từ công tơ tổng); thiết bị đã gộp hoặc xóa có merged_into_id, deleted_at.",
        {"device_type_code": "Loại thiết bị (máy lạnh, tủ lạnh...).", "origin": "Cách thiết bị được tạo."},
    ),
    "series": (
        "Danh mục chuỗi đo của nhà: kind main là công tơ tổng, device là ước tính một thiết bị.",
        {"kind": "main | device.", "metric": "Đại lượng đo.", "unit": "Đơn vị."},
    ),
    "reading_1h": ("Số đo công tơ tổng theo giờ (chỉ khi nhà đặt xem theo giờ).", SERIES_COLUMNS),
    "reading_1d": ("Số đo công tơ tổng theo ngày; đây là nguồn điện năng cả nhà.", SERIES_COLUMNS),
    "device_estimate_1h": ("Ước tính điện từng thiết bị theo giờ (chỉ khi xem theo giờ).", SERIES_COLUMNS),
    "device_estimate_1d": ("Ước tính điện từng thiết bị theo ngày.", SERIES_COLUMNS),
    "bill": (
        "Hóa đơn tiền điện mỗi kỳ của nhà.",
        {
            "kwh_total": "Tổng kWh trong kỳ.",
            "amount_total": "Tiền phải trả sau VAT, VND.",
            "coverage": "Tỉ lệ phút có dữ liệu; dưới 0,95 là hóa đơn chưa đủ.",
            "status": "open | partial | closed.",
        },
    ),
    "bill_item": (
        "Các dòng của hóa đơn: phần điện và tiền của từng thiết bị.",
        {"share": "Tỉ lệ trên tổng kWh của kỳ.", "label": "Tên dòng."},
    ),
    "alert": (
        "Cảnh báo của nhà; mức xem theo ngày chỉ có ngày, không có giờ.",
        {"kind": "Loại cảnh báo.", "severity": "Mức độ.", "status": "open | acknowledged | resolved."},
    ),
    "suggestion": (
        "Gợi ý tiết kiệm điện kèm số kWh và tiền dự kiến.",
        {"status": "proposed | shown | accepted | dismissed | done."},
    ),
    "forecast_snapshot": (
        "Dự báo điện và tiền cuối kỳ tại từng lần tính.",
        {"horizon_date": "Ngày cuối kỳ được dự báo.", "tier_cross_date": "Ngày dự kiến qua bậc giá cao hơn."},
    ),
}


def _quote(text: str) -> str:
    return "'" + text.replace("'", "''") + "'"


def upgrade() -> None:
    for view, (about, columns) in VIEWS.items():
        op.execute(f"COMMENT ON VIEW copilot_ro.{view} IS {_quote(about)}")
        for column, meaning in columns.items():
            op.execute(f"COMMENT ON COLUMN copilot_ro.{view}.{column} IS {_quote(meaning)}")


def downgrade() -> None:
    for view, (_, columns) in VIEWS.items():
        op.execute(f"COMMENT ON VIEW copilot_ro.{view} IS NULL")
        for column in columns:
            op.execute(f"COMMENT ON COLUMN copilot_ro.{view}.{column} IS NULL")
