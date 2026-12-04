from wattprint_common.exceptions import (
    AppError,
    BadRequestError,
    ConflictError,
    NotFoundError,
    ServiceUnavailableError,
)


class DataDictionaryValidationError(BadRequestError, ValueError):
    status_code = 422
    code = "invalid_data_dictionary"
    message = "Từ điển dữ liệu không hợp lệ."


class DictionaryAutofillUnavailableError(ServiceUnavailableError):
    code = "dictionary_autofill_unavailable"
    message = "Tự động điền chưa sẵn sàng: chưa cấu hình OPENROUTER_API_KEY."


class DictionaryAutofillInProgressError(ConflictError):
    code = "dictionary_autofill_in_progress"
    message = "Bảng đang được tự động điền; chờ lượt hiện tại kết thúc."


class DictionaryAutofillFailedError(AppError):
    status_code = 502
    code = "dictionary_autofill_failed"
    message = "Mô hình không trả về gợi ý hợp lệ; thử lại sau."


class DictionaryTableNotFoundError(NotFoundError):
    code = "dictionary_table_not_found"
    message = "Không tìm thấy bảng được yêu cầu."


class DictionaryConnectionNotFoundError(NotFoundError):
    code = "dictionary_connection_not_found"
    message = "Không tìm thấy kết nối database được yêu cầu."
