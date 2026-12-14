"""Multi-user account support (extension layer over aocd).

The public API: every function takes the user's name explicitly, there is no default
or ambient user, and tokens are never shown. This module has no behaviour of its own.
"""

# Standard libraries
# None

# Third-party packages
# None

# Local application
from aoc_framework.users.acquire import refresh_token, sign_in
from aoc_framework.users.errors import (
    AccountAlreadyRegisteredError,
    AccountMismatchError,
    AccountNotRecordedError,
    BrowserClosedError,
    BrowserStartError,
    DamagedTokenFileError,
    DataFolderNotFoundError,
    DataFolderRejectedError,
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
from aoc_framework.users.manual import enter_token
from aoc_framework.users.models import AccountDetails, AocUser
from aoc_framework.users.naming import derive_name
from aoc_framework.users.paths import configure_aocd
from aoc_framework.users.plain_browser import plain_firefox_factory
from aoc_framework.users.registration import AlignResult, Outcome, Registration
from aoc_framework.users.registry import (
    UserSummary,
    align_user_name,
    check_token,
    get_user,
    guard_dead_token,
    list_users,
    remove_user,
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
    "DataFolderNotFoundError",
    "DataFolderRejectedError",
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
    "align_user_name",
    "check_token",
    "configure_aocd",
    "derive_name",
    "enter_token",
    "get_user",
    "guard_dead_token",
    "list_users",
    "plain_firefox_factory",
    "refresh_token",
    "remove_user",
    "sign_in",
]
