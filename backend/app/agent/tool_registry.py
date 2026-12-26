"""
ZEROo Local Document Agent — Deterministic Tool Registry & Schema Dispatcher
"""

from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple, Type
from pydantic import BaseModel, Field

from backend.app.core.exceptions import PermissionDeniedError, ToolExecutionError
from backend.app.engine.base import ActionClass, ToolResult
from backend.app.engine.filesystem.fs_engine import fs_engine
from backend.app.engine.ocr.ocr_engine import ocr_engine
from backend.app.engine.office.office_converter import office_converter
from backend.app.engine.pdf.pymupdf_engine import DEFAULT_NUMBER_FORMAT, pdf_engine
from backend.app.privacy.audit_logger import audit_logger

NOT_LOGGED = {"fs_list_dir", "fs_inspect_file"}  # looking at files is not an operation

# --- Pydantic Parameter Schemas ---

class MergeParams(BaseModel):
    file_paths: List[str] = Field(..., description="Ordered list of PDF paths to merge")
    output_path: str = Field(..., description="Destination path for merged PDF")

class SplitParams(BaseModel):
    file_path: str = Field(..., description="Target PDF to split")
    output_dir: str = Field(..., description="Output directory for split parts")
    ranges: Optional[List[Tuple[int, int]]] = Field(None, description="List of (start, end) 1-indexed page tuples")

class CompressParams(BaseModel):
    file_path: str = Field(..., description="Target PDF to compress")
    output_path: str = Field(..., description="Destination path for compressed PDF")
    quality: str = Field("medium", description="Compression level: high, medium, low")

class RotateParams(BaseModel):
    file_path: str = Field(..., description="Target PDF to rotate")
    output_path: str = Field(..., description="Destination path for rotated PDF")
    degrees: int = Field(90, description="Angle: 90, 180, 270")
    pages: Optional[List[int]] = Field(None, description="1-indexed page numbers to rotate")

class ReorderParams(BaseModel):
    file_path: str = Field(..., description="Target PDF to reorder")
    output_path: str = Field(..., description="Destination path")
    new_order: List[int] = Field(..., description="Permutation of 1-indexed page numbers")

class DeletePagesParams(BaseModel):
    file_path: str = Field(..., description="Target PDF")
    output_path: str = Field(..., description="Destination path")
    pages_to_delete: List[int] = Field(..., description="1-indexed pages to remove")

class ExtractPagesParams(BaseModel):
    file_path: str = Field(..., description="Target PDF")
    output_path: str = Field(..., description="Destination path")
    pages_to_extract: List[int] = Field(..., description="1-indexed pages to extract")

class WatermarkParams(BaseModel):
    file_path: str = Field(..., description="Target PDF")
    output_path: str = Field(..., description="Destination path")
    text: str = Field(..., description="Watermark text stamp")
    opacity: float = Field(0.3, description="Opacity from 0.0 to 1.0")
    font_size: float = Field(36.0, description="Font size")

class PageNumbersParams(BaseModel):
    file_path: str = Field(..., description="Target PDF")
    output_path: str = Field(..., description="Destination path")
    format_str: str = Field(DEFAULT_NUMBER_FORMAT, description="Format template")

class MetadataParams(BaseModel):
    file_path: str = Field(..., description="Target PDF")
    output_path: str = Field(..., description="Destination path")
    metadata: Dict[str, str] = Field(..., description="Metadata key-value pairs (title, author, etc.)")

class PdfToImagesParams(BaseModel):
    file_path: str = Field(..., description="Target PDF")
    output_dir: str = Field(..., description="Destination directory for images")
    dpi: int = Field(150, description="Rendering resolution DPI")
    fmt: str = Field("png", description="Image format: png, jpg")

class ImagesToPdfParams(BaseModel):
    image_paths: List[str] = Field(..., description="Ordered list of image paths")
    output_path: str = Field(..., description="Destination path for PDF")

class ExtractTextParams(BaseModel):
    file_path: str = Field(..., description="Target PDF")

class ListDirParams(BaseModel):
    dir_path: str = Field(..., description="Directory to list")
    recursive: bool = Field(False, description="Scan subfolders")
    max_depth: int = Field(3, description="Maximum folder depth")

class SafeCopyParams(BaseModel):
    source: str = Field(..., description="Source file")
    destination: str = Field(..., description="Destination file")

class SafeMoveParams(BaseModel):
    source: str = Field(..., description="Source file")
    destination: str = Field(..., description="Destination file")
    allow_destructive: bool = Field(False, description="Must be confirmed true by human")

class SafeRecycleParams(BaseModel):
    target: str = Field(..., description="File to send to Recycle Bin")
    allow_destructive: bool = Field(False, description="Must be confirmed true by human")

class SearchFilesParams(BaseModel):
    dir_path: str = Field(..., description="Directory to search")
    pattern: str = Field(..., description="Filename pattern or substring")
    recursive: bool = Field(True, description="Search subdirectories")

class InspectFileParams(BaseModel):
    file_path: str = Field(..., description="Target file to inspect")

class CreateDirParams(BaseModel):
    dir_path: str = Field(..., description="Path of directory to create")

class RenameFileParams(BaseModel):
    source: str = Field(..., description="Current file path")
    new_name: str = Field(..., description="New filename")
    allow_destructive: bool = Field(False, description="Must be confirmed true by human")

class OfficeConvertParams(BaseModel):
    input_path: str = Field(..., description="DOCX/Office document path")
    output_dir: str = Field(..., description="Directory for generated PDF")

class OcrParams(BaseModel):
    input_path: str = Field(..., description="Input image or PDF")
    output_path: str = Field(..., description="Destination searchable PDF")
    language: str = Field("eng+ind", description="Tesseract language code")

class ToolDefinition:
    def __init__(
        self,
        name: str,
        description: str,
        param_schema: Type[BaseModel],
        handler: Callable[..., ToolResult],
        action_class: ActionClass = ActionClass.REVERSIBLE_WRITE
    ):
        self.name = name
        self.description = description
        self.param_schema = param_schema
        self.handler = handler
        self.action_class = action_class

class ToolRegistry:
    """
    Central catalog of all verifiable deterministic tools.
    """

    def __init__(self):
        self._tools: Dict[str, ToolDefinition] = {}
        self._register_default_tools()

    def register(self, tool_def: ToolDefinition):
        self._tools[tool_def.name] = tool_def

    def get_tool(self, name: str) -> Optional[ToolDefinition]:
        return self._tools.get(name)

    def list_tools(self) -> List[Dict[str, Any]]:
        return [
            {
                "name": t.name,
                "description": t.description,
                "action_class": t.action_class.value,
                "schema": t.param_schema.model_json_schema()
            }
            for t in self._tools.values()
        ]

    def dispatch(self, tool_name: str, params: Dict[str, Any], confirmed: bool = False) -> ToolResult:
        """
        Validates parameters and dispatches execution to deterministic handler.
        """
        tool_def = self.get_tool(tool_name)
        if not tool_def:
            raise ToolExecutionError(f"Tool '{tool_name}' is not registered in ToolRegistry.")

        # If tool is destructive, enforce confirmation
        if tool_def.action_class == ActionClass.DESTRUCTIVE and not confirmed:
            raise PermissionDeniedError(
                f"Tool '{tool_name}' performs destructive modifications and requires explicit human confirmation."
            )

        # Inject allow_destructive into params if model accepts it and confirmed is True
        call_params = dict(params)
        if confirmed and "allow_destructive" in tool_def.param_schema.model_fields:
            call_params["allow_destructive"] = True

        # Validate arguments against Pydantic schema
        validated_args = tool_def.param_schema(**call_params).model_dump()
        if tool_name in NOT_LOGGED:
            return tool_def.handler(**validated_args)
        inputs = validated_args.get("file_paths") or validated_args.get("image_paths") or [tool_name]
        with audit_logger.operation(tool_name, len(inputs)) as operation:
            operation.result = tool_def.handler(**validated_args)
        return operation.result

    def _register_default_tools(self):
        # PDF Engine Tools
        self.register(ToolDefinition(
            name="pdf_merge",
            description="Merges multiple PDFs into one unified document.",
            param_schema=MergeParams,
            handler=lambda file_paths, output_path: pdf_engine.merge_pdfs(
                [Path(p) for p in file_paths], Path(output_path)
            ),
            action_class=ActionClass.REVERSIBLE_WRITE
        ))

        self.register(ToolDefinition(
            name="pdf_split",
            description="Splits a PDF by page ranges into separate files.",
            param_schema=SplitParams,
            handler=lambda file_path, output_dir, ranges=None: pdf_engine.split_pdf(
                Path(file_path), Path(output_dir), ranges
            ),
            action_class=ActionClass.REVERSIBLE_WRITE
        ))

        self.register(ToolDefinition(
            name="pdf_compress",
            description="Compresses a PDF file while preserving visual clarity.",
            param_schema=CompressParams,
            handler=lambda file_path, output_path, quality="medium": pdf_engine.compress_pdf(
                Path(file_path), Path(output_path), quality
            ),
            action_class=ActionClass.REVERSIBLE_WRITE
        ))

        self.register(ToolDefinition(
            name="pdf_rotate",
            description="Rotates pages of a PDF by multiples of 90 degrees.",
            param_schema=RotateParams,
            handler=lambda file_path, output_path, degrees=90, pages=None: pdf_engine.rotate_pages(
                Path(file_path), Path(output_path), degrees, pages
            ),
            action_class=ActionClass.REVERSIBLE_WRITE
        ))

        self.register(ToolDefinition(
            name="pdf_reorder",
            description="Reorders the pages of a PDF document.",
            param_schema=ReorderParams,
            handler=lambda file_path, output_path, new_order: pdf_engine.reorder_pages(
                Path(file_path), Path(output_path), new_order
            ),
            action_class=ActionClass.REVERSIBLE_WRITE
        ))

        self.register(ToolDefinition(
            name="pdf_delete_pages",
            description="Deletes specific pages from a PDF document.",
            param_schema=DeletePagesParams,
            handler=lambda file_path, output_path, pages_to_delete: pdf_engine.delete_pages(
                Path(file_path), Path(output_path), pages_to_delete
            ),
            action_class=ActionClass.REVERSIBLE_WRITE
        ))

        self.register(ToolDefinition(
            name="pdf_extract_pages",
            description="Extracts selected pages from a PDF into a new document.",
            param_schema=ExtractPagesParams,
            handler=lambda file_path, output_path, pages_to_extract: pdf_engine.extract_pages(
                Path(file_path), Path(output_path), pages_to_extract
            ),
            action_class=ActionClass.REVERSIBLE_WRITE
        ))

        self.register(ToolDefinition(
            name="pdf_watermark",
            description="Applies diagonal text watermark to PDF pages.",
            param_schema=WatermarkParams,
            handler=lambda file_path, output_path, text, opacity=0.3, font_size=36.0: pdf_engine.add_watermark(
                Path(file_path), Path(output_path), text, opacity, font_size
            ),
            action_class=ActionClass.REVERSIBLE_WRITE
        ))

        self.register(ToolDefinition(
            name="pdf_page_numbers",
            description="Adds page numbers to bottom center of each page.",
            param_schema=PageNumbersParams,
            handler=lambda file_path, output_path, format_str=DEFAULT_NUMBER_FORMAT: pdf_engine.add_page_numbers(
                Path(file_path), Path(output_path), format_str
            ),
            action_class=ActionClass.REVERSIBLE_WRITE
        ))

        self.register(ToolDefinition(
            name="pdf_metadata",
            description="Updates title, author, and metadata fields.",
            param_schema=MetadataParams,
            handler=lambda file_path, output_path, metadata: pdf_engine.manage_metadata(
                Path(file_path), Path(output_path), metadata
            ),
            action_class=ActionClass.REVERSIBLE_WRITE
        ))

        self.register(ToolDefinition(
            name="pdf_to_images",
            description="Converts PDF pages into image files.",
            param_schema=PdfToImagesParams,
            handler=lambda file_path, output_dir, dpi=150, fmt="png": pdf_engine.pdf_to_images(
                Path(file_path), Path(output_dir), dpi, fmt
            ),
            action_class=ActionClass.REVERSIBLE_WRITE
        ))

        self.register(ToolDefinition(
            name="images_to_pdf",
            description="Assembles images into a single PDF document.",
            param_schema=ImagesToPdfParams,
            handler=lambda image_paths, output_path: pdf_engine.images_to_pdf(
                [Path(p) for p in image_paths], Path(output_path)
            ),
            action_class=ActionClass.REVERSIBLE_WRITE
        ))

        self.register(ToolDefinition(
            name="pdf_extract_text",
            description="Extracts raw text layer from PDF.",
            param_schema=ExtractTextParams,
            handler=lambda file_path: pdf_engine.extract_text(Path(file_path)),
            action_class=ActionClass.READ_ONLY
        ))

        # Filesystem Tools
        self.register(ToolDefinition(
            name="fs_list_dir",
            description="Lists files and metadata within a folder.",
            param_schema=ListDirParams,
            handler=lambda dir_path, recursive=False, max_depth=3: fs_engine.list_directory(
                Path(dir_path), recursive, max_depth
            ),
            action_class=ActionClass.READ_ONLY
        ))

        self.register(ToolDefinition(
            name="fs_safe_copy",
            description="Safely copies a file inside the sandbox.",
            param_schema=SafeCopyParams,
            handler=lambda source, destination: fs_engine.safe_copy(
                Path(source), Path(destination)
            ),
            action_class=ActionClass.REVERSIBLE_WRITE
        ))

        self.register(ToolDefinition(
            name="fs_safe_move",
            description="Moves a file within sandbox (destructive, requires confirmation).",
            param_schema=SafeMoveParams,
            handler=lambda source, destination, allow_destructive=False: fs_engine.safe_move(
                Path(source), Path(destination), allow_destructive
            ),
            action_class=ActionClass.DESTRUCTIVE
        ))

        self.register(ToolDefinition(
            name="fs_safe_recycle",
            description="Recycles a file to system Recycle Bin (destructive, requires confirmation).",
            param_schema=SafeRecycleParams,
            handler=lambda target, allow_destructive=False: fs_engine.safe_recycle(
                Path(target), allow_destructive
            ),
            action_class=ActionClass.DESTRUCTIVE
        ))

        self.register(ToolDefinition(
            name="fs_search_files",
            description="Searches for files matching a pattern inside the sandbox.",
            param_schema=SearchFilesParams,
            handler=lambda dir_path, pattern, recursive=True: fs_engine.search_files(
                Path(dir_path), pattern, recursive
            ),
            action_class=ActionClass.READ_ONLY
        ))

        self.register(ToolDefinition(
            name="fs_inspect_file",
            description="Inspects file metadata, checksum, and PDF attributes.",
            param_schema=InspectFileParams,
            handler=lambda file_path: fs_engine.inspect_file(Path(file_path)),
            action_class=ActionClass.READ_ONLY
        ))

        self.register(ToolDefinition(
            name="fs_create_dir",
            description="Creates a new directory within the sandbox.",
            param_schema=CreateDirParams,
            handler=lambda dir_path: fs_engine.create_directory(Path(dir_path)),
            action_class=ActionClass.REVERSIBLE_WRITE
        ))

        self.register(ToolDefinition(
            name="fs_rename_file",
            description="Renames a file (destructive, requires confirmation).",
            param_schema=RenameFileParams,
            handler=lambda source, new_name, allow_destructive=False: fs_engine.rename_file(
                Path(source), new_name, allow_destructive
            ),
            action_class=ActionClass.DESTRUCTIVE
        ))

        # OCR Tool
        self.register(ToolDefinition(
            name="ocr_document",
            description="Generates searchable PDF using local OCR or native bypass.",
            param_schema=OcrParams,
            handler=lambda input_path, output_path, language="eng+ind": ocr_engine.make_searchable_pdf(
                Path(input_path), Path(output_path), language
            ),
            action_class=ActionClass.REVERSIBLE_WRITE
        ))

        # Office Converter Tool
        self.register(ToolDefinition(
            name="office_convert_to_pdf",
            description="Converts Office document (DOCX/XLSX/PPTX) to PDF.",
            param_schema=OfficeConvertParams,
            handler=lambda input_path, output_dir: office_converter.convert_to_pdf(
                Path(input_path), Path(output_dir)
            ),
            action_class=ActionClass.REVERSIBLE_WRITE
        ))

tool_registry = ToolRegistry()
