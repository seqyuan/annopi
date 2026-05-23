import re
from typing import Any

PARAM_PATTERN = re.compile(r"\$\{([^}]+)\}")

# Pattern for optional blocks: ${sample.field? content}
# Content can contain nested ${...} references
OPTIONAL_PATTERN = re.compile(
    r"\$\{(\w+)\.(\w+)\?\s+((?:[^}]|\$\{[^}]+\})*)\}"
)

# Pattern for cross-reference: ${sample[field=value].xxx}
CROSS_REF_PATTERN = re.compile(
    r"\$\{sample\[(\w+)=([^\]]+)\]\.(\w+)\}"
)


class ParamResolver:
    def __init__(self, project_raw: dict[str, Any], deps: dict | None = None):
        self.project_raw = project_raw
        self.deps = deps or {}
        self.samples = project_raw.get("sample", [])
        # Support both cmp as direct list (new) and cmp.group (old)
        cmp_raw = project_raw.get("cmp", {})
        if isinstance(cmp_raw, list):
            self.comparisons = cmp_raw
        else:
            self.comparisons = cmp_raw.get("group", [])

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
            if dotpath.startswith("deps."):
                dep_name = dotpath.split(".", 1)[1]
                if dep_name not in self.deps:
                    raise ValueError(f"Undeclared deps reference: ${{{dotpath}}}")
                return self.deps[dep_name]
            return m.group(0)
        return PARAM_PATTERN.sub(replacer, s)

    def _resolve_optional_blocks(self, text: str, data: dict, prefix: str) -> str:
        """Resolve ${prefix.field? content} blocks.

        If data[field] is truthy, expand to content (with nested refs intact).
        If field missing or falsy, remove the entire block.
        """
        # Use a manual parser to handle nested braces correctly
        result = []
        i = 0
        while i < len(text):
            # Look for ${prefix.field? pattern
            match = re.match(r"\$\{(\w+)\.(\w+)\?\s+", text[i:])
            if match:
                block_prefix = match.group(1)
                field = match.group(2)
                if block_prefix == prefix:
                    # Find the matching closing brace
                    start = i + match.end()
                    depth = 1
                    j = start
                    while j < len(text) and depth > 0:
                        if text[j:j+2] == "${":
                            depth += 1
                            j += 2
                        elif text[j] == "}":
                            depth -= 1
                            j += 1
                        else:
                            j += 1

                    if depth == 0:
                        content = text[start:j-1]
                        value = data.get(field)
                        if value:
                            result.append(content)
                        # Skip the entire block
                        i = j
                        continue

            result.append(text[i])
            i += 1

        return "".join(result)

    def _resolve_cross_refs(self, text: str, current_sample: dict, groups: dict[str, list[dict]]) -> str | None:
        """Resolve ${sample[field=value].xxx} cross-references.

        Returns None if any cross-reference cannot be resolved (meaning this
        sample should be skipped).
        """
        unresolved = False

        def replacer(m: re.Match) -> str:
            nonlocal unresolved
            filter_field = m.group(1)
            filter_value = m.group(2)
            target_field = m.group(3)
            # Find sample in same group matching filter
            group_key = self._get_group_value(current_sample)
            group_samples = groups.get(group_key, [])
            for s in group_samples:
                if str(s.get(filter_field, "")) == filter_value and s is not current_sample:
                    return str(s.get(target_field, ""))
            # Could not resolve - mark for skipping
            unresolved = True
            return m.group(0)

        result = CROSS_REF_PATTERN.sub(replacer, text)
        if unresolved:
            return None
        return result

    def _get_group_value(self, sample: dict) -> str:
        """Get the group_by field value for a sample."""
        if self._current_group_by:
            return str(sample.get(self._current_group_by, ""))
        return ""

    def _group_samples(self, group_by: str) -> dict[str, list[dict]]:
        """Group samples by a field value."""
        groups: dict[str, list[dict]] = {}
        for s in self.samples:
            key = str(s.get(group_by, ""))
            groups.setdefault(key, []).append(s)
        return groups

    def detect_mode(self, params: dict[str, str], command: str = "") -> str:
        all_values = " ".join([*(str(v) for v in params.values()), command])
        has_sample = "${sample." in all_values or "${sample[" in all_values
        has_cmp = "${cmp." in all_values

        if has_sample and has_cmp:
            raise ValueError("Cannot mix ${sample.*} and ${cmp.*} in same task")
        if has_sample:
            return "sample"
        if has_cmp:
            return "cmp"
        return "single"

    def expand(
        self,
        params: dict[str, str],
        group_by: str | None = None,
        command: str = "",
    ) -> list[dict[str, str]]:
        mode = self.detect_mode(params, command)
        self._current_group_by = group_by

        if mode == "single":
            resolved = {}
            for k, v in params.items():
                resolved[k] = self.resolve_string(str(v))
            return [resolved]

        if mode == "sample":
            groups = self._group_samples(group_by) if group_by else {}
            results = []
            for sample in self.samples:
                resolved = {}
                skip = False
                raw_values = dict(params)
                if command:
                    raw_values["__annopi_command__"] = command
                for k, v in raw_values.items():
                    s = str(v)
                    s = self.resolve_string(s)
                    # Resolve optional blocks before regular substitution
                    s = self._resolve_optional_blocks(s, sample, "sample")
                    # Resolve cross-references if group_by is set
                    if group_by and CROSS_REF_PATTERN.search(s):
                        result = self._resolve_cross_refs(s, sample, groups)
                        if result is None:
                            skip = True
                            break
                        s = result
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
                if not skip:
                    results.append(resolved)
            return results

        if mode == "cmp":
            results = []
            for cmp in self.comparisons:
                resolved = {}
                raw_values = dict(params)
                if command:
                    raw_values["__annopi_command__"] = command
                for k, v in raw_values.items():
                    s = str(v)
                    s = self.resolve_string(s)
                    # Resolve optional blocks for cmp
                    s = self._resolve_optional_blocks(s, cmp, "cmp")
                    # Resolve ${cmp.case_samples.xxx} and ${cmp.control_samples.xxx}
                    s = self._resolve_cmp_samples(s, cmp)
                    # Replace ${cmp.xxx} references
                    def make_replacer(cmp_data):
                        def replacer(m):
                            dotpath = m.group(1)
                            if dotpath.startswith("cmp."):
                                key = dotpath.split(".", 1)[1]
                                # Skip case_samples/control_samples (already handled)
                                if key.startswith("case_samples.") or key.startswith("control_samples."):
                                    return m.group(0)
                                return str(cmp_data.get(key, m.group(0)))
                            return m.group(0)
                        return replacer
                    s = PARAM_PATTERN.sub(make_replacer(cmp), s)
                    resolved[k] = s
                results.append(resolved)
            return results

        return []

    def _resolve_cmp_samples(self, text: str, cmp: dict) -> str:
        """Resolve ${cmp.case_samples.xxx} and ${cmp.control_samples.xxx}."""
        # Pattern: ${cmp.case_samples.field} or ${cmp.control_samples.field}
        pattern = re.compile(r"\$\{cmp\.(case_samples|control_samples)\.(\w+)\}")

        def replacer(m: re.Match) -> str:
            which = m.group(1)  # case_samples or control_samples
            field = m.group(2)
            side = "case" if which == "case_samples" else "control"
            matched = self._find_cmp_samples(cmp, side)
            values = [str(s.get(field, "")) for s in matched]
            return ",".join(values)

        return pattern.sub(replacer, text)

    def _find_cmp_samples(self, cmp: dict, side: str) -> list[dict]:
        """Find samples matching a cmp entry's case or control specification."""
        value = cmp.get(side)
        by_field = cmp.get("by")

        if by_field:
            # Filter samples where sample[by_field] == value
            return [s for s in self.samples if str(s.get(by_field, "")) == str(value)]

        if isinstance(value, list):
            # List of sample names - match by sample_name
            return [s for s in self.samples if s.get("sample_name") in value]

        # Scalar value - no sample matching, return empty
        return []

    def render_command(self, command: str, resolved_params: dict[str, str]) -> str:
        result = resolved_params.get("__annopi_command__", command)
        for k, v in resolved_params.items():
            if k.startswith("__annopi_"):
                continue
            result = result.replace(f"${{{k}}}", str(v))
        # Also resolve ${deps.xxx} in command
        result = self.resolve_string(result)
        return result
