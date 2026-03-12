from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml


@dataclass
class TaskDef:
    name: str
    inputs: list[str] = field(default_factory=list)
    outputs: list[str] = field(default_factory=list)
    params: dict[str, str] = field(default_factory=dict)
    command: str = ""
    resources: dict[str, Any] = field(default_factory=dict)
    annotask: dict[str, Any] = field(default_factory=dict)
    scripts: list[str] = field(default_factory=list)


@dataclass
class PipelineConfig:
    name: str
    version: str
    imports: list[str] = field(default_factory=list)
    tasks: dict[str, dict[str, Any]] = field(default_factory=dict)
    dependencies: dict[str, list[str]] = field(default_factory=dict)
    deps: dict[str, str] = field(default_factory=dict)


def parse_pipeline_config(path: Path) -> PipelineConfig:
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Pipeline config not found: {path}")

    with open(path) as f:
        raw = yaml.safe_load(f)

    return PipelineConfig(
        name=raw.get("name", ""),
        version=raw.get("version", ""),
        imports=raw.get("imports", []),
        tasks=raw.get("tasks", {}),
        dependencies=raw.get("dependencies", {}),
        deps=raw.get("deps", {}),
    )
