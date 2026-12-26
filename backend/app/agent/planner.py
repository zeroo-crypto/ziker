"""
ZEROo Local Document Agent — Execution Plan Generator & DAG Validator
"""

import uuid
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field

from backend.app.agent.intent_parser import ParsedIntent
from backend.app.agent.tool_registry import tool_registry
from backend.app.engine.base import ActionClass

class PlanStep(BaseModel):
    step_id: int
    tool_name: str
    params: Dict[str, Any]
    description: str
    is_destructive: bool = False
    status: str = "PENDING"  # PENDING, RUNNING, COMPLETED, FAILED, SKIPPED

class ExecutionPlan(BaseModel):
    plan_id: str = Field(default_factory=lambda: uuid.uuid4().hex[:10])
    summary: str
    steps: List[PlanStep]
    requires_confirmation: bool = False
    destructive_operations_count: int = 0
    estimated_files_affected: int = 0

class ExecutionPlanner:
    """
    Transforms parsed human intent into a verifiable, ordered execution plan.
    """

    @classmethod
    def generate_plan(cls, intent: ParsedIntent, source_dir_default: str = ".") -> ExecutionPlan:
        steps: List[PlanStep] = []
        src_dir = intent.source_dir or source_dir_default
        step_counter = 1

        if intent.intent_type == "GENERAL_QUERY":
            return cls.validate_and_build(intent.raw_prompt, [])

        # 1. Pipeline: List & Filter files if source_dir is used
        if not intent.target_files:
            steps.append(PlanStep(
                step_id=step_counter,
                tool_name="fs_list_dir",
                params={"dir_path": src_dir, "recursive": False},
                description=f"Scan directory '{src_dir}' for matching documents.",
                is_destructive=False
            ))
            step_counter += 1

        # 2. Operations sequence
        # Multi-operation Pipeline Chaining (e.g. merge + compress, merge + watermark, watermark + compress, etc.)
        if len(intent.pipeline_operations) > 1:
            current_input = intent.target_files[0] if intent.target_files else "$FIRST_FILE"
            ops = intent.pipeline_operations
            has_merge_op = "merge" in ops

            for idx, op in enumerate(ops):
                is_last = (idx == len(ops) - 1)
                dest_is_file = bool(intent.output_destination and intent.output_destination.lower().endswith(".pdf"))

                if op == "merge":
                    if is_last and dest_is_file:
                        merged_dest = intent.output_destination
                    else:
                        merged_dest = f"{src_dir}/combined_document.pdf"

                    steps.append(PlanStep(
                        step_id=step_counter,
                        tool_name="pdf_merge",
                        params={"file_paths": intent.target_files or ["$SCAN_RESULTS"], "output_path": merged_dest},
                        description="Merge all sorted input PDFs into a single document.",
                        is_destructive=False
                    ))
                    step_counter += 1
                    current_input = merged_dest

                elif op == "compress":
                    if is_last and dest_is_file:
                        compressed_dest = intent.output_destination
                    elif has_merge_op:
                        compressed_dest = f"{intent.output_destination or src_dir}/combined_compressed.pdf"
                    else:
                        compressed_dest = f"{intent.output_destination or src_dir}/$FILENAME_compressed.pdf"

                    steps.append(PlanStep(
                        step_id=step_counter,
                        tool_name="pdf_compress",
                        params={"file_path": current_input, "output_path": compressed_dest, "quality": "medium"},
                        description=f"Compress document to '{compressed_dest}'.",
                        is_destructive=False
                    ))
                    step_counter += 1
                    current_input = compressed_dest

                elif op == "watermark":
                    wm_text = intent.operation_params.get("watermark_text", "CONFIDENTIAL")
                    out_pdf = intent.output_destination if (is_last and dest_is_file) else f"{src_dir}/watermarked_$FILENAME.pdf"

                    steps.append(PlanStep(
                        step_id=step_counter,
                        tool_name="pdf_watermark",
                        params={"file_path": current_input, "output_path": out_pdf, "text": wm_text},
                        description=f"Apply watermark stamp '{wm_text}' to document.",
                        is_destructive=False
                    ))
                    step_counter += 1
                    current_input = out_pdf

                elif op == "page_numbers":
                    fmt = intent.operation_params.get("format_str", "Page {page} of {total}")
                    out_pdf = intent.output_destination if (is_last and dest_is_file) else f"{src_dir}/numbered_$FILENAME.pdf"

                    steps.append(PlanStep(
                        step_id=step_counter,
                        tool_name="pdf_page_numbers",
                        params={"file_path": current_input, "output_path": out_pdf, "format_str": fmt},
                        description="Add page numbers to document.",
                        is_destructive=False
                    ))
                    step_counter += 1
                    current_input = out_pdf

                elif op == "rotate":
                    deg = intent.operation_params.get("degrees", 90)
                    out_pdf = intent.output_destination if (is_last and dest_is_file) else f"{src_dir}/rotated_{deg}deg_$FILENAME.pdf"

                    steps.append(PlanStep(
                        step_id=step_counter,
                        tool_name="pdf_rotate",
                        params={"file_path": current_input, "output_path": out_pdf, "degrees": deg},
                        description=f"Rotate document by {deg} degrees.",
                        is_destructive=False
                    ))
                    step_counter += 1
                    current_input = out_pdf

                elif op == "convert":
                    out_dir = intent.output_destination or src_dir
                    steps.append(PlanStep(
                        step_id=step_counter,
                        tool_name="office_convert_to_pdf",
                        params={"input_path": current_input, "output_dir": out_dir},
                        description=f"Convert Office document to PDF.",
                        is_destructive=False
                    ))
                    step_counter += 1
                    current_input = "$PREVIOUS_OUTPUT"

                elif op == "ocr":
                    out_pdf = intent.output_destination if (is_last and dest_is_file) else f"{src_dir}/searchable_$FILENAME.pdf"
                    steps.append(PlanStep(
                        step_id=step_counter,
                        tool_name="ocr_document",
                        params={"input_path": current_input, "output_path": out_pdf, "language": "eng+ind"},
                        description="Apply local OCR to generate searchable PDF.",
                        is_destructive=False
                    ))
                    step_counter += 1
                    current_input = out_pdf

                elif op == "split":
                    out_dir = intent.output_destination or f"{src_dir}/Split_Pages"
                    steps.append(PlanStep(
                        step_id=step_counter,
                        tool_name="pdf_split",
                        params={"file_path": current_input, "output_dir": out_dir, "ranges": intent.operation_params.get("ranges")},
                        description=f"Split document into '{out_dir}'.",
                        is_destructive=False
                    ))
                    step_counter += 1
                    current_input = out_dir

                elif op == "pdf_to_images":
                    out_dir = intent.output_destination or f"{src_dir}/images_output"
                    steps.append(PlanStep(
                        step_id=step_counter,
                        tool_name="pdf_to_images",
                        params={"file_path": current_input, "output_dir": out_dir, "dpi": 150},
                        description=f"Render pages to PNG images in '{out_dir}'.",
                        is_destructive=False
                    ))
                    step_counter += 1
                    current_input = out_dir

                elif op == "delete_pages":
                    specs = intent.operation_params.get("page_specs", "2")
                    pages_to_del = [int(x.strip()) for x in specs.split(",") if x.strip().isdigit()] or [2]
                    out_pdf = intent.output_destination if (is_last and dest_is_file) else f"{src_dir}/modified_$FILENAME.pdf"
                    steps.append(PlanStep(
                        step_id=step_counter,
                        tool_name="pdf_delete_pages",
                        params={"file_path": current_input, "output_path": out_pdf, "pages_to_delete": pages_to_del},
                        description=f"Delete pages {pages_to_del} from document.",
                        is_destructive=False
                    ))
                    step_counter += 1
                    current_input = out_pdf

                elif op == "extract_pages":
                    specs = intent.operation_params.get("page_specs", "1")
                    pages_to_ext = [int(x.strip()) for x in specs.split(",") if x.strip().isdigit()] or [1]
                    out_pdf = intent.output_destination if (is_last and dest_is_file) else f"{src_dir}/extracted_$FILENAME.pdf"
                    steps.append(PlanStep(
                        step_id=step_counter,
                        tool_name="pdf_extract_pages",
                        params={"file_path": current_input, "output_path": out_pdf, "pages_to_extract": pages_to_ext},
                        description=f"Extract pages {pages_to_ext} from document.",
                        is_destructive=False
                    ))
                    step_counter += 1
                    current_input = out_pdf

                elif op == "move_file":
                    dest = intent.output_destination or f"{src_dir}/moved_$FILENAME.pdf"
                    steps.append(PlanStep(
                        step_id=step_counter,
                        tool_name="fs_safe_move",
                        params={"source": current_input, "destination": dest, "allow_destructive": False},
                        description=f"Move document to '{dest}'.",
                        is_destructive=True
                    ))
                    step_counter += 1
                    current_input = dest

                elif op == "copy_file":
                    dest = intent.output_destination or f"{src_dir}/copy_$FILENAME.pdf"
                    steps.append(PlanStep(
                        step_id=step_counter,
                        tool_name="fs_safe_copy",
                        params={"source": current_input, "destination": dest},
                        description=f"Copy document to '{dest}'.",
                        is_destructive=False
                    ))
                    step_counter += 1
                    current_input = dest

                elif op == "extract_text":
                    steps.append(PlanStep(
                        step_id=step_counter,
                        tool_name="pdf_extract_text",
                        params={"file_path": current_input},
                        description=f"Extract text layer from '{current_input}'.",
                        is_destructive=False
                    ))
                    step_counter += 1

                elif op == "search_files":
                    pat = intent.operation_params.get("pattern", "*.pdf")
                    steps.append(PlanStep(
                        step_id=step_counter,
                        tool_name="fs_search_files",
                        params={"dir_path": src_dir, "pattern": pat, "recursive": True},
                        description=f"Search files matching '{pat}' in '{src_dir}'.",
                        is_destructive=False
                    ))
                    step_counter += 1

        # Scenario B: Batch Compress (e.g. all files > 20MB)
        elif "compress" in intent.pipeline_operations and "merge" not in intent.pipeline_operations:
            out_folder = intent.output_destination or f"{src_dir}/Compressed"
            target_desc = f"files > {intent.min_size_mb}MB" if intent.min_size_mb else "target files"
            steps.append(PlanStep(
                step_id=step_counter,
                tool_name="pdf_compress",
                params={
                    "file_path": intent.target_files[0] if intent.target_files else "$FILTERED_FILES",
                    "output_path": f"{out_folder}/$FILENAME_compressed.pdf",
                    "quality": "medium"
                },
                description=f"Batch compress {target_desc} into '{out_folder}'.",
                is_destructive=False
            ))
            step_counter += 1

        # Scenario C: Pure Merge
        elif intent.intent_type == "MERGE":
            if intent.output_destination and intent.output_destination.lower().endswith(".pdf"):
                out_pdf = intent.output_destination
            elif intent.output_destination:
                out_pdf = f"{intent.output_destination}/merged.pdf"
            else:
                out_pdf = f"{src_dir}/merged.pdf"

            steps.append(PlanStep(
                step_id=step_counter,
                tool_name="pdf_merge",
                params={"file_paths": intent.target_files or ["$SCAN_RESULTS"], "output_path": out_pdf},
                description=f"Merge PDFs into '{out_pdf}'.",
                is_destructive=False
            ))
            step_counter += 1

        # Scenario D: Watermark
        elif intent.intent_type == "WATERMARK":
            wm_text = intent.operation_params.get("watermark_text", "CONFIDENTIAL")
            target = intent.target_files[0] if intent.target_files else "$FIRST_FILE"
            out_pdf = f"{src_dir}/watermarked_{target}"
            steps.append(PlanStep(
                step_id=step_counter,
                tool_name="pdf_watermark",
                params={"file_path": target, "output_path": out_pdf, "text": wm_text},
                description=f"Apply watermark stamp '{wm_text}' to document.",
                is_destructive=False
            ))
            step_counter += 1

        # Scenario E: Extract Text
        elif intent.intent_type == "EXTRACT_TEXT":
            target = intent.target_files[0] if intent.target_files else "$FIRST_FILE"
            steps.append(PlanStep(
                step_id=step_counter,
                tool_name="pdf_extract_text",
                params={"file_path": target},
                description=f"Extract text layer from '{target}'.",
                is_destructive=False
            ))
            step_counter += 1

        # Scenario F: Split PDF
        elif intent.intent_type == "SPLIT":
            target = intent.target_files[0] if intent.target_files else "$FIRST_FILE"
            out_dir = intent.output_destination or f"{src_dir}/Split_Pages"
            steps.append(PlanStep(
                step_id=step_counter,
                tool_name="pdf_split",
                params={"file_path": target, "output_dir": out_dir, "ranges": intent.operation_params.get("ranges")},
                description=f"Split document '{target}' into '{out_dir}'.",
                is_destructive=False
            ))
            step_counter += 1

        # Scenario G: Rotate
        elif intent.intent_type == "ROTATE":
            target = intent.target_files[0] if intent.target_files else "$FIRST_FILE"
            deg = intent.operation_params.get("degrees", 90)
            out_pdf = f"{src_dir}/rotated_{deg}deg.pdf"
            steps.append(PlanStep(
                step_id=step_counter,
                tool_name="pdf_rotate",
                params={"file_path": target, "output_path": out_pdf, "degrees": deg},
                description=f"Rotate '{target}' by {deg} degrees.",
                is_destructive=False
            ))
            step_counter += 1

        # Scenario H: Page Numbers
        elif intent.intent_type in ["PAGE_NUMBERS", "NUMBER"]:
            target = intent.target_files[0] if intent.target_files else "$FIRST_FILE"
            out_pdf = f"{src_dir}/numbered_document.pdf"
            steps.append(PlanStep(
                step_id=step_counter,
                tool_name="pdf_page_numbers",
                params={"file_path": target, "output_path": out_pdf},
                description=f"Add page numbering to '{target}'.",
                is_destructive=False
            ))
            step_counter += 1

        # Scenario I: OCR
        elif intent.intent_type == "OCR":
            target = intent.target_files[0] if intent.target_files else "$FIRST_FILE"
            out_pdf = f"{src_dir}/searchable_document.pdf"
            steps.append(PlanStep(
                step_id=step_counter,
                tool_name="ocr_document",
                params={"input_path": target, "output_path": out_pdf, "language": "eng+ind"},
                description=f"Apply local OCR to generate searchable PDF from '{target}'.",
                is_destructive=False
            ))
            step_counter += 1

        # Scenario J: Office to PDF
        elif intent.intent_type == "CONVERT":
            target = intent.target_files[0] if intent.target_files else "$FIRST_FILE"
            out_dir = intent.output_destination or src_dir
            steps.append(PlanStep(
                step_id=step_counter,
                tool_name="office_convert_to_pdf",
                params={"input_path": target, "output_dir": out_dir},
                description=f"Convert Office document '{target}' to PDF in '{out_dir}'.",
                is_destructive=False
            ))
            step_counter += 1

        # Scenario K: Delete Pages
        elif intent.intent_type == "DELETE_PAGES":
            target = intent.target_files[0] if intent.target_files else "$FIRST_FILE"
            specs = intent.operation_params.get("page_specs", "2")
            pages_to_del = [int(x.strip()) for x in specs.split(",") if x.strip().isdigit()] or [2]
            out_pdf = f"{src_dir}/modified_{target}"
            steps.append(PlanStep(
                step_id=step_counter,
                tool_name="pdf_delete_pages",
                params={"file_path": target, "output_path": out_pdf, "pages_to_delete": pages_to_del},
                description=f"Delete pages {pages_to_del} from '{target}'.",
                is_destructive=False
            ))
            step_counter += 1

        # Scenario L: Extract Pages
        elif intent.intent_type == "EXTRACT_PAGES":
            target = intent.target_files[0] if intent.target_files else "$FIRST_FILE"
            specs = intent.operation_params.get("page_specs", "1")
            pages_to_ext = [int(x.strip()) for x in specs.split(",") if x.strip().isdigit()] or [1]
            out_pdf = f"{src_dir}/extracted_pages_{target}"
            steps.append(PlanStep(
                step_id=step_counter,
                tool_name="pdf_extract_pages",
                params={"file_path": target, "output_path": out_pdf, "pages_to_extract": pages_to_ext},
                description=f"Extract pages {pages_to_ext} from '{target}' into '{out_pdf}'.",
                is_destructive=False
            ))
            step_counter += 1

        # Scenario M: Reorder Pages
        elif intent.intent_type == "REORDER":
            target = intent.target_files[0] if intent.target_files else "$FIRST_FILE"
            out_pdf = f"{src_dir}/reordered_{target}"
            steps.append(PlanStep(
                step_id=step_counter,
                tool_name="pdf_reorder",
                params={"file_path": target, "output_path": out_pdf, "new_order": [1]},
                description=f"Reorder pages of '{target}'.",
                is_destructive=False
            ))
            step_counter += 1

        # Scenario N: PDF to Images
        elif intent.intent_type == "PDF_TO_IMAGES":
            target = intent.target_files[0] if intent.target_files else "$FIRST_FILE"
            out_dir = intent.output_destination or f"{src_dir}/images_output"
            steps.append(PlanStep(
                step_id=step_counter,
                tool_name="pdf_to_images",
                params={"file_path": target, "output_dir": out_dir, "dpi": 150},
                description=f"Render pages of '{target}' to PNG images in '{out_dir}'.",
                is_destructive=False
            ))
            step_counter += 1

        # Scenario O: Images to PDF
        elif intent.intent_type == "IMAGES_TO_PDF":
            out_pdf = f"{src_dir}/assembled_images.pdf"
            steps.append(PlanStep(
                step_id=step_counter,
                tool_name="images_to_pdf",
                params={"image_paths": intent.target_files or ["$SCAN_RESULTS"], "output_path": out_pdf},
                description=f"Assemble images into PDF '{out_pdf}'.",
                is_destructive=False
            ))
            step_counter += 1

        # Scenario P: Search Files
        elif intent.intent_type == "SEARCH_FILES":
            pattern = intent.operation_params.get("pattern", "*.pdf")
            steps.append(PlanStep(
                step_id=step_counter,
                tool_name="fs_search_files",
                params={"dir_path": src_dir, "pattern": pattern, "recursive": True},
                description=f"Search for files matching '{pattern}' in '{src_dir}'.",
                is_destructive=False
            ))
            step_counter += 1

        # Scenario Q: Create Directory
        elif intent.intent_type == "CREATE_DIR":
            dir_to_make = intent.output_destination or f"{src_dir}/New_Folder"
            steps.append(PlanStep(
                step_id=step_counter,
                tool_name="fs_create_dir",
                params={"dir_path": dir_to_make},
                description=f"Create directory '{dir_to_make}'.",
                is_destructive=False
            ))
            step_counter += 1

        # Scenario R: Rename File
        elif intent.intent_type == "RENAME_FILE":
            target = intent.target_files[0] if intent.target_files else "$FIRST_FILE"
            new_n = intent.operation_params.get("new_name", "renamed.pdf")
            steps.append(PlanStep(
                step_id=step_counter,
                tool_name="fs_rename_file",
                params={"source": target, "new_name": new_n, "allow_destructive": False},
                description=f"Rename '{target}' to '{new_n}'.",
                is_destructive=True
            ))
            step_counter += 1

        # Scenario S: Recycle / Delete File
        elif intent.intent_type == "SAFE_RECYCLE":
            target = intent.target_files[0] if intent.target_files else "$FIRST_FILE"
            steps.append(PlanStep(
                step_id=step_counter,
                tool_name="fs_safe_recycle",
                params={"target": target, "allow_destructive": False},
                description=f"Move '{target}' safely to system Recycle Bin.",
                is_destructive=True
            ))
            step_counter += 1

        # Scenario T: Move File
        elif intent.intent_type in ["MOVE_FILE", "MOVE"]:
            target = intent.target_files[0] if intent.target_files else "$FIRST_FILE"
            dest = intent.output_destination or f"{src_dir}/moved_{target}"
            steps.append(PlanStep(
                step_id=step_counter,
                tool_name="fs_safe_move",
                params={"source": target, "destination": dest, "allow_destructive": False},
                description=f"Move '{target}' to '{dest}'.",
                is_destructive=True
            ))
            step_counter += 1

        # Scenario U: Copy File
        elif intent.intent_type in ["COPY_FILE", "COPY"]:
            target = intent.target_files[0] if intent.target_files else "$FIRST_FILE"
            dest = intent.output_destination or f"{src_dir}/copy_{target}"
            steps.append(PlanStep(
                step_id=step_counter,
                tool_name="fs_safe_copy",
                params={"source": target, "destination": dest},
                description=f"Copy '{target}' to '{dest}'.",
                is_destructive=False
            ))
            step_counter += 1

        return cls.validate_and_build(intent.raw_prompt, steps)

    @classmethod
    def validate_and_build(cls, prompt_summary: str, steps: List[PlanStep]) -> ExecutionPlan:
        """
        Validates tools and inspects for destructive actions requiring human gate.
        """
        destructive_count = 0
        for step in steps:
            tool_def = tool_registry.get_tool(step.tool_name)
            if tool_def and tool_def.action_class == ActionClass.DESTRUCTIVE:
                step.is_destructive = True
                destructive_count += 1

        summary = prompt_summary or "Custom Document Workflow Plan"
        if not steps:
            summary = f"Tidak dapat membuat rencana langkah otomatis untuk: '{prompt_summary}'. Periksa instruksi atau pilih salah satu contoh rekomendasi."

        return ExecutionPlan(
            summary=summary,
            steps=steps,
            requires_confirmation=(destructive_count > 0),
            destructive_operations_count=destructive_count,
            estimated_files_affected=len(steps)
        )
