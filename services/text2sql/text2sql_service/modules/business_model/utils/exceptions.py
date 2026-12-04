from wattprint_common.exceptions import (
    BadRequestError,
    ConflictError,
    NotFoundError,
)


class BusinessModelValidationError(BadRequestError, ValueError):
    status_code = 422
    code = "business_model_invalid"
    message = "Dữ liệu mô hình nghiệp vụ không hợp lệ."


class BusinessModelNotFoundError(NotFoundError):
    code = "business_model_not_found"
    message = "Không tìm thấy dữ liệu mô hình nghiệp vụ được yêu cầu."


class BusinessModelConflictError(ConflictError):
    code = "business_model_conflict"
    message = "Tên tầng dữ liệu hoặc miền nghiệp vụ đã tồn tại."
