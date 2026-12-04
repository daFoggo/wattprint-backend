from text2sql_service.common.base_exceptions import (
    ConflictError,
    NotFoundError,
    ValidationError,
)


class MetricNotFoundError(NotFoundError):
    code = "metric_not_found"
    message = "Không tìm thấy metric."


class InvalidMetricError(ValidationError):
    code = "invalid_metric"
    message = "Metric không hợp lệ."


class MetricAlreadyExistsError(ConflictError):
    code = "metric_exists"
    message = "Tên metric đã tồn tại trên bảng này."
