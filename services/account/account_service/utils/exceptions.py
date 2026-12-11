from wattprint_common.exceptions import (
    AppError,
    BadRequestError,
    ConflictError,
    ForbiddenError,
    NotFoundError,
    ServiceUnavailableError,
    UnauthorizedError,
    UnprocessableError,
)


class InvalidCredentialsError(UnauthorizedError):
    code = "invalid_credentials"
    message = "Could not validate credentials"

    def __init__(self, message: str | None = None) -> None:
        super().__init__(message, headers={"WWW-Authenticate": "Bearer"})


class IdentityProviderUnavailableError(ServiceUnavailableError):
    code = "identity_provider_unavailable"
    message = "Identity provider unreachable"


class AccountAdminUnavailableError(ServiceUnavailableError):
    code = "account_admin_unavailable"
    message = "Account service temporarily unavailable; try again shortly"


class MailUnavailableError(ServiceUnavailableError):
    code = "mail_unavailable"
    message = "Could not send verification email right now; try again shortly"


class EmailTakenError(ConflictError):
    code = "email_taken"
    message = "Email belongs to another account"


class InactiveUserError(ForbiddenError):
    code = "inactive_user"
    message = "Inactive user"


class AdminRequiredError(ForbiddenError):
    code = "admin_required"
    message = "Admin role required"


class HomeHasMembersError(ConflictError):
    code = "home_has_members"
    message = "Other people belong to this home; their data is not yours to erase"


class AccountDeletingError(ConflictError):
    code = "account_deleting"
    message = "This account is already being deleted"


class HomeClosingError(ConflictError):
    code = "home_closing"
    message = "This home is being deleted; its invites no longer work"


class AccountDeleteUnavailableError(ServiceUnavailableError):
    code = "account_delete_unavailable"
    message = "The account could not be deleted right now; try again shortly"


class DemoHomeNotFoundError(NotFoundError):
    code = "demo_home_not_found"
    message = "No such demo home"


class DemoNotForMembersError(ConflictError):
    code = "demo_not_for_members"
    message = "This account belongs to a home; demo homes are for accounts without one"


class DemoInvalidGrantError(BadRequestError):
    """Keycloak's own refusal (`error`), so the app treats it as it does a real session's."""

    code = "invalid_grant"
    message = "This demo session has ended"

    def __init__(self) -> None:
        super().__init__(extra={"error": self.code})


class DemoForbiddenError(ForbiddenError):
    code = "demo_forbidden"
    message = "Demo guests are made through the dashboard"


class DemoUnavailableError(ServiceUnavailableError):
    code = "demo_unavailable"
    message = "Demo guests unavailable"


class DemoFullError(ServiceUnavailableError):
    code = "demo_full"
    message = "Too many demo guests right now; try again later"


class DemoRateLimitedError(AppError):
    status_code = 429
    code = "demo_rate_limited"
    message = "Too many demo guests in a minute; try again shortly"


class HomeNotFoundError(NotFoundError):
    code = "home_not_found"
    message = "This account is not a member of any home"


class HomeOwnerRequiredError(ForbiddenError):
    code = "home_owner_required"
    message = "Only the home's owner can change it"


class DemoHomeReadOnlyError(ForbiddenError):
    code = "demo_home_read_only"
    message = "A demo home's data is public and cannot be erased"


class HomeReadOnlyError(ForbiddenError):
    code = "home_read_only"
    message = "This demo home is read-only"


class GuestCannotJoinError(ForbiddenError):
    code = "guest_cannot_join"
    message = "A demo guest account is temporary: sign in with your own to join a home"


class InviteInvalidError(NotFoundError):
    code = "invite_invalid"
    message = "This code is wrong, used or out of date"


class AlreadyHasHomeError(ConflictError):
    code = "already_has_home"
    message = "This account already belongs to a home"


class MemberNotFoundError(NotFoundError):
    code = "member_not_found"
    message = "No such member in this home"


class InviteRateLimitedError(AppError):
    status_code = 429
    code = "invite_rate_limited"
    message = "Too many tries, wait a quarter of an hour"


class GuestAccountError(ForbiddenError):
    code = "guest_account"
    message = "Guest accounts cannot manage account settings"


class StepUpRequiredError(ForbiddenError):
    code = "step_up_required"
    message = "Fresh identity verification is required"


class StepUpBrowserError(ConflictError):
    code = "step_up_browser"
    message = "Accounts with two-factor authentication must re-verify in the browser"


class CodeInvalidError(BadRequestError):
    code = "code_invalid"
    message = "The verification code is wrong, expired, or already used"


class RateLimitedError(AppError):
    status_code = 429
    code = "rate_limited"
    message = "Too many requests; please wait before trying again"


class SessionNotFoundError(NotFoundError):
    code = "session_not_found"
    message = "No such active session"


class ProfileValidationError(UnprocessableError):
    code = "validation_error"


class PasswordPolicyRefusedError(UnprocessableError):
    code = "password_policy"
    message = "Password does not meet security requirements"


class LastCredentialError(ConflictError):
    code = "last_credential"
    message = "Set a password before unlinking Google"
