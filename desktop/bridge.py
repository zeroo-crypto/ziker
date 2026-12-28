"""
ZIKer — The only functions the page may call in the desktop application

Names starting with an underscore are not visible to JavaScript.
"""

import os
import shutil
import subprocess
from pathlib import Path

import webview

from backend.app.core.config import settings
from backend.app.core.exceptions import ToolExecutionError
from backend.app.core.messages import text_of
from backend.app.core.path_sanitizer import PathSanitizer
from backend.app.core.temp_manager import TempFileManager
from desktop import paths

FILE_TYPES = {
    ".pdf": "Dokumen PDF (*.pdf)",
    ".zip": "Arsip ZIP (*.zip)",
    ".docx": "Dokumen Word (*.docx)",
    ".xlsx": "Buku kerja Excel (*.xlsx)",
}
# What the page may remember between starts. The page reads them from its address (see desktop/main.py).
PREFERENCES = {
    "theme": ("system", "light", "dark"),
    "motion": ("system", "full", "reduced"),
    "dock_magnify": ("on", "off"),
    "reveal": ("on", "off"),
    "layout": ("list", "icons"),
    "page": ("pages", "convert", "content", "agent", "history", "system"),
}


class Bridge:
    def __init__(self, results):
        self._results = results
        self._window = None
        self._folder = Path.home() / "Downloads"  # then the folder chosen last
        self._saved = {}  # result_id -> where the user saved it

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
            directory=str(next(folder for folder in (self._chosen_folder(), self._folder, Path.home()) if folder and folder.is_dir())),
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
            return {"status": "error", "path": None, "message": text_of(error)}
        except OSError:
            return {
                "status": "error",
                "path": None,
                "message": f"Berkas tidak bisa disimpan di {target.parent}. Pilih folder lain, lalu coba lagi.",
            }
        self._folder = target.parent
        self._saved[result_id] = target
        self._results.discard(result_id)
        return {"status": "saved", "path": str(target), "message": "Berkas tersimpan."}

    @staticmethod
    def _chosen_folder() -> Path | None:
        """The folder of Pengaturan > Berkas. A folder that no longer exists, such as a USB stick, is passed over."""
        folder = paths.load_settings().get("save_folder")
        return Path(folder) if isinstance(folder, str) and folder else None

    def save_folder(self) -> dict:
        folder = self._chosen_folder()
        return {"path": str(folder) if folder else None}

    def pick_save_folder(self) -> dict:
        """Asks for the folder in which the save dialog starts."""
        start = self._chosen_folder() or self._folder
        chosen = self._window.create_file_dialog(webview.FileDialog.FOLDER, directory=str(start if start.is_dir() else Path.home()))
        if chosen:
            paths.save_settings({"save_folder": chosen if isinstance(chosen, str) else chosen[0]})
        return self.save_folder()

    def forget_save_folder(self) -> dict:
        paths.save_settings({"save_folder": None})
        return self.save_folder()

    def open_data_folder(self) -> None:
        os.startfile(paths.data_dir())

    def reveal(self, key: str) -> dict:
        """Selects a file in File Explorer: a saved result, by result_id, or a file the agent made, by path."""
        from backend.app.agent.orchestrator import agent_orchestrator  # loads the PDF engines, so not at startup

        target = self._saved.get(str(key)) or (Path(key) if key in agent_orchestrator.created else None)
        if not target or not target.exists():
            return {"status": "error", "message": "Berkasnya sudah dipindahkan atau dihapus."}
        subprocess.Popen(f'explorer /select,"{target}"')
        return {"status": "shown", "message": ""}

    def pick_folder(self) -> dict:
        """Asks for the folder the agent works in and allows it until the application closes."""
        chosen = self._window.create_file_dialog(webview.FileDialog.FOLDER, directory=str(self._folder))
        if not chosen:
            return {"status": "canceled", "path": None}
        folder = Path(chosen if isinstance(chosen, str) else chosen[0])
        settings.add_allowed_root(folder)
        return {"status": "chosen", "path": str(folder)}

    def set_setting(self, key: str, value: str) -> bool:
        """Remembers one preference. Anything outside PREFERENCES is ignored."""
        if value not in PREFERENCES.get(key, ()):
            return False
        paths.save_settings({key: value})
        return True

    def window_minimize(self) -> None:
        self._window.minimize()

    def window_toggle_max(self) -> None:
        if self._window.native.WindowState.ToString() == "Maximized":
            self._window.restore()
        else:
            self._window.maximize()

    def window_close(self) -> None:
        self._window.destroy()
