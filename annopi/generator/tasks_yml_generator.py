"""生成 tasks.yml，替代原来的 .sh.run wrapper 脚本。"""
import os
import shutil
from datetime import datetime
from pathlib import Path
from typing import Any

import yaml


DEFAULT_ATA_PATH = Path("/Volumes/data/GOPATH/bin/ata")


class TasksYmlGenerator:
    def __init__(self, outdir: Path, local_runner: str | None = None):
        self.outdir = Path(outdir)
        self.tasks_path = self.outdir / "tasks.yml"
        self.local_runner = local_runner or self._resolve_local_runner()

    @staticmethod
    def _resolve_local_runner() -> str:
        if DEFAULT_ATA_PATH.exists() and os.access(DEFAULT_ATA_PATH, os.X_OK):
            return str(DEFAULT_ATA_PATH)

        ata_on_path = shutil.which("ata")
        if ata_on_path:
            return ata_on_path

        return "ata"

    def _build_runcmd(
        self,
        numbered_name: str,
        resources: dict[str, Any],
        annotask_opts: dict[str, Any],
        shell_dir: Path,
    ) -> str:
        script = (shell_dir / f"{numbered_name}.sh").resolve()
        executor = resources.get("executor", "local")
        lines = annotask_opts.get("lines", 1)
        threads = annotask_opts.get("threads", 10)
        project = annotask_opts.get("project", "default")

        if executor == "qsubsge":
            parts = [f"annotask {executor}", f"-i {script}", f"-l {lines}", f"-t {threads}"]
            if "cpu" in resources:
                parts.append(f"--cpu {resources['cpu']}")
            if "mem" in resources:
                parts.append(f"--mem {resources['mem']}")
            if "h_vmem" in resources:
                parts.append(f"--h_vmem {resources['h_vmem']}")
            if "queue" in resources:
                parts.append(f"--queue {resources['queue']}")
            if "mode" in resources:
                parts.append(f"--mode {resources['mode']}")
            if "hostname" in resources:
                parts.append(f"--hostname {resources['hostname']}")

            parts.append(f"--project {project}")
            return " ".join(parts)

        parts = [f"{self.local_runner}", f"-i {script}", f"-l {lines}", f"-t {threads}"]
        return " ".join(parts)

    def generate(
        self,
        pipeline_name: str,
        tasks_meta: list[dict],  # [{numbered_name, resources, annotask_opts, depends}]
        shell_dir: Path,
    ):
        self.outdir.mkdir(parents=True, exist_ok=True)

        tasks_dict = {}
        for meta in tasks_meta:
            numbered_name = meta["numbered_name"]
            runcmd = self._build_runcmd(
                numbered_name,
                meta.get("resources", {}),
                meta.get("annotask_opts", {}),
                shell_dir,
            )
            tasks_dict[numbered_name] = {
                "runcmd": runcmd,
                "depends": meta.get("depends", []),
                "status": "pending",
            }

        data = {
            "pipeline": pipeline_name,
            "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "tasks": tasks_dict,
        }

        self.tasks_path.write_text(
            yaml.dump(data, allow_unicode=True, sort_keys=False, default_flow_style=False)
        )
        return self.tasks_path
