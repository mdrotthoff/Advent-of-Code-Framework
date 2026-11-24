"""Multi-user account support (extension layer over aocd).

The public API: every function takes the user's name explicitly, there is no default
or ambient user, and tokens are never shown. This module has no behaviour of its own.
"""

from framework.users.acquire import refresh_token, sign_in
from framework.users.errors import (
    AccountAlreadyRegisteredError,
    AccountMismatchError,
    AccountNotRecordedError,
    BrowserClosedError,
    BrowserStartError,
    DamagedTokenFileError,
    DuplicateTokenError,
    ExpiredTokenError,
    InvalidUserNameError,
    LockTimeoutError,
    LoginTimeoutError,
    MissingTokenError,
    NameInUseError,
    NameNotDerivableError,
    NeedsSignInError,
    NoDisplayError,
    NotInteractiveError,
    NoTokenEnteredError,
    UnknownUserError,
    UserError,
    UserExistsError,
    VerificationUnavailableError,
)
from framework.users.models import AccountDetails, AocUser
from framework.users.naming import derive_name
from framework.users.paths import configure_aocd
from framework.users.plain_browser import plain_firefox_factory
from framework.users.registration import AlignResult, Outcome, Registration
from framework.users.registry import (
    UserSummary,
    add_user,
    align_user_name,
    check_token,
    get_user,
    guard_dead_token,
    list_users,
    remove_user,
    replace_token,
)

__all__ = [
    "AccountAlreadyRegisteredError",
    "AccountDetails",
    "AccountMismatchError",
    "AccountNotRecordedError",
    "AlignResult",
    "AocUser",
    "BrowserClosedError",
    "BrowserStartError",
    "DamagedTokenFileError",
    "DuplicateTokenError",
    "ExpiredTokenError",
    "InvalidUserNameError",
    "LockTimeoutError",
    "LoginTimeoutError",
    "MissingTokenError",
    "NameInUseError",
    "NameNotDerivableError",
    "NeedsSignInError",
    "NoDisplayError",
    "NoTokenEnteredError",
    "NotInteractiveError",
    "Outcome",
    "Registration",
    "UnknownUserError",
    "UserError",
    "UserExistsError",
    "UserSummary",
    "VerificationUnavailableError",
    "add_user",
    "align_user_name",
    "check_token",
    "configure_aocd",
    "derive_name",
    "get_user",
    "guard_dead_token",
    "list_users",
    "plain_firefox_factory",
    "refresh_token",
    "remove_user",
    "replace_token",
    "sign_in",
]
