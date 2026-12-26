"""
ZEROo Local Document Agent — Master Agent Orchestrator
Coordinates intent parsing, plan generation, permission gating, step execution, and verification.
"""

import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from backend.app.agent.intent_parser import IntentParser, ParsedIntent
from backend.app.agent.planner import ExecutionPlan, ExecutionPlanner, PlanStep
from backend.app.agent.recovery import ErrorClassifier
from backend.app.agent.tool_registry import tool_registry
from backend.app.core.config import settings
from backend.app.core.exceptions import PermissionDeniedError, ToolExecutionError
from backend.app.core.temp_manager import TempFileManager
from backend.app.engine.filesystem.fs_engine import fs_engine

class AgentOrchestrator:
    """
    Executes verifiable, human-in-the-loop document workflows.
    """

    def __init__(self, temp_manager: Optional[TempFileManager] = None):
        self.temp_manager = temp_manager or TempFileManager()

    def parse_and_plan(self, prompt: str, source_dir: str = ".") -> ExecutionPlan:
        """
        Parses user prompt and outputs a validated DAG ExecutionPlan.
        """
        intent = IntentParser.parse(prompt)
        plan = ExecutionPlanner.generate_plan(intent, source_dir_default=source_dir)
        return plan

    def execute_plan(
        self,
        plan: ExecutionPlan,
        intent: Optional[ParsedIntent] = None,
        confirmed: bool = False
    ) -> Dict[str, Any]:
        """
        Executes a planned workflow step-by-step with verification and progress reporting.
        """
        t0 = time.time()

        # Human-in-the-loop gate for destructive actions
        if plan.requires_confirmation and not confirmed:
            return {
                "status": "AWAITING_CONFIRMATION",
                "plan_id": plan.plan_id,
                "summary": plan.summary,
                "destructive_steps": [s.model_dump() for s in plan.steps if s.is_destructive],
                "message": "Destructive operations (delete/move) require user confirmation before execution."
            }

        step_results: List[Dict[str, Any]] = []
        context_files: List[Dict[str, Any]] = []
        last_output_path: Optional[str] = None

        for step in plan.steps:
            step.status = "RUNNING"
            try:
                # Dynamic slot resolution
                params = dict(step.params)
                first_file_path = context_files[0]["path"] if context_files else None
                first_file_stem = Path(first_file_path).stem if first_file_path else "doc"

                # 1. Resolve multi-file list slots: file_paths or image_paths
                for list_key in ["file_paths", "image_paths"]:
                    if list_key in params and params[list_key] in [["$SCAN_RESULTS"], ["$FILTERED_FILES"]]:
                        if not context_files:
                            raise ToolExecutionError(f"No candidate files found in directory to execute {step.tool_name}.")
                        sorted_meta = fs_engine.sort_files(context_files, by=intent.sort_by if intent else "name")
                        params[list_key] = [f["path"] for f in sorted_meta]

                # 2. Resolve single input slots: file_path, input_path, source, target
                for single_key in ["file_path", "input_path", "source", "target"]:
                    if single_key in params:
                        val = str(params[single_key])
                        if val == "$PREVIOUS_OUTPUT" or (val in ["$SCAN_RESULTS", "$FILTERED_FILES", "$FIRST_FILE"] and last_output_path and step.tool_name != "pdf_merge"):
                            params[single_key] = last_output_path
                        elif val in ["$SCAN_RESULTS", "$FILTERED_FILES", "$FIRST_FILE"]:
                            if not first_file_path:
                                raise ToolExecutionError(f"No matching file found in directory to execute {step.tool_name}.")
                            params[single_key] = first_file_path
                        elif "$FIRST_FILE" in val and first_file_path:
                            params[single_key] = val.replace("$FIRST_FILE", Path(first_file_path).name)

                # 3. Resolve output_path with dynamic $FILENAME / $FIRST_FILE
                if "output_path" in params:
                    out_val = str(params["output_path"])
                    current_stem = Path(last_output_path).stem if last_output_path else first_file_stem
                    if "$FILENAME" in out_val:
                        params["output_path"] = out_val.replace("$FILENAME", current_stem)
                    if "$FIRST_FILE" in out_val and first_file_path:
                        params["output_path"] = out_val.replace("$FIRST_FILE", Path(first_file_path).name)

                # 4. Auto-detect page count for reorder if new_order is placeholder
                if step.tool_name == "pdf_reorder" and params.get("new_order") == [1]:
                    target_p = Path(params["file_path"])
                    if target_p.exists():
                        import pymupdf
                        t_doc = pymupdf.open(str(target_p))
                        p_cnt = len(t_doc)
                        t_doc.close()
                        # Default reorder: reverse pages if user asked to reverse/susun ulang
                        params["new_order"] = list(range(p_cnt, 0, -1))

                # Dispatch tool
                result = tool_registry.dispatch(
                    tool_name=step.tool_name,
                    params=params,
                    confirmed=confirmed
                )

                step.status = "COMPLETED"
                last_output_path = result.output_path or (result.output_paths[0] if result.output_paths else None)

                # Store file metadata if list_dir
                if step.tool_name == "fs_list_dir" and "files" in result.data:
                    raw_files = result.data["files"]
                    # Apply intent filters (extension, size)
                    if intent:
                        min_bytes = int(intent.min_size_mb * 1024 * 1024) if intent.min_size_mb else None
                        max_bytes = int(intent.max_size_mb * 1024 * 1024) if intent.max_size_mb else None
                        context_files = fs_engine.filter_files(
                            raw_files,
                            extensions=intent.file_extensions,
                            min_size_bytes=min_bytes,
                            max_size_bytes=max_bytes
                        )
                    else:
                        context_files = raw_files

                step_results.append({
                    "step_id": step.step_id,
                    "tool": step.tool_name,
                    "success": True,
                    "output_path": result.output_path,
                    "output_data": result.data,
                    "metrics": result.metrics,
                    "verification_passed": result.verification_passed
                })

            except Exception as e:
                step.status = "FAILED"
                diag = ErrorClassifier.classify(e)
                step_results.append({
                    "step_id": step.step_id,
                    "tool": step.tool_name,
                    "success": False,
                    "error": str(e),
                    "diagnostic": diag.model_dump()
                })
                # Abort further steps on failure
                return {
                    "status": "FAILED",
                    "plan_id": plan.plan_id,
                    "failed_step": step.step_id,
                    "error_report": diag.model_dump(),
                    "completed_steps": step_results,
                    "duration_ms": (time.time() - t0) * 1000
                }

        total_duration_ms = (time.time() - t0) * 1000
        extracted_text = None
        for sr in step_results:
            if sr.get("tool") == "pdf_extract_text" and sr.get("output_data", {}).get("text"):
                extracted_text = sr["output_data"]["text"]

        return {
            "status": "COMPLETED",
            "plan_id": plan.plan_id,
            "summary": plan.summary,
            "final_output": last_output_path,
            "extracted_text": extracted_text,
            "step_results": step_results,
            "duration_ms": total_duration_ms
        }

agent_orchestrator = AgentOrchestrator()
