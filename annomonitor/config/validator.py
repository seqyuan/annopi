import re
from pathlib import Path
from typing import Any


class Validator:
    """Validation framework for annomonitor conf stage."""

    def __init__(self):
        self.errors: list[str] = []
        self.warnings: list[str] = []
        self.checks: list[str] = []

    def validate_task_format(self, task_name: str, task_def: dict) -> None:
        """Validate task has required fields (name, command)."""
        if "command" not in task_def or not task_def["command"]:
            self.errors.append(f"task '{task_name}': missing required field 'command'")

    def validate_deps_declared(
        self, command: str, params: dict, deps: dict[str, str]
    ) -> list[str]:
        """Find all ${deps.xxx} references and check they're declared."""
        undeclared = set()
        # Find ${deps.xxx} patterns in command
        pattern = re.compile(r"\$\{deps\.(\w+)\}")
        for match in pattern.finditer(command):
            dep_name = match.group(1)
            if dep_name not in deps:
                undeclared.add(dep_name)

        # Also check in params values
        for value in params.values():
            if isinstance(value, str):
                for match in pattern.finditer(value):
                    dep_name = match.group(1)
                    if dep_name not in deps:
                        undeclared.add(dep_name)

        return list(undeclared)

    def validate_config_refs(
        self, command: str, params: dict, project_raw: dict
    ) -> list[str]:
        """Find all ${config.xxx} references and check they exist."""
        invalid = set()
        pattern = re.compile(r"\$\{config\.([^}]+)\}")

        def check_path(dotpath: str) -> bool:
            """Check if a config.xxx.yyy path exists in project_raw."""
            parts = dotpath.split(".")
            obj: Any = project_raw
            try:
                for part in parts:
                    obj = obj[part]
                return True
            except (KeyError, TypeError):
                return False

        # Check command
        for match in pattern.finditer(command):
            dotpath = match.group(1)
            if not check_path(dotpath):
                invalid.add(dotpath)

        # Check params values
        for value in params.values():
            if isinstance(value, str):
                for match in pattern.finditer(value):
                    dotpath = match.group(1)
                    if not check_path(dotpath):
                        invalid.add(dotpath)

        return list(invalid)

    def validate_sample_refs(
        self, command: str, params: dict, samples: list[dict]
    ) -> list[str]:
        """Find all ${sample.xxx} references and check field exists in at least one sample."""
        invalid = set()
        # Pattern for simple ${sample.field} (not optional syntax, not cross-ref)
        pattern = re.compile(r"\$\{sample\.(\w+)\}")

        def field_exists(field: str) -> bool:
            """Check if field exists in any sample."""
            return any(field in sample for sample in samples)

        # Check command
        for match in pattern.finditer(command):
            field = match.group(1)
            if not field_exists(field):
                invalid.add(field)

        # Check params values
        for value in params.values():
            if isinstance(value, str):
                for match in pattern.finditer(value):
                    field = match.group(1)
                    if not field_exists(field):
                        invalid.add(field)

        return list(invalid)

    def validate_deps_paths(
        self, deps: dict[str, str], source_map: dict[str, str]
    ) -> None:
        """Check if deps paths exist on filesystem."""
        for dep_name, dep_path in deps.items():
            if not Path(dep_path).exists():
                source = source_map.get(dep_name, "unknown")
                self.warnings.append(
                    f"deps '{dep_name}': path not found: {dep_path} (from {source})"
                )

    def has_errors(self) -> bool:
        return len(self.errors) > 0

    def print_results(self) -> None:
        """Print all validation results in [CHECK]/[WARN]/[ERROR] format."""
        for msg in self.checks:
            print(f"[CHECK] {msg}")
        for msg in self.warnings:
            print(f"[WARN]  {msg}")
        for msg in self.errors:
            print(f"[ERROR] {msg}")
