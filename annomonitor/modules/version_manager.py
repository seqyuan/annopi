from pathlib import Path
from typing import Optional


class VersionManager:
    def __init__(self, base_dir: Path):
        self.base_dir = base_dir

    def get_installed_versions(self, module_path: str) -> list[str]:
        module_dir = self.base_dir / module_path
        if not module_dir.exists():
            return []
        return [
            d.name for d in sorted(module_dir.iterdir())
            if d.is_dir() and not d.is_symlink()
        ]

    def get_latest(self, module_path: str) -> Optional[str]:
        module_dir = self.base_dir / module_path
        latest = module_dir / "latest"
        if latest.is_symlink():
            return latest.resolve().name
        return None
