from pathlib import Path
from typing import Any


class WrapperGenerator:
    def __init__(self, shell_dir: Path):
        self.shell_dir = Path(shell_dir)

    def generate_wrapper(
        self,
        numbered_name: str,
        resources: dict[str, Any],
        annotask_opts: dict[str, Any],
    ) -> Path:
        self.shell_dir.mkdir(parents=True, exist_ok=True)
        script_path = self.shell_dir / f"{numbered_name}.sh"
        wrapper_path = self.shell_dir / f"{numbered_name}.sh.run"
        sign_path = self.shell_dir / f"{numbered_name}.sh.sign"

        executor = resources.get("executor", "local")
        lines = annotask_opts.get("lines", 1)
        threads = annotask_opts.get("threads", 10)
        project = annotask_opts.get("project", "default")

        parts = ["#!/bin/bash", "set -e", ""]

        if executor == "qsubsge":
            cmd_parts = [
                f"annotask qsubsge \\",
                f"  -i {script_path} \\",
                f"  -l {lines} \\",
                f"  -t {threads} \\",
                f"  --project {project}",
            ]
            resource_flags = []
            if "cpu" in resources:
                resource_flags.append(f"  --cpu {resources['cpu']}")
            if "mem" in resources:
                resource_flags.append(f"  --mem {resources['mem']}")
            if "h_vmem" in resources:
                resource_flags.append(f"  --h_vmem {resources['h_vmem']}")
            if "queue" in resources:
                resource_flags.append(f"  --queue {resources['queue']}")
            if "mode" in resources:
                resource_flags.append(f"  --mode {resources['mode']}")

            if resource_flags:
                project_line = cmd_parts.pop()
                for flag in resource_flags:
                    cmd_parts.append(flag + " \\")
                cmd_parts.append(project_line)

            parts.extend(cmd_parts)
        else:
            parts.extend([
                f"annotask \\",
                f"  -i {script_path} \\",
                f"  -l {lines} \\",
                f"  -t {threads} \\",
                f"  --project {project}",
            ])

        parts.extend(["", f"touch {sign_path}", ""])

        wrapper_path.write_text("\n".join(parts))
        return wrapper_path
