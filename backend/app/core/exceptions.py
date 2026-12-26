"""
ZEROo Local Document Agent — Exception Hierarchy
"""

class ZEROoError(Exception):
    """Base exception for all ZEROo errors."""
    pass

class PathSecurityViolation(ZEROoError):
    """Raised when an operation attempts to access paths outside the sandbox or using illegal characters."""
    pass

class PrivacyViolationError(ZEROoError):
    """Raised when an unapproved network access or prohibited document leak is detected."""
    pass

class FileIntegrityError(ZEROoError):
    """Raised when a file fails integrity checks (e.g. invalid magic bytes, corrupted stream)."""
    pass

class PermissionDeniedError(ZEROoError):
    """Raised when an action requires explicit human confirmation but is executed without it."""
    pass

class ToolExecutionError(ZEROoError):
    """Raised when a deterministic document tool fails during execution."""
    pass

class VerificationError(ZEROoError):
    """Raised when post-flight verification checks fail."""
    pass
