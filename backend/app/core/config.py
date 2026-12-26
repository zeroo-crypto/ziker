"""
ZEROo Local Document Agent — Application Configuration
"""

from pathlib import Path
from typing import List, Optional
from pydantic_settings import BaseSettings
from pydantic import Field

class Settings(BaseSettings):
    APP_NAME: str = "ZEROo Local Document Agent"
    VERSION: str = "0.1.0"
    DEBUG: bool = False

    # Privacy & Network Invariants
    ALLOW_CLOUD_AI: bool = Field(default=False, description="Strictly False by default; requires explicit runtime approval")
    AIR_GAP_MODE: bool = Field(default=True, description="When True, outbound network connections are blocked")
    
    # Sandboxing & Filesystem Boundaries
    WORKSPACE_ROOT: Path = Field(default_factory=lambda: Path.cwd().resolve())
    ALLOWED_ROOTS: List[Path] = Field(default_factory=lambda: [Path.cwd().resolve(), Path.home().resolve()])
    
    # Temporary Files & Artifacts
    TEMP_DIR_NAME: str = ".zeroo_tmp"
    MAX_FILE_SIZE_BYTES: int = 500 * 1024 * 1024  # 500 MB safety limit
    
    CUSTOM_TEMP_DIR: Optional[Path] = None
    
    # Audit Logging
    AUDIT_LOG_FILENAME: str = "zeroo_audit.jsonl"
    
    # Local API Server
    HOST: str = "127.0.0.1"
    PORT: int = 8765

    @property
    def temp_dir_path(self) -> Path:
        p = self.CUSTOM_TEMP_DIR or (self.WORKSPACE_ROOT / self.TEMP_DIR_NAME)
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def audit_log_path(self) -> Path:
        return self.WORKSPACE_ROOT / self.AUDIT_LOG_FILENAME

    def add_allowed_root(self, root: str | Path) -> None:
        resolved = Path(root).resolve()
        if resolved not in self.ALLOWED_ROOTS:
            self.ALLOWED_ROOTS.append(resolved)

settings = Settings()
