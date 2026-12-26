"""
Comprehensive Test Suite for Agent Orchestration & Natural Language Workflow (Phase 5 & 6 Gate)
"""

import pytest
from pathlib import Path
import pymupdf as fitz

from backend.app.core.config import settings
from backend.app.agent.intent_parser import IntentParser
from backend.app.agent.planner import ExecutionPlanner
from backend.app.agent.orchestrator import AgentOrchestrator
from backend.app.engine.pdf.verifier import PDFVerifier

@pytest.fixture(autouse=True)
def setup_sandbox(tmp_path):
    settings.add_allowed_root(tmp_path)

@pytest.fixture
def agent_workspace(tmp_path) -> Path:
    work_dir = tmp_path / "workspace"
    work_dir.mkdir()
    settings.add_allowed_root(work_dir)

    # Create 3 sample PDFs: docA (1 page), docB (2 pages), docC (1 page)
    for name, pages in [("docA.pdf", 1), ("docB.pdf", 2), ("docC.pdf", 1)]:
        doc = fitz.open()
        for i in range(pages):
            page = doc.new_page()
            page.insert_text(fitz.Point(50, 100), f"Content of {name} p{i+1}")
        doc.save(str(work_dir / name))
        doc.close()

    return work_dir

def test_intent_parser_indonesian_merge_compress():
    prompt = "Gabungkan semua PDF di folder ini, urutkan berdasarkan nama file, kemudian kompres hasilnya."
    intent = IntentParser.parse(prompt)

    assert "merge" in intent.pipeline_operations
    assert "compress" in intent.pipeline_operations
    assert intent.sort_by == "name"
    assert intent.source_dir == "."

def test_intent_parser_size_filter_and_destination():
    prompt = "Cari semua PDF lebih dari 20 MB, kompres, dan simpan hasilnya ke folder Compressed."
    intent = IntentParser.parse(prompt)

    assert intent.min_size_mb == 20.0
    assert intent.output_destination == "Compressed"
    assert "compress" in intent.pipeline_operations

def test_planner_generation_and_safety_classification():
    prompt = "Gabungkan semua PDF di folder ini dan kompres hasilnya."
    intent = IntentParser.parse(prompt)
    plan = ExecutionPlanner.generate_plan(intent, source_dir_default="./test")

    assert len(plan.steps) >= 3
    tool_names = [s.tool_name for s in plan.steps]
    assert "fs_list_dir" in tool_names
    assert "pdf_merge" in tool_names
    assert "pdf_compress" in tool_names
    assert plan.requires_confirmation is False

def test_orchestrator_end_to_end_merge_compress_workflow(agent_workspace):
    orchestrator = AgentOrchestrator()
    prompt = f"Gabungkan semua PDF di folder '{agent_workspace}' dan kompres hasilnya."
    
    intent = IntentParser.parse(prompt)
    plan = ExecutionPlanner.generate_plan(intent, source_dir_default=str(agent_workspace))

    report = orchestrator.execute_plan(plan, intent=intent, confirmed=True)

    assert report["status"] == "COMPLETED"
    final_output = Path(report["final_output"])
    assert final_output.exists()
    
    # 1 + 2 + 1 = 4 total pages verified
    readable, count = PDFVerifier.verify_readable(final_output)
    assert readable is True
    assert count == 4

def test_orchestrator_destructive_confirmation_gate(agent_workspace):
    orchestrator = AgentOrchestrator()
    # Plan containing a destructive step (e.g. fs_safe_move)
    from backend.app.agent.planner import PlanStep
    destructive_step = PlanStep(
        step_id=1,
        tool_name="fs_safe_move",
        params={
            "source": str(agent_workspace / "docA.pdf"),
            "destination": str(agent_workspace / "moved_docA.pdf")
        },
        description="Move docA to moved_docA",
        is_destructive=True
    )
    plan = ExecutionPlanner.validate_and_build("Move file", [destructive_step])
    assert plan.requires_confirmation is True

    # Without confirmation -> must be halted with AWAITING_CONFIRMATION
    res_halted = orchestrator.execute_plan(plan, confirmed=False)
    assert res_halted["status"] == "AWAITING_CONFIRMATION"
    assert (agent_workspace / "docA.pdf").exists()

    # With confirmation -> succeeds
    res_confirmed = orchestrator.execute_plan(plan, confirmed=True)
    assert res_confirmed["status"] == "COMPLETED"
    assert (agent_workspace / "moved_docA.pdf").exists()

def test_intent_parser_additional_actions():
    # Page numbers
    i1 = IntentParser.parse("Beri nomor halaman pada semua PDF di folder ini.")
    assert i1.intent_type == "PAGE_NUMBERS"

    # Convert DOCX
    i2 = IntentParser.parse("Ubah dokumen document.docx ke PDF.")
    assert i2.intent_type == "CONVERT"
    assert "document.docx" in i2.target_files

    # Delete pages
    i3 = IntentParser.parse("Hapus halaman 2, 4 dari document.pdf")
    assert i3.intent_type == "DELETE_PAGES"

    # Extract pages
    i4 = IntentParser.parse("Ekstrak halaman 1, 3 dari document.pdf")
    assert i4.intent_type == "EXTRACT_PAGES"

    # Search
    i5 = IntentParser.parse("Cari file 'laporan' di folder ini")
    assert i5.intent_type == "SEARCH_FILES"
    assert i5.operation_params["pattern"] == "laporan"

    # Create dir
    i6 = IntentParser.parse("Buat folder baru simpan ke 'Arsip'")
    assert i6.intent_type == "CREATE_DIR"
    assert i6.output_destination == "Arsip"

def test_orchestrator_watermark_and_page_numbers_workflows(agent_workspace):
    orchestrator = AgentOrchestrator()

    # Watermark workflow
    p_wm = f"Beri watermark 'RAHASIA' ke semua dokumen di folder '{agent_workspace}'."
    intent_wm = IntentParser.parse(p_wm)
    plan_wm = ExecutionPlanner.generate_plan(intent_wm, source_dir_default=str(agent_workspace))
    rep_wm = orchestrator.execute_plan(plan_wm, intent=intent_wm, confirmed=True)
    assert rep_wm["status"] == "COMPLETED"
    assert Path(rep_wm["final_output"]).exists()

    # Page numbers workflow
    p_pn = f"Beri nomor halaman pada semua PDF di folder '{agent_workspace}'."
    intent_pn = IntentParser.parse(p_pn)
    plan_pn = ExecutionPlanner.generate_plan(intent_pn, source_dir_default=str(agent_workspace))
    rep_pn = orchestrator.execute_plan(plan_pn, intent=intent_pn, confirmed=True)
    assert rep_pn["status"] == "COMPLETED"
    assert Path(rep_pn["final_output"]).exists()

def test_orchestrator_arbitrary_pipeline_merge_watermark(agent_workspace):
    orchestrator = AgentOrchestrator()
    prompt = f"Gabungkan semua PDF di folder '{agent_workspace}' lalu beri watermark 'DRAFT'."
    intent = IntentParser.parse(prompt)
    assert "merge" in intent.pipeline_operations
    assert "watermark" in intent.pipeline_operations

    plan = ExecutionPlanner.generate_plan(intent, source_dir_default=str(agent_workspace))
    tools = [s.tool_name for s in plan.steps]
    assert "pdf_merge" in tools
    assert "pdf_watermark" in tools

    rep = orchestrator.execute_plan(plan, intent=intent, confirmed=True)
    assert rep["status"] == "COMPLETED"
    final_output = Path(rep["final_output"])
    assert final_output.exists()
    readable, count = PDFVerifier.verify_readable(final_output)
    assert readable is True
    assert count == 4

def test_intent_parser_destination_file_excluded_from_targets():
    prompt = "Gabungkan docA.pdf dan docB.pdf lalu simpan ke hasil.pdf"
    intent = IntentParser.parse(prompt)
    assert "hasil.pdf" not in intent.target_files
    assert intent.target_files == ["docA.pdf", "docB.pdf"]
    assert intent.output_destination == "hasil.pdf"

    plan = ExecutionPlanner.generate_plan(intent)
    merge_step = next(s for s in plan.steps if s.tool_name == "pdf_merge")
    assert merge_step.params["output_path"] == "hasil.pdf"
    assert "hasil.pdf" not in merge_step.params["file_paths"]

def test_intent_parser_and_planner_move_and_copy():
    # Move
    i_move = IntentParser.parse("Pindahkan file laporan.pdf ke folder Arsip")
    assert i_move.intent_type == "MOVE_FILE"
    plan_move = ExecutionPlanner.generate_plan(i_move)
    assert any(s.tool_name == "fs_safe_move" for s in plan_move.steps)
    assert plan_move.requires_confirmation is True

    # Copy
    i_copy = IntentParser.parse("Salin file data.pdf ke folder Backup")
    assert i_copy.intent_type == "COPY_FILE"
    plan_copy = ExecutionPlanner.generate_plan(i_copy)
    assert any(s.tool_name == "fs_safe_copy" for s in plan_copy.steps)
    assert plan_copy.requires_confirmation is False

def test_pdf_delete_pages_out_of_bounds_validation(agent_workspace):
    from backend.app.engine.pdf.pymupdf_engine import pdf_engine
    from backend.app.core.exceptions import ToolExecutionError
    doc_path = agent_workspace / "docA.pdf"
    out_path = agent_workspace / "docA_del.pdf"

    with pytest.raises(ToolExecutionError, match="out of range"):
        pdf_engine.delete_pages(doc_path, out_path, [99])

def test_pdf_verifier_leading_bytes_compliance(agent_workspace):
    doc_path = agent_workspace / "docA.pdf"
    content = doc_path.read_bytes()
    bom_pdf = agent_workspace / "docA_bom.pdf"
    # PDF with leading comment line per ISO 32000-1
    bom_pdf.write_bytes(b"%PDF comment\n\n" + content)
    readable, count = PDFVerifier.verify_readable(bom_pdf)
    assert readable is True
    assert count == 1

