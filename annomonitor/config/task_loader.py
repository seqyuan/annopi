from pathlib import Path
from typing import Any, Optional

import yaml

from annomonitor.modules.namespace_resolver import NamespaceResolver


class TaskLoader:
    def __init__(
        self,
        inline_tasks: dict[str, dict[str, Any]] | None = None,
        imports: list[str] | None = None,
        project_tasks_dir: Path | None = None,
        global_modules_dir: Path | None = None,
    ):
        self.inline_tasks = inline_tasks or {}
        self.imports = imports or []
        self.project_tasks_dir = project_tasks_dir
        self.resolver = NamespaceResolver(
            base_dir=global_modules_dir or NamespaceResolver.DEFAULT_BASE
        )

    def load_all(self) -> dict[str, dict[str, Any]]:
        tasks: dict[str, dict[str, Any]] = {}

        # Priority 3: imports (lowest)
        for imp in self.imports:
            ref = self.resolver.parse(imp)
            install_dir = self.resolver.get_install_dir(ref)

            if self.project_tasks_dir:
                local_dir = self.project_tasks_dir / "tasks" / ref.path.split("/")[-1]
                if (local_dir / "task.yml").exists():
                    install_dir = local_dir

            task_yml = install_dir / "task.yml"
            if task_yml.exists():
                with open(task_yml) as f:
                    task_def = yaml.safe_load(f)
                name = task_def.get("name", ref.path.split("/")[-1])
                tasks[name] = task_def

        # Priority 1: inline tasks (highest, overrides everything)
        tasks.update(self.inline_tasks)

        return tasks
