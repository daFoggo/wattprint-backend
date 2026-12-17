from wattprint_common.exceptions import (
    AppError,
    NotFoundError,
    ServiceUnavailableError,
    UnauthorizedError,
)


class CopilotUnavailableError(ServiceUnavailableError):
    code = "copilot_unavailable"
    message = "The assistant cannot answer right now"


class VoiceUnavailableError(ServiceUnavailableError):
    code = "voice_unavailable"
    message = "Voice is not available right now"


class ConversationNotFoundError(NotFoundError):
    code = "conversation_not_found"
    message = "No such conversation"


class MessageNotFoundError(NotFoundError):
    code = "message_not_found"
    message = "No such answer"


class ActionNotFoundError(NotFoundError):
    code = "action_not_found"
    message = "No such action"


class AudioTooLargeError(AppError):
    status_code = 413
    code = "audio_too_large"
    message = "The recording is over 10 MB"


class RateLimitedError(AppError):
    status_code = 429
    code = "copilot_rate_limited"
    message = "Too many questions in a minute; try again shortly"


class NotAuthenticatedError(UnauthorizedError):
    code = "invalid_credentials"
    message = "Could not validate credentials"


class HomeNotFoundError(NotFoundError):
    code = "home_not_found"
    message = "This account is not a member of any home"
