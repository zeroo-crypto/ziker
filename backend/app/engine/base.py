"""
ZEROo Local Document Agent — Base Tool Interface & Models
"""

import subprocess
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field

# The desktop application has no console, so Windows would open one for each program it starts.
NO_CONSOLE = getattr(subprocess, "CREATE_NO_WINDOW", 0)

class ActionClass(str, Enum):
    READ_ONLY = "READ_ONLY"
    REVERSIBLE_WRITE = "REVERSIBLE_WRITE"
    DESTRUCTIVE = "DESTRUCTIVE"

class ToolResult(BaseModel):
    success: bool
    tool_name: str
    output_path: Optional[str] = None
    output_paths: Optional[List[str]] = None
    data: Dict[str, Any] = Field(default_factory=dict)
    error_message: Optional[str] = None
    verification_passed: bool = False
    metrics: Dict[str, Any] = Field(default_factory=dict)  # e.g. duration_ms, bytes_saved, page_count

class BaseDocumentTool:
    """
    Abstract base class for all deterministic document tools.
    """
    name: str
    description: str
    action_class: ActionClass = ActionClass.REVERSIBLE_WRITE

    def validate_preconditions(self, **kwargs) -> bool:
        """Validates input paths, magic bytes, and permissions before execution."""
        raise NotImplementedError

    def execute(self, **kwargs) -> ToolResult:
        """Executes the deterministic binary or filesystem operation."""
        raise NotImplementedError

    def verify_postconditions(self, result: ToolResult, **kwargs) -> bool:
        """Deterministically verifies output integrity against physical file system."""
        raise NotImplementedError
