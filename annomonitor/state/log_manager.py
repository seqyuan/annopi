import json
from dataclasses import dataclass, asdict
from datetime import datetime
from pathlib import Path
from typing import Optional


@dataclass
class TaskStatus:
    task_name: str
    status: str = "pending"
    pid: Optional[int] = None
    start_time: Optional[str] = None
    end_time: Optional[str] = None


class LogManager:
    def __init__(self, log_path: Path):
        self.log_path = Path(log_path)

    def init_tasks(self, task_names: list[str]):
        entries = {}
        if self.log_path.exists():
            entries = self._load()
        for name in task_names:
            if name not in entries:
                entries[name] = TaskStatus(task_name=name)
        self._save(entries)

    def update(
        self,
        task_name: str,
        status: Optional[str] = None,
        pid: Optional[int] = None,
    ):
        entries = self._load()
        entry = entries.get(task_name)
        if entry is None:
            entry = TaskStatus(task_name=task_name)
            entries[task_name] = entry

        if status:
            entry.status = status
        if pid is not None:
            entry.pid = pid
        if status == "running" and entry.start_time is None:
            entry.start_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        if status == "done" and entry.end_time is None:
            entry.end_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        if status == "failed" and entry.end_time is None:
            entry.end_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        self._save(entries)

    def read_all(self) -> dict[str, TaskStatus]:
        return self._load()

    def _load(self) -> dict[str, TaskStatus]:
        if not self.log_path.exists():
            return {}
        data = json.loads(self.log_path.read_text())
        return {k: TaskStatus(**v) for k, v in data.items()}

    def _save(self, entries: dict[str, TaskStatus]):
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        data = {k: asdict(v) for k, v in entries.items()}
        self.log_path.write_text(json.dumps(data, indent=2, ensure_ascii=False))
