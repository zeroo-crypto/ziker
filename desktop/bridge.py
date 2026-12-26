"""
ZEROo PDF Agent — The only functions the page may call in the desktop application

Names starting with an underscore are not visible to JavaScript.
"""

import shutil
from pathlib import Path

import webview

from backend.app.core.exceptions import ToolExecutionError
from backend.app.core.path_sanitizer import PathSanitizer
from backend.app.core.temp_manager import TempFileManager

FILE_TYPES = {
    ".pdf": "Dokumen PDF (*.pdf)",
    ".zip": "Arsip ZIP (*.zip)",
}


class Bridge:
    def __init__(self, results):
        self._results = results
        self._window = None
        self._folder = Path.home() / "Downloads"  # then the folder chosen last

    def save_result(self, result_id: str, name: str) -> dict:
        """Asks where to save a finished result, then copies it there atomically."""
        result = self._results.get(str(result_id))
        if not result:
            return {"status": "error", "path": None, "message": "Hasil ini sudah tidak tersedia. Jalankan alatnya lagi."}

        suffix = Path(result.filename).suffix.lower()
        name = PathSanitizer.sanitize_filename(str(name or ""), fallback=result.filename)
        if suffix and not name.lower().endswith(suffix):
            name += suffix

        file_types = [FILE_TYPES[suffix]] if suffix in FILE_TYPES else []
        chosen = self._window.create_file_dialog(
            webview.FileDialog.SAVE,
            directory=str(self._folder if self._folder.is_dir() else Path.home()),
            save_filename=name,
            file_types=[*file_types, "Semua berkas (*.*)"],
        )
        if not chosen:
            self._results.discard(result_id)
            return {"status": "canceled", "path": None, "message": "Penyimpanan dibatalkan."}

        target = Path(chosen if isinstance(chosen, str) else chosen[0])
        try:
            with TempFileManager().atomic_write(target) as swap:
                shutil.copyfile(result.path, swap)
        except ToolExecutionError as error:
            return {"status": "error", "path": None, "message": str(error)}
        except OSError:
            return {
                "status": "error",
                "path": None,
                "message": f"Berkas tidak bisa disimpan di {target.parent}. Pilih folder lain, lalu coba lagi.",
            }
        self._folder = target.parent
        self._results.discard(result_id)
        return {"status": "saved", "path": str(target), "message": "Berkas tersimpan."}

    def window_minimize(self) -> None:
        self._window.minimize()

    def window_toggle_max(self) -> None:
        if self._window.native.WindowState.ToString() == "Maximized":
            self._window.restore()
        else:
            self._window.maximize()

    def window_close(self) -> None:
        self._window.destroy()
