"""
ZEROo Local Document Agent — Error Recovery & Diagnostic Classifier
"""

from typing import Any, Dict, Optional
from pydantic import BaseModel

class DiagnosticReport(BaseModel):
    category: str
    is_recoverable: bool
    recommended_action: str
    user_message: str

class ErrorClassifier:
    """
    Classifies runtime tool and verification failures into actionable recovery paths.
    """

    @classmethod
    def classify(cls, error: Exception, context: Optional[Dict[str, Any]] = None) -> DiagnosticReport:
        msg = str(error).lower()

        if "password" in msg or "encrypted" in msg:
            return DiagnosticReport(
                category="PASSWORD_REQUIRED",
                is_recoverable=True,
                recommended_action="PROMPT_PASSWORD",
                user_message="Document is password-protected. Please provide password to unlock."
            )
        elif "corrupt" in msg or "magic bytes" in msg or "unreadable" in msg:
            return DiagnosticReport(
                category="CORRUPTED_DOCUMENT",
                is_recoverable=False,
                recommended_action="ISOLATE_FILE",
                user_message="The document appears damaged or corrupt. File was isolated to prevent pipeline failure."
            )
        elif "outside designated allowed roots" in msg or "traversal" in msg:
            return DiagnosticReport(
                category="SECURITY_VIOLATION",
                is_recoverable=False,
                recommended_action="BLOCK_OPERATION",
                user_message="Operation was blocked because target path escapes the designated sandbox directory."
            )
        elif "destructive operation requiring user confirmation" in msg:
            return DiagnosticReport(
                category="CONFIRMATION_REQUIRED",
                is_recoverable=True,
                recommended_action="PROMPT_CONFIRMATION",
                user_message="This operation moves or deletes files. Please confirm to proceed."
            )
        else:
            return DiagnosticReport(
                category="TOOL_EXECUTION_FAILURE",
                is_recoverable=False,
                recommended_action="ABORT_STEP",
                user_message=f"Deterministic tool reported an execution error: {error}"
            )
