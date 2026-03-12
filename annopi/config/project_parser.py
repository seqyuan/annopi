from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml


@dataclass
class ProjectConfig:
    raw: dict[str, Any]
    samples: list[dict[str, Any]] = field(default_factory=list)
    comparisons: list[dict[str, Any]] = field(default_factory=list)
    params: dict[str, Any] = field(default_factory=dict)
    combines: list[str] = field(default_factory=list)


def parse_project_config(path: Path) -> ProjectConfig:
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Project config not found: {path}")

    with open(path) as f:
        raw = yaml.safe_load(f)

    samples = raw.get("sample", [])
    cmp_raw = raw.get("cmp", {})
    if isinstance(cmp_raw, list):
        comparisons = cmp_raw
    else:
        comparisons = cmp_raw.get("group", [])
    params = raw.get("Para", {})
    combines = raw.get("Combine", [])

    return ProjectConfig(
        raw=raw,
        samples=samples,
        comparisons=comparisons,
        params=params,
        combines=combines,
    )
