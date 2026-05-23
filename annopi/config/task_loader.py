from pathlib import Path
from typing import Any, Optional

import yaml

from annopi.modules.namespace_resolver import NamespaceResolver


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

        # Priority 2: local path references (between imports and pure inline)
        for task_name, task_def in self.inline_tasks.items():
            if isinstance(task_def, dict) and "path" in task_def:
                path_dir = Path(task_def["path"])
                if not path_dir.is_absolute() and self.project_tasks_dir:
                    path_dir = (self.project_tasks_dir / path_dir).resolve()
                task_yml = path_dir / "task.yml"
                if not task_yml.exists():
                    raise FileNotFoundError(
                        f"Task '{task_name}': task.yml not found at {task_yml}"
                    )
                with open(task_yml) as f:
                    loaded = yaml.safe_load(f)
                # Inline fields (except 'path') override loaded task.yml
                overrides = {k: v for k, v in task_def.items() if k != "path"}
                loaded.update(overrides)
                tasks[task_name] = loaded

        # Priority 1: inline tasks without path (highest, overrides everything)
        for task_name, task_def in self.inline_tasks.items():
            if isinstance(task_def, dict) and "path" not in task_def:
                tasks[task_name] = task_def

        return tasks

    def collect_deps(self, pipeline_deps: dict[str, str]) -> tuple[dict[str, str], dict[str, str]]:
        """Collect deps from all loaded tasks and merge with pipeline deps.

        Returns:
            (merged_deps, source_map) where source_map tracks origin of each dep
        """
        merged_deps: dict[str, str] = {}
        source_map: dict[str, str] = {}

        # Collect from all loaded tasks
        all_tasks = self.load_all()
        for task_name, task_def in all_tasks.items():
            task_deps = task_def.get("deps", [])
            if isinstance(task_deps, list):
                for dep_entry in task_deps:
                    if isinstance(dep_entry, dict):
                        name = dep_entry.get("name")
                        default = dep_entry.get("default")
                        if name and default and name not in merged_deps:
                            merged_deps[name] = default
                            source_map[name] = f"task.yml default ({task_name})"

        # Apply pipeline overrides
        for name, path in pipeline_deps.items():
            merged_deps[name] = path
            source_map[name] = "pipeline.yml"

        return merged_deps, source_map
