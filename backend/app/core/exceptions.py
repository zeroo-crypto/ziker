"""
ZEROo Local Document Agent — Exception Hierarchy

Every error has a `code`. What the user reads for a code is in backend.app.core.messages; the text given
here is only for developers. `details` fills the gaps in that message, such as the file name.
"""


class ZEROoError(Exception):
    """Base exception for all ZEROo errors."""
    default_code = "UNEXPECTED"

    def __init__(self, message: str = "", code: str = "", **details):
        super().__init__(message)
        self.code = code or self.default_code
        self.details = details


class PathSecurityViolation(ZEROoError):
    """Raised when an operation attempts to access paths outside the sandbox or using illegal characters."""
    default_code = "PATH_BLOCKED"


class PrivacyViolationError(ZEROoError):
    """Raised when an unapproved network access or prohibited document leak is detected."""
    default_code = "NETWORK_BLOCKED"


class FileIntegrityError(ZEROoError):
    """Raised when a file fails integrity checks (e.g. invalid magic bytes, corrupted stream)."""
    default_code = "PDF_UNREADABLE"


class PermissionDeniedError(ZEROoError):
    """Raised when an action requires explicit human confirmation but is executed without it."""
    default_code = "CONFIRMATION_REQUIRED"


class ToolExecutionError(ZEROoError):
    """Raised when a deterministic document tool fails during execution."""
    default_code = "TOOL_FAILED"


class VerificationError(ZEROoError):
    """Raised when post-flight verification checks fail."""
    default_code = "RESULT_INVALID"
