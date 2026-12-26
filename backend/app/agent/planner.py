"""
ZEROo Local Document Agent — Execution Plan Generator & DAG Validator
"""

import re
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field

from backend.app.agent.intent_parser import ParsedIntent
from backend.app.agent.tool_registry import tool_registry
from backend.app.core.file_types import IMAGES, OFFICE, PDF
from backend.app.engine.pdf.pymupdf_engine import DEFAULT_NUMBER_FORMAT, DEFAULT_WATERMARK
from backend.app.engine.base import ActionClass

# Slots the orchestrator fills in while the plan runs.
EACH_FILE = "$EACH_FILE"        # the step runs once for every matching file
SCAN_RESULTS = "$SCAN_RESULTS"  # the step runs once with all matching files
# In output paths: $FILENAME is the name without extension, $BASENAME the full name.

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
    files: Optional[List[str]] = None  # files the plan will process, when known

class ExecutionPlanner:
    """
    Transforms parsed human intent into a verifiable, ordered execution plan.
    """

    @staticmethod
    def _inside(folder: str, path: str) -> str:
        """A relative path in the instruction belongs to the working folder."""
        return path if folder in ("", ".") or Path(path).is_absolute() else f"{folder}/{path}"

    @classmethod
    def generate_plan(cls, intent: ParsedIntent, source_dir_default: str = ".") -> ExecutionPlan:
        steps: List[PlanStep] = []
        # "Folder ini" is the folder the user works in, not the folder of the program.
        here = intent.source_dir in (None, "", ".")
        src_dir = source_dir_default if here else cls._inside(source_dir_default, intent.source_dir)
        targets = [cls._inside(src_dir, f) for f in intent.target_files]
        which = ", ".join(f"“{Path(f).name}”" for f in targets) or "setiap berkas"
        dest = cls._inside(src_dir, intent.output_destination) if intent.output_destination else None
        dest_is_file = bool(dest) and Path(dest).suffix.lower() in PDF | IMAGES | OFFICE
        out_dir_for_files = src_dir if dest_is_file or not dest else dest

        def shown(path: str) -> str:
            """A path as the user reads it, without the slots."""
            return "folder ini" if path == "." else "“" + re.sub(r"\$(FILENAME|BASENAME)", "(nama asli)", path) + "”"

        def output(name: str, is_last: bool = True) -> str:
            """Where a step saves its PDF: the place the user asked for, else the working folder."""
            if not is_last:
                return f"{src_dir}/{name}"
            return dest if dest_is_file else f"{out_dir_for_files}/{name}"

        step_counter = 1

        if intent.intent_type == "GENERAL_QUERY":
            return cls.validate_and_build(intent.raw_prompt, [])

        # 1. Pipeline: List & Filter files if source_dir is used
        if not targets:
            steps.append(PlanStep(
                step_id=step_counter,
                tool_name="fs_list_dir",
                params={"dir_path": src_dir, "recursive": False},
                description=f"Cari dokumen yang cocok di {shown(src_dir)}.",
                is_destructive=False
            ))
            step_counter += 1

        # 2. Operations sequence
        # Multi-operation Pipeline Chaining (e.g. merge + compress, merge + watermark, watermark + compress, etc.)
        if len(intent.pipeline_operations) > 1:
            ops = intent.pipeline_operations

            for idx, op in enumerate(ops):
                is_last = (idx == len(ops) - 1)

                if op == "merge":
                    merged_dest = output("combined_document.pdf", is_last)
                    steps.append(PlanStep(
                        step_id=step_counter,
                        tool_name="pdf_merge",
                        params={"file_paths": targets if targets and idx == 0 else [SCAN_RESULTS], "output_path": merged_dest},
                        description="Gabungkan semua PDF menjadi satu dokumen.",
                        is_destructive=False
                    ))
                    step_counter += 1

                elif op == "compress":
                    name = "combined_compressed.pdf" if "merge" in ops[:idx] else "$FILENAME_compressed.pdf"
                    compressed_dest = output(name, is_last)

                    steps.append(PlanStep(
                        step_id=step_counter,
                        tool_name="pdf_compress",
                        params={"file_path": EACH_FILE, "output_path": compressed_dest, "quality": "medium"},
                        description=f"Kompres dokumen, simpan sebagai {shown(compressed_dest)}.",
                        is_destructive=False
                    ))
                    step_counter += 1

                elif op == "watermark":
                    wm_text = intent.operation_params.get("watermark_text", DEFAULT_WATERMARK)
                    out_pdf = output("watermarked_$FILENAME.pdf", is_last)

                    steps.append(PlanStep(
                        step_id=step_counter,
                        tool_name="pdf_watermark",
                        params={"file_path": EACH_FILE, "output_path": out_pdf, "text": wm_text},
                        description=f"Beri watermark “{wm_text}” ke {which}.",
                        is_destructive=False
                    ))
                    step_counter += 1

                elif op == "page_numbers":
                    fmt = intent.operation_params.get("format_str", DEFAULT_NUMBER_FORMAT)
                    out_pdf = output("numbered_$FILENAME.pdf", is_last)

                    steps.append(PlanStep(
                        step_id=step_counter,
                        tool_name="pdf_page_numbers",
                        params={"file_path": EACH_FILE, "output_path": out_pdf, "format_str": fmt},
                        description=f"Beri nomor halaman ke {which}.",
                        is_destructive=False
                    ))
                    step_counter += 1

                elif op == "rotate":
                    deg = intent.operation_params.get("degrees", 90)
                    out_pdf = output(f"rotated_{deg}deg_$FILENAME.pdf", is_last)

                    steps.append(PlanStep(
                        step_id=step_counter,
                        tool_name="pdf_rotate",
                        params={"file_path": EACH_FILE, "output_path": out_pdf, "degrees": deg},
                        description=f"Putar {which} sebesar {deg} derajat.",
                        is_destructive=False
                    ))
                    step_counter += 1

                elif op == "convert":
                    out_dir = out_dir_for_files
                    steps.append(PlanStep(
                        step_id=step_counter,
                        tool_name="office_convert_to_pdf",
                        params={"input_path": EACH_FILE, "output_dir": out_dir},
                        description=f"Ubah {which} menjadi PDF.",
                        is_destructive=False
                    ))
                    step_counter += 1

                elif op == "ocr":
                    out_pdf = output("searchable_$FILENAME.pdf", is_last)
                    steps.append(PlanStep(
                        step_id=step_counter,
                        tool_name="ocr_document",
                        params={"input_path": EACH_FILE, "output_path": out_pdf, "language": "eng+ind"},
                        description=f"Kenali teks {which} dengan OCR.",
                        is_destructive=False
                    ))
                    step_counter += 1

                elif op == "split":
                    out_dir = dest or f"{src_dir}/Split_Pages"
                    steps.append(PlanStep(
                        step_id=step_counter,
                        tool_name="pdf_split",
                        params={"file_path": EACH_FILE, "output_dir": out_dir, "ranges": intent.operation_params.get("ranges")},
                        description=f"Pisahkan {which} ke folder {shown(out_dir)}.",
                        is_destructive=False
                    ))
                    step_counter += 1

                elif op == "pdf_to_images":
                    out_dir = dest or f"{src_dir}/images_output"
                    steps.append(PlanStep(
                        step_id=step_counter,
                        tool_name="pdf_to_images",
                        params={"file_path": EACH_FILE, "output_dir": out_dir, "dpi": 150},
                        description=f"Ubah halaman {which} menjadi gambar PNG di folder {shown(out_dir)}.",
                        is_destructive=False
                    ))
                    step_counter += 1

                elif op == "delete_pages":
                    specs = intent.operation_params.get("page_specs", "2")
                    pages_to_del = [int(x.strip()) for x in specs.split(",") if x.strip().isdigit()] or [2]
                    out_pdf = output("modified_$FILENAME.pdf", is_last)
                    steps.append(PlanStep(
                        step_id=step_counter,
                        tool_name="pdf_delete_pages",
                        params={"file_path": EACH_FILE, "output_path": out_pdf, "pages_to_delete": pages_to_del},
                        description=f"Hapus halaman {', '.join(map(str, pages_to_del))} dari {which}.",
                        is_destructive=False
                    ))
                    step_counter += 1

                elif op == "extract_pages":
                    specs = intent.operation_params.get("page_specs", "1")
                    pages_to_ext = [int(x.strip()) for x in specs.split(",") if x.strip().isdigit()] or [1]
                    out_pdf = output("extracted_$FILENAME.pdf", is_last)
                    steps.append(PlanStep(
                        step_id=step_counter,
                        tool_name="pdf_extract_pages",
                        params={"file_path": EACH_FILE, "output_path": out_pdf, "pages_to_extract": pages_to_ext},
                        description=f"Ambil halaman {', '.join(map(str, pages_to_ext))} dari {which}.",
                        is_destructive=False
                    ))
                    step_counter += 1

                elif op == "move_file":
                    to = output("$BASENAME" if dest else "moved_$BASENAME")
                    steps.append(PlanStep(
                        step_id=step_counter,
                        tool_name="fs_safe_move",
                        params={"source": EACH_FILE, "destination": to, "allow_destructive": False},
                        description=f"Pindahkan {which} ke {shown(to)}.",
                        is_destructive=True
                    ))
                    step_counter += 1

                elif op == "copy_file":
                    to = output("$BASENAME" if dest else "copy_$BASENAME")
                    steps.append(PlanStep(
                        step_id=step_counter,
                        tool_name="fs_safe_copy",
                        params={"source": EACH_FILE, "destination": to},
                        description=f"Salin {which} ke {shown(to)}.",
                        is_destructive=False
                    ))
                    step_counter += 1

                elif op == "extract_text":
                    steps.append(PlanStep(
                        step_id=step_counter,
                        tool_name="pdf_extract_text",
                        params={"file_path": EACH_FILE},
                        description=f"Ambil teks dari {which}.",
                        is_destructive=False
                    ))
                    step_counter += 1

                elif op == "search_files":
                    pat = intent.operation_params.get("pattern", "*.pdf")
                    steps.append(PlanStep(
                        step_id=step_counter,
                        tool_name="fs_search_files",
                        params={"dir_path": src_dir, "pattern": pat, "recursive": True},
                        description=f"Cari berkas “{pat}” di {shown(src_dir)}.",
                        is_destructive=False
                    ))
                    step_counter += 1

        # Scenario B: Batch Compress (e.g. all files > 20MB)
        elif "compress" in intent.pipeline_operations and "merge" not in intent.pipeline_operations:
            out_folder = out_dir_for_files if dest and not dest_is_file else f"{src_dir}/Compressed"
            larger = f" yang lebih dari {intent.min_size_mb:g} MB" if intent.min_size_mb else ""
            steps.append(PlanStep(
                step_id=step_counter,
                tool_name="pdf_compress",
                params={
                    "file_path": EACH_FILE,
                    "output_path": dest if dest_is_file else f"{out_folder}/$FILENAME_compressed.pdf",
                    "quality": "medium"
                },
                description=f"Kompres {which}{larger}, simpan di folder {shown(out_folder)}.",
                is_destructive=False
            ))
            step_counter += 1

        # Scenario C: Pure Merge
        elif intent.intent_type == "MERGE":
            out_pdf = output("merged.pdf")
            steps.append(PlanStep(
                step_id=step_counter,
                tool_name="pdf_merge",
                params={"file_paths": targets or [SCAN_RESULTS], "output_path": out_pdf},
                description=f"Gabungkan semua PDF menjadi {shown(out_pdf)}.",
                is_destructive=False
            ))
            step_counter += 1

        # Scenario D: Watermark
        elif intent.intent_type == "WATERMARK":
            wm_text = intent.operation_params.get("watermark_text", DEFAULT_WATERMARK)
            out_pdf = output("watermarked_$FILENAME.pdf")
            steps.append(PlanStep(
                step_id=step_counter,
                tool_name="pdf_watermark",
                params={"file_path": EACH_FILE, "output_path": out_pdf, "text": wm_text},
                description=f"Beri watermark “{wm_text}” ke {which}.",
                is_destructive=False
            ))
            step_counter += 1

        # Scenario E: Extract Text
        elif intent.intent_type == "EXTRACT_TEXT":
            steps.append(PlanStep(
                step_id=step_counter,
                tool_name="pdf_extract_text",
                params={"file_path": EACH_FILE},
                description=f"Ambil teks dari {which}.",
                is_destructive=False
            ))
            step_counter += 1

        # Scenario F: Split PDF
        elif intent.intent_type == "SPLIT":
            out_dir = dest or f"{src_dir}/Split_Pages"
            steps.append(PlanStep(
                step_id=step_counter,
                tool_name="pdf_split",
                params={"file_path": EACH_FILE, "output_dir": out_dir, "ranges": intent.operation_params.get("ranges")},
                description=f"Pisahkan {which} ke folder {shown(out_dir)}.",
                is_destructive=False
            ))
            step_counter += 1

        # Scenario G: Rotate
        elif intent.intent_type == "ROTATE":
            deg = intent.operation_params.get("degrees", 90)
            out_pdf = output(f"rotated_{deg}deg_$FILENAME.pdf")
            steps.append(PlanStep(
                step_id=step_counter,
                tool_name="pdf_rotate",
                params={"file_path": EACH_FILE, "output_path": out_pdf, "degrees": deg},
                description=f"Putar {which} sebesar {deg} derajat.",
                is_destructive=False
            ))
            step_counter += 1

        # Scenario H: Page Numbers
        elif intent.intent_type in ["PAGE_NUMBERS", "NUMBER"]:
            out_pdf = output("numbered_$FILENAME.pdf")
            steps.append(PlanStep(
                step_id=step_counter,
                tool_name="pdf_page_numbers",
                params={"file_path": EACH_FILE, "output_path": out_pdf},
                description=f"Beri nomor halaman ke {which}.",
                is_destructive=False
            ))
            step_counter += 1

        # Scenario I: OCR
        elif intent.intent_type == "OCR":
            out_pdf = output("searchable_$FILENAME.pdf")
            steps.append(PlanStep(
                step_id=step_counter,
                tool_name="ocr_document",
                params={"input_path": EACH_FILE, "output_path": out_pdf, "language": "eng+ind"},
                description=f"Kenali teks {which} dengan OCR.",
                is_destructive=False
            ))
            step_counter += 1

        # Scenario J: Office to PDF
        elif intent.intent_type == "CONVERT":
            out_dir = out_dir_for_files
            steps.append(PlanStep(
                step_id=step_counter,
                tool_name="office_convert_to_pdf",
                params={"input_path": EACH_FILE, "output_dir": out_dir},
                description=f"Ubah {which} menjadi PDF di {shown(out_dir)}.",
                is_destructive=False
            ))
            step_counter += 1

        # Scenario K: Delete Pages
        elif intent.intent_type == "DELETE_PAGES":
            specs = intent.operation_params.get("page_specs", "2")
            pages_to_del = [int(x.strip()) for x in specs.split(",") if x.strip().isdigit()] or [2]
            out_pdf = output("modified_$FILENAME.pdf")
            steps.append(PlanStep(
                step_id=step_counter,
                tool_name="pdf_delete_pages",
                params={"file_path": EACH_FILE, "output_path": out_pdf, "pages_to_delete": pages_to_del},
                description=f"Hapus halaman {', '.join(map(str, pages_to_del))} dari {which}.",
                is_destructive=False
            ))
            step_counter += 1

        # Scenario L: Extract Pages
        elif intent.intent_type == "EXTRACT_PAGES":
            specs = intent.operation_params.get("page_specs", "1")
            pages_to_ext = [int(x.strip()) for x in specs.split(",") if x.strip().isdigit()] or [1]
            out_pdf = output("extracted_pages_$FILENAME.pdf")
            steps.append(PlanStep(
                step_id=step_counter,
                tool_name="pdf_extract_pages",
                params={"file_path": EACH_FILE, "output_path": out_pdf, "pages_to_extract": pages_to_ext},
                description=f"Ambil halaman {', '.join(map(str, pages_to_ext))} dari {which}.",
                is_destructive=False
            ))
            step_counter += 1

        # Scenario M: Reorder Pages
        elif intent.intent_type == "REORDER":
            out_pdf = output("reordered_$FILENAME.pdf")
            steps.append(PlanStep(
                step_id=step_counter,
                tool_name="pdf_reorder",
                params={"file_path": EACH_FILE, "output_path": out_pdf, "new_order": [1]},
                description=f"Susun ulang halaman {which} dari belakang ke depan.",
                is_destructive=False
            ))
            step_counter += 1

        # Scenario N: PDF to Images
        elif intent.intent_type == "PDF_TO_IMAGES":
            out_dir = dest or f"{src_dir}/images_output"
            steps.append(PlanStep(
                step_id=step_counter,
                tool_name="pdf_to_images",
                params={"file_path": EACH_FILE, "output_dir": out_dir, "dpi": 150},
                description=f"Ubah halaman {which} menjadi gambar PNG di folder {shown(out_dir)}.",
                is_destructive=False
            ))
            step_counter += 1

        # Scenario O: Images to PDF
        elif intent.intent_type == "IMAGES_TO_PDF":
            out_pdf = output("assembled_images.pdf")
            steps.append(PlanStep(
                step_id=step_counter,
                tool_name="images_to_pdf",
                params={"image_paths": targets or [SCAN_RESULTS], "output_path": out_pdf},
                description=f"Gabungkan gambar menjadi {shown(out_pdf)}.",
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
                description=f"Cari berkas “{pattern}” di {shown(src_dir)}.",
                is_destructive=False
            ))
            step_counter += 1

        # Scenario Q: Create Directory
        elif intent.intent_type == "CREATE_DIR":
            dir_to_make = dest or f"{src_dir}/New_Folder"
            steps.append(PlanStep(
                step_id=step_counter,
                tool_name="fs_create_dir",
                params={"dir_path": dir_to_make},
                description=f"Buat folder {shown(dir_to_make)}.",
                is_destructive=False
            ))
            step_counter += 1

        # Scenario R: Rename File
        elif intent.intent_type == "RENAME_FILE":
            new_n = intent.operation_params.get("new_name", "renamed.pdf")
            steps.append(PlanStep(
                step_id=step_counter,
                tool_name="fs_rename_file",
                params={"source": EACH_FILE, "new_name": new_n, "allow_destructive": False},
                description=f"Ganti nama {which} menjadi “{new_n}”.",
                is_destructive=True
            ))
            step_counter += 1

        # Scenario S: Recycle / Delete File
        elif intent.intent_type == "SAFE_RECYCLE":
            steps.append(PlanStep(
                step_id=step_counter,
                tool_name="fs_safe_recycle",
                params={"target": EACH_FILE, "allow_destructive": False},
                description=f"Pindahkan {which} ke Recycle Bin.",
                is_destructive=True
            ))
            step_counter += 1

        # Scenario T: Move File
        elif intent.intent_type in ["MOVE_FILE", "MOVE"]:
            to = output("$BASENAME" if dest else "moved_$BASENAME")
            steps.append(PlanStep(
                step_id=step_counter,
                tool_name="fs_safe_move",
                params={"source": EACH_FILE, "destination": to, "allow_destructive": False},
                description=f"Pindahkan {which} ke {shown(to)}.",
                is_destructive=True
            ))
            step_counter += 1

        # Scenario U: Copy File
        elif intent.intent_type in ["COPY_FILE", "COPY"]:
            to = output("$BASENAME" if dest else "copy_$BASENAME")
            steps.append(PlanStep(
                step_id=step_counter,
                tool_name="fs_safe_copy",
                params={"source": EACH_FILE, "destination": to},
                description=f"Salin {which} ke {shown(to)}.",
                is_destructive=False
            ))
            step_counter += 1

        plan = cls.validate_and_build(intent.raw_prompt, steps)
        if targets:
            plan.files = targets
            plan.estimated_files_affected = len(targets)
        return plan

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

        summary = prompt_summary or "Rencana kerja"
        if not steps:
            summary = f"Instruksi “{prompt_summary}” belum dikenali. Tulis dengan kata lain, atau pilih salah satu contoh perintah."

        return ExecutionPlan(
            summary=summary,
            steps=steps,
            requires_confirmation=(destructive_count > 0),
            destructive_operations_count=destructive_count,
            estimated_files_affected=len(steps)
        )
