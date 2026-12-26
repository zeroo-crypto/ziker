"""
ZEROo Local Document Agent — Master Agent Orchestrator
Coordinates intent parsing, plan generation, permission gating, step execution, and verification.
"""

import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

from backend.app.agent.intent_parser import IntentParser, ParsedIntent
from backend.app.agent.planner import EACH_FILE, SCAN_RESULTS, ExecutionPlan, ExecutionPlanner, PlanStep
from backend.app.agent.tool_registry import tool_registry
from backend.app.core.exceptions import ToolExecutionError
from backend.app.core.messages import MESSAGES, code_of, text_of
from backend.app.core.temp_manager import TempFileManager, free_path
from backend.app.engine.base import ToolResult
from backend.app.engine.filesystem.fs_engine import fs_engine
from backend.app.engine.pdf.verifier import PDFVerifier

INPUT_SLOTS = ("file_path", "input_path", "source", "target")
LIST_SLOTS = ("file_paths", "image_paths")
OUTPUT_SLOTS = ("output_path", "output_dir", "destination")
NEVER_REPLACE = ("fs_safe_move", "fs_safe_copy")


@dataclass
class WorkItem:
    """One source file, and where its content is now."""
    name: str
    paths: List[str]
    outputs: List[str] = field(default_factory=list)
    error: Optional[Exception] = None

    def report(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "success": self.error is None,
            "outputs": self.outputs,
            "error": text_of(self.error) if self.error else None,
            "error_code": code_of(self.error) if self.error else None,
        }


class AgentOrchestrator:
    """
    Executes verifiable, human-in-the-loop document workflows.
    """

    def __init__(self, temp_manager: Optional[TempFileManager] = None):
        self.temp_manager = temp_manager or TempFileManager()
        self.created: Set[str] = set()  # results of this session, the only files the application may reveal
        self._progress: Dict[str, List[Dict[str, Any]]] = {}

    def progress(self, plan_id: str) -> List[Dict[str, Any]]:
        """The steps of a plan that is running now (B15), or an empty list."""
        return self._progress.get(plan_id, [])

    def parse_and_plan(self, prompt: str, source_dir: str = ".") -> Tuple[ParsedIntent, ExecutionPlan]:
        """
        Parses user prompt and outputs a validated ExecutionPlan that names the files it will process.
        """
        intent = IntentParser.parse(prompt)
        plan = ExecutionPlanner.generate_plan(intent, source_dir_default=source_dir)
        scan = next((s for s in plan.steps if s.tool_name == "fs_list_dir"), None)
        if scan and any(self._uses_files(step) for step in plan.steps):
            try:
                found = tool_registry.dispatch(scan.tool_name, scan.params).data["files"]
            except Exception:
                return intent, plan  # execution reports the unreadable folder
            plan.files = [f["path"] for f in self._matching_files(found, intent)]
            plan.estimated_files_affected = len(plan.files)
        self._show_free_names(plan)
        return intent, plan

    @staticmethod
    def _show_free_names(plan: ExecutionPlan) -> None:
        """The plan names the file it will make, not one that is already in the folder."""
        for step in plan.steps:
            target = Path(step.params.get("output_path") or "$")
            if "$" not in target.name:
                step.description = step.description.replace(target.name, free_path(target).name)

    def execute_plan(
        self,
        plan: ExecutionPlan,
        intent: Optional[ParsedIntent] = None,
        confirmed: bool = False
    ) -> Dict[str, Any]:
        self._progress[plan.plan_id] = [
            {"step_id": step.step_id, "status": "PENDING", "done": 0, "total": 0} for step in plan.steps
        ]
        try:
            return self._execute(plan, intent, confirmed)
        finally:
            del self._progress[plan.plan_id]

    def _execute(self, plan: ExecutionPlan, intent: Optional[ParsedIntent], confirmed: bool) -> Dict[str, Any]:
        """
        Executes a planned workflow step-by-step with verification and progress reporting.
        A step for single files runs once for every matching file.
        """
        t0 = time.time()

        # Human-in-the-loop gate for destructive actions
        if plan.requires_confirmation and not confirmed:
            return {
                "status": "AWAITING_CONFIRMATION",
                "plan_id": plan.plan_id,
                "summary": plan.summary,
                "files": plan.files,
                "destructive_steps": [s.model_dump() for s in plan.steps if s.is_destructive],
                "message": MESSAGES["CONFIRMATION_REQUIRED"].text
            }

        step_results: List[Dict[str, Any]] = []
        texts: List[Tuple[str, str]] = []
        items = [WorkItem(Path(p).name, [p]) for p in plan.files or []]
        files_used = False
        last_outputs: List[str] = []

        for step, progress in zip(plan.steps, self._progress[plan.plan_id]):
            step.status = progress["status"] = "RUNNING"
            files_used = files_used or self._uses_files(step)
            try:
                if self._runs_per_file(step):
                    result = self._run_for_each(step, items, confirmed, texts, progress)
                    outputs = [path for item in items if not item.error for path in item.outputs]
                else:
                    result = tool_registry.dispatch(step.tool_name, self._fill_lists(step, items), confirmed)
                    outputs = self._outputs_of(result)
                    if step.tool_name == "fs_list_dir":
                        items = self._items_from_scan(result.data["files"], plan, intent)
                    elif self._uses_files(step):
                        items = [WorkItem(Path(path).name, [path], [path]) for path in outputs]
                last_outputs = outputs
                self.created.update(outputs)
                step.status = progress["status"] = "COMPLETED"
                step_results.append({
                    "step_id": step.step_id,
                    "tool": step.tool_name,
                    "success": True,
                    "output_path": result.output_path,
                    "output_paths": outputs,
                    "output_data": result.data,
                    "metrics": result.metrics,
                    "verification_passed": result.verification_passed
                })

            except Exception as e:
                step.status = progress["status"] = "FAILED"
                step_results.append({
                    "step_id": step.step_id,
                    "tool": step.tool_name,
                    "success": False,
                    "error": text_of(e),
                    "error_code": code_of(e)
                })
                # Abort further steps on failure
                return {
                    "status": "FAILED",
                    "plan_id": plan.plan_id,
                    "failed_step": step.step_id,
                    "error": text_of(e),
                    "error_code": code_of(e),
                    "completed_steps": step_results,
                    **self._file_report(items if files_used else []),
                    "duration_ms": (time.time() - t0) * 1000
                }

        files = self._file_report(items if files_used else [])
        return {
            "status": "PARTIAL" if files["files_failed"] else "COMPLETED",
            "plan_id": plan.plan_id,
            "summary": plan.summary,
            "final_output": last_outputs[0] if last_outputs else None,
            "final_outputs": last_outputs,
            "extracted_text": self._join_texts(texts),
            "step_results": step_results,
            **files,
            "duration_ms": (time.time() - t0) * 1000
        }

    # --- Which files a step works on ---

    @staticmethod
    def _runs_per_file(step: PlanStep) -> bool:
        return any(step.params.get(slot) == EACH_FILE for slot in INPUT_SLOTS)

    @classmethod
    def _uses_files(cls, step: PlanStep) -> bool:
        return cls._runs_per_file(step) or any(slot in step.params for slot in LIST_SLOTS)

    @staticmethod
    def _matching_files(found: List[Dict[str, Any]], intent: Optional[ParsedIntent]) -> List[Dict[str, Any]]:
        intent = intent or ParsedIntent(intent_type="UNKNOWN")  # without a prompt: PDF files only
        matches = fs_engine.filter_files(
            found,
            extensions=intent.file_extensions,
            min_size_bytes=int(intent.min_size_mb * 1024 * 1024) if intent.min_size_mb else None,
            max_size_bytes=int(intent.max_size_mb * 1024 * 1024) if intent.max_size_mb else None
        )
        return fs_engine.sort_files(matches, by=intent.sort_by, descending=intent.sort_descending)

    def _items_from_scan(
        self, found: List[Dict[str, Any]], plan: ExecutionPlan, intent: Optional[ParsedIntent]
    ) -> List[WorkItem]:
        paths = [f["path"] for f in self._matching_files(found, intent)]
        if plan.requires_confirmation and plan.files is not None:
            # The user agreed to the files shown in the plan, not to files that arrived later.
            paths = [path for path in paths if path in plan.files]
        return [WorkItem(Path(path).name, [path]) for path in paths]

    @staticmethod
    def _fill_lists(step: PlanStep, items: List[WorkItem]) -> Dict[str, Any]:
        params = dict(step.params)
        for slot in LIST_SLOTS:
            if params.get(slot) != [SCAN_RESULTS]:
                continue
            if not items:
                raise ToolExecutionError(f"No candidate files found to execute {step.tool_name}.", "NO_MATCH")
            failed = [item.name for item in items if item.error]
            if failed:
                raise ToolExecutionError(
                    f"{step.tool_name} was not run because an earlier step failed.",
                    "EARLIER_STEP_FAILED", files=", ".join(failed)
                )
            params[slot] = [path for item in items for path in item.paths]
        if "output_path" in params:
            params["output_path"] = str(free_path(Path(params["output_path"])))
        return params

    # --- One step, many files ---

    def _run_for_each(
        self, step: PlanStep, items: List[WorkItem], confirmed: bool, texts: List[Tuple[str, str]], progress: Dict[str, Any]
    ) -> ToolResult:
        """Runs the step for every item. One failure does not stop the others; raises when none succeeded."""
        ready = [item for item in items if not item.error]
        if not ready:
            raise ToolExecutionError(f"No matching file found to execute {step.tool_name}.", "NO_MATCH")
        if step.tool_name == "fs_rename_file" and sum(len(item.paths) for item in ready) > 1:
            raise ToolExecutionError("One new name cannot be used for several files.", "RENAME_MANY")

        taken: Set[str] = set()
        last_result: Optional[ToolResult] = None
        progress["total"] = len(ready)
        for item in ready:
            outputs: List[str] = []
            try:
                for path in item.paths:
                    params = self._fill_paths(step, path, taken)
                    last_result = tool_registry.dispatch(step.tool_name, params, confirmed)
                    outputs += self._outputs_of(last_result)
                    if step.tool_name == "pdf_extract_text":
                        texts.append((Path(path).name, last_result.data.get("text", "")))
                item.outputs = outputs
                item.paths = outputs or item.paths
            except Exception as error:
                item.error = error
            progress["done"] += 1

        if all(item.error for item in ready):
            raise ready[0].error
        return last_result

    def _fill_paths(self, step: PlanStep, path: str, taken: Set[str]) -> Dict[str, Any]:
        params = dict(step.params)
        source = Path(path)
        for slot in INPUT_SLOTS:
            if params.get(slot) == EACH_FILE:
                params[slot] = path
        for slot in OUTPUT_SLOTS:
            if slot in params:
                target = str(params[slot]).replace("$FILENAME", source.stem).replace("$BASENAME", source.name)
                params[slot] = self._free_target(target, slot, taken)

        if step.tool_name in NEVER_REPLACE and Path(params["destination"]).exists():
            name = Path(params["destination"]).name
            raise ToolExecutionError(f"'{name}' already exists in the destination folder.", "NAME_TAKEN", file=name)
        if step.tool_name == "pdf_reorder" and params.get("new_order") == [1]:
            # No order was given: reverse the pages
            params["new_order"] = list(range(PDFVerifier.require_readable(source), 0, -1))
        return params

    @staticmethod
    def _free_target(target: str, slot: str, taken: Set[str]) -> str:
        """A result never replaces a file that is already there."""
        if slot == "output_dir":
            return target  # these tools choose free names inside the folder themselves
        if slot == "output_path":
            return str(free_path(Path(target)))
        # Copy and move keep the name and refuse one that exists. Only files of this step make room for each other.
        path = candidate = Path(target)
        number = 2
        while str(candidate).lower() in taken:
            candidate = path.with_name(f"{path.stem}_{number}{path.suffix}")
            number += 1
        taken.add(str(candidate).lower())
        return str(candidate)

    # --- Report ---

    @staticmethod
    def _outputs_of(result: ToolResult) -> List[str]:
        return result.output_paths or ([result.output_path] if result.output_path else [])

    @staticmethod
    def _file_report(items: List[WorkItem]) -> Dict[str, Any]:
        failed = sum(1 for item in items if item.error)
        return {
            "files_total": len(items),
            "files_succeeded": len(items) - failed,
            "files_failed": failed,
            "file_results": [item.report() for item in items],
        }

    @staticmethod
    def _join_texts(texts: List[Tuple[str, str]]) -> Optional[str]:
        if len(texts) == 1:
            return texts[0][1] or None
        return "\n\n".join(f"=== {name} ===\n{text}" for name, text in texts) or None


agent_orchestrator = AgentOrchestrator()
