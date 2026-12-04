from wattprint_common.exceptions import (
    BadRequestError,
    ConflictError,
    NotFoundError,
)


class MetricNotFoundError(NotFoundError):
    code = "metric_not_found"
    message = "Không tìm thấy metric."


class InvalidMetricError(BadRequestError, ValueError):
    code = "invalid_metric"
    message = "Metric không hợp lệ."


class MetricAlreadyExistsError(ConflictError):
    code = "metric_exists"
    message = "Tên metric đã tồn tại trên bảng này."
