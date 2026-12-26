"""
ZEROo Local Document Agent — Zero-Content Audit Logger
"""

import json
import threading
import time
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Generator, List, Optional
from backend.app.core.config import settings
from backend.app.core.messages import code_of
from backend.app.engine.base import ToolResult


class Operation:
    """Filled in by the code that runs a tool, read by the log when it ends."""
    result: Optional[ToolResult] = None


class AuditLogger:
    """
    Enforces privacy by recording strictly operational metadata.
    Document text, images, prompts, and PII are prohibited from persistent storage.
    """

    def __init__(self, log_file: Optional[Path] = None):
        self.log_file = log_file or settings.audit_log_path
        self._lock = threading.Lock()  # tools run in several threads
        self.running = 0  # operations that have started but not ended

    @contextmanager
    def operation(self, tool_name: str, input_count: int = 1) -> Generator[Operation, None, None]:
        """
        Records one run of a tool, whether it succeeds or fails (B8, B9). The toolbox and the agent both
        use this, so no tool has to write its own record. A failure is stored as a code, never as text.
        """
        started = time.perf_counter()
        operation = Operation()
        with self._lock:
            self.running += 1

        def record(**outcome):
            with self._lock:
                self.running -= 1
            self.log_operation(tool_name, input_count, duration_ms=(time.perf_counter() - started) * 1000, **outcome)

        try:
            yield operation
        except Exception as error:
            record(output_count=0, success=False, error_code=code_of(error))
            raise
        result = operation.result
        outputs = result.output_paths or [result.output_path] if result.output_paths or result.output_path else []
        numbers = {k: v for k, v in result.metrics.items() if isinstance(v, (int, float)) and k != "duration_ms"}
        record(output_count=len(outputs), success=True, extra_meta=numbers)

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

        with self._lock:
            self.log_file.parent.mkdir(parents=True, exist_ok=True)
            with open(self.log_file, "a", encoding="utf-8") as f:
                f.write(json.dumps(record) + "\n")

        return record

    def get_recent_history(self, limit: int = 50) -> List[Dict[str, Any]]:
        """
        Reads recent operational history, latest first. A damaged line is skipped.
        """
        try:
            with self._lock:
                lines = self.log_file.read_text(encoding="utf-8", errors="replace").splitlines()
        except FileNotFoundError:
            return []

        records = []
        for line in lines:
            try:
                record = json.loads(line)
            except ValueError:
                continue
            if isinstance(record, dict):
                records.append(record)
        return records[-limit:][::-1]

    def clear(self) -> None:
        """Deletes the log file. The next operation creates it again."""
        with self._lock:
            self.log_file.unlink(missing_ok=True)

audit_logger = AuditLogger()
