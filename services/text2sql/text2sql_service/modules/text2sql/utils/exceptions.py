from wattprint_common.exceptions import (
    AppError,
    BadRequestError,
    NotFoundError,
    ServiceUnavailableError,
    UnauthorizedError,
)


class Text2SqlClaimRejectedError(UnauthorizedError):
    code = "text2sql_claim_rejected"
    message = "Claim phạm vi không hợp lệ hoặc đã hết hạn."


class Text2SqlConnectionNotFoundError(NotFoundError):
    code = "text2sql_connection_not_found"
    message = "Không tìm thấy connection."


class Text2SqlIndexUnavailableError(ServiceUnavailableError):
    code = "text2sql_index_unavailable"
    message = "Không thể truy cập chỉ mục Text2SQL."


class Text2SqlRerankUnavailableError(ServiceUnavailableError):
    code = "text2sql_rerank_unavailable"
    message = "Không thể xếp hạng lại kết quả."


class Text2SqlAgentUnavailableError(ServiceUnavailableError):
    code = "text2sql_agent_unavailable"
    message = "Không thể gọi mô hình ngôn ngữ để xử lý câu hỏi."


class Text2SqlInvalidRequestError(BadRequestError, ValueError):
    code = "text2sql_invalid_request"
    message = "Yêu cầu không hợp lệ."


class Text2SqlQueryFailedError(ServiceUnavailableError):
    code = "text2sql_query_failed"
    message = "Không thể thực hiện truy vấn trên database nguồn."


class Text2SqlClarificationNotFoundError(NotFoundError):
    code = "text2sql_clarification_not_found"
    message = "Câu hỏi lại không còn hoặc đã hết hạn; hãy đặt lại câu hỏi."


class Text2SqlClientDisconnectedError(AppError):
    status_code = 499
    code = "client_disconnected"
    message = "Người dùng đã ngắt kết nối trước khi có câu trả lời."


class Text2SqlChartInvalidError(BadRequestError, ValueError):
    code = "text2sql_chart_invalid"
    message = "Biểu đồ không hợp lệ."
