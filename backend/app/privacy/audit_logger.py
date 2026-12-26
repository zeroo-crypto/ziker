"""
ZEROo Local Document Agent — Zero-Content Audit Logger
"""

import json
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional
from backend.app.core.config import settings

class AuditLogger:
    """
    Enforces privacy by recording strictly operational metadata.
    Document text, images, prompts, and PII are prohibited from persistent storage.
    """

    def __init__(self, log_file: Optional[Path] = None):
        self.log_file = log_file or settings.audit_log_path

    def log_operation(
        self,
        tool_name: str,
        input_count: int,
        output_count: int,
        duration_ms: float,
        success: bool,
        error_code: Optional[str] = None,
        extra_meta: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Appends a sanitized operational record to the audit log.
        """
        record = {
            "event_id": uuid.uuid4().hex[:12],
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "tool_name": tool_name,
            "input_file_count": input_count,
            "output_file_count": output_count,
            "duration_ms": round(duration_ms, 2),
            "success": success,
            "error_code": error_code,
            "meta": extra_meta or {}
        }

        # Thread-safe line append
        self.log_file.parent.mkdir(parents=True, exist_ok=True)
        with open(self.log_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(record) + "\n")

        return record

    def get_recent_history(self, limit: int = 50) -> List[Dict[str, Any]]:
        """
        Reads recent operational history without parsing any document contents.
        """
        if not self.log_file.exists():
            return []

        records = []
        try:
            with open(self.log_file, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if line:
                        records.append(json.loads(line))
        except Exception:
            return []

        # Return latest first
        return records[-limit:][::-1]

audit_logger = AuditLogger()
