"""tasks.yml 的读写管理，作为 annopi run 的唯一状态文件。"""
from datetime import datetime
from pathlib import Path
from threading import RLock
from typing import Any

import yaml


VALID_STATUSES = {"pending", "running", "done", "failed"}


class TasksState:
    def __init__(self, tasks_path: Path):
        self.tasks_path = Path(tasks_path)
        self._lock = RLock()

    # ------------------------------------------------------------------
    # 读
    # ------------------------------------------------------------------

    def load(self) -> dict[str, Any]:
        with self._lock:
            with open(self.tasks_path) as f:
                return yaml.safe_load(f)

    def get_tasks(self) -> dict[str, dict]:
        return self.load().get("tasks", {})

    # ------------------------------------------------------------------
    # 写
    # ------------------------------------------------------------------

    def _save(self, data: dict):
        with self._lock:
            tmp_path = self.tasks_path.with_suffix(self.tasks_path.suffix + ".tmp")
            tmp_path.write_text(
                yaml.dump(data, allow_unicode=True, sort_keys=False, default_flow_style=False)
            )
            tmp_path.replace(self.tasks_path)

    def update_status(self, numbered_name: str, status: str):
        assert status in VALID_STATUSES
        with self._lock:
            data = self.load()
            task = data["tasks"][numbered_name]
            task["status"] = status
            if status == "running":
                task["start_time"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            elif status in ("done", "failed"):
                task["end_time"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            self._save(data)

    # ------------------------------------------------------------------
    # sign 文件检查（支持手动 touch 跳过）
    # ------------------------------------------------------------------

    def is_signed(self, numbered_name: str, shell_dir: Path) -> bool:
        return (Path(shell_dir) / f"{numbered_name}.sh.sign").exists()

    def write_sign(self, numbered_name: str, shell_dir: Path):
        sign = Path(shell_dir) / f"{numbered_name}.sh.sign"
        sign.touch()

    # ------------------------------------------------------------------
    # 状态查询
    # ------------------------------------------------------------------

    def refresh_from_signs(self, shell_dir: Path):
        """启动时根据 .sign 文件修正任务状态。

        规则（.sign 文件是最终权威）：
        - 有 .sign → done（无论 tasks.yml 中是什么状态）
        - 无 .sign + 非 pending → 重置为 pending（需要重跑）
        - 无 .sign + pending → 保持 pending
        """
        with self._lock:
            data = self.load()
            changed = False
            for name, task in data["tasks"].items():
                if self.is_signed(name, shell_dir):
                    # .sign 存在 → 必须是 done
                    if task["status"] != "done":
                        task["status"] = "done"
                        changed = True
                else:
                    # .sign 不存在 → 非 pending 状态需要重置
                    if task["status"] != "pending":
                        task["status"] = "pending"
                        changed = True
            if changed:
                self._save(data)

    def get_ready(self) -> list[str]:
        """返回所有依赖已完成、自身为 pending 的任务。"""
        tasks = self.get_tasks()
        ready = []
        for name, task in tasks.items():
            if task["status"] != "pending":
                continue
            deps = task.get("depends", [])
            if all(tasks[d]["status"] == "done" for d in deps):
                ready.append(name)
        return ready


    def is_all_done(self) -> bool:
        return all(t["status"] == "done" for t in self.get_tasks().values())

    def has_failed(self) -> bool:
        return any(t["status"] == "failed" for t in self.get_tasks().values())

    def has_running(self) -> bool:
        return any(t["status"] == "running" for t in self.get_tasks().values())
