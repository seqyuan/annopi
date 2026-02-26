from dataclasses import dataclass
from pathlib import Path
from typing import Optional


@dataclass
class ModuleRef:
    host: str = ""
    path: str = ""
    version: str = "latest"
    is_local: bool = False
    local_path: str = ""


class NamespaceResolver:
    DEFAULT_BASE = Path.home() / ".annomonitor" / "tasks"

    def __init__(self, base_dir: Path | None = None):
        self.base_dir = Path(base_dir) if base_dir else self.DEFAULT_BASE

    def parse(self, source: str) -> ModuleRef:
        if source.startswith("/") or source.startswith("./") or source.startswith(".."):
            return ModuleRef(is_local=True, local_path=source)

        version = "latest"
        if "@" in source:
            source, version = source.rsplit("@", 1)

        parts = source.split("/", 1)
        host = parts[0]
        path = parts[1] if len(parts) > 1 else ""

        return ModuleRef(host=host, path=path, version=version)

    def get_install_dir(self, ref: ModuleRef) -> Path:
        if ref.is_local:
            return Path(ref.local_path)
        return self.base_dir / ref.host / ref.path / ref.version
