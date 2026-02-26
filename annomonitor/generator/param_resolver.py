import re
from typing import Any

PARAM_PATTERN = re.compile(r"\$\{([^}]+)\}")


class ParamResolver:
    def __init__(self, project_raw: dict[str, Any]):
        self.project_raw = project_raw
        self.samples = project_raw.get("sample", [])
        self.comparisons = project_raw.get("cmp", {}).get("group", [])

    def _lookup_config(self, dotpath: str) -> str:
        parts = dotpath.split(".")
        if parts[0] != "config":
            raise ValueError(f"Unknown config root: {parts[0]}")
        obj: Any = self.project_raw
        for part in parts[1:]:
            obj = obj[part]
        return str(obj)

    def resolve_string(self, s: str) -> str:
        def replacer(m: re.Match) -> str:
            dotpath = m.group(1)
            if dotpath.startswith("config."):
                return self._lookup_config(dotpath)
            return m.group(0)
        return PARAM_PATTERN.sub(replacer, s)

    def detect_mode(self, params: dict[str, str]) -> str:
        all_values = " ".join(str(v) for v in params.values())
        has_sample = "${sample." in all_values
        has_cmp = "${cmp." in all_values

        if has_sample and has_cmp:
            raise ValueError("Cannot mix ${sample.*} and ${cmp.*} in same task")
        if has_sample:
            return "sample"
        if has_cmp:
            return "cmp"
        return "single"

    def expand(self, params: dict[str, str]) -> list[dict[str, str]]:
        mode = self.detect_mode(params)

        if mode == "single":
            resolved = {}
            for k, v in params.items():
                resolved[k] = self.resolve_string(str(v))
            return [resolved]

        if mode == "sample":
            results = []
            for sample in self.samples:
                resolved = {}
                for k, v in params.items():
                    s = str(v)
                    s = self.resolve_string(s)
                    # Replace ${sample.xxx} references
                    def make_replacer(sample_data):
                        def replacer(m):
                            dotpath = m.group(1)
                            if dotpath.startswith("sample."):
                                key = dotpath.split(".", 1)[1]
                                return str(sample_data.get(key, m.group(0)))
                            return m.group(0)
                        return replacer
                    s = PARAM_PATTERN.sub(make_replacer(sample), s)
                    resolved[k] = s
                results.append(resolved)
            return results

        if mode == "cmp":
            results = []
            for cmp in self.comparisons:
                resolved = {}
                for k, v in params.items():
                    s = str(v)
                    s = self.resolve_string(s)
                    def make_replacer(cmp_data):
                        def replacer(m):
                            dotpath = m.group(1)
                            if dotpath.startswith("cmp."):
                                key = dotpath.split(".", 1)[1]
                                return str(cmp_data.get(key, m.group(0)))
                            return m.group(0)
                        return replacer
                    s = PARAM_PATTERN.sub(make_replacer(cmp), s)
                    resolved[k] = s
                results.append(resolved)
            return results

        return []

    def render_command(self, command: str, resolved_params: dict[str, str]) -> str:
        result = command
        for k, v in resolved_params.items():
            result = result.replace(f"${{{k}}}", str(v))
        return result
