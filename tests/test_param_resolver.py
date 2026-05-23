import pytest
from annopi.generator.param_resolver import ParamResolver


@pytest.fixture
def project_config():
    return {
        "sample": [
            {"sample_name": "0H", "sample_id": "ED001", "group": "CTRL"},
            {"sample_name": "24H", "sample_id": "ED002", "group": "Perfu24h"},
            {"sample_name": "48H", "sample_id": "ED003", "group": "Perfu48h"},
        ],
        "cmp": {
            "group": [
                {"case": "Perfu24h", "control": "CTRL"},
                {"case": "Perfu48h", "control": "CTRL"},
            ]
        },
        "Para": {
            "Para_ref": "/path/to/ref",
            "Para_clean": "/path/to/clean",
            "Para_project_id": "PM-001",
        },
    }


def test_resolve_config_param(project_config):
    resolver = ParamResolver(project_config)
    result = resolver.resolve_string("${config.Para.Para_ref}")
    assert result == "/path/to/ref"


def test_resolve_nested_config_param(project_config):
    resolver = ParamResolver(project_config)
    result = resolver.resolve_string("prefix_${config.Para.Para_ref}_suffix")
    assert result == "prefix_/path/to/ref_suffix"


def test_detect_sample_mode(project_config):
    resolver = ParamResolver(project_config)
    params = {"name": "${sample.sample_name}", "ref": "${config.Para.Para_ref}"}
    assert resolver.detect_mode(params) == "sample"


def test_detect_sample_mode_from_command(project_config):
    resolver = ParamResolver(project_config)
    assert resolver.detect_mode({}, "echo ${sample.sample_name}") == "sample"


def test_detect_cmp_mode(project_config):
    resolver = ParamResolver(project_config)
    params = {"case": "${cmp.case}", "control": "${cmp.control}"}
    assert resolver.detect_mode(params) == "cmp"


def test_detect_cmp_mode_from_command(project_config):
    resolver = ParamResolver(project_config)
    assert resolver.detect_mode({}, "echo ${cmp.case}") == "cmp"


def test_detect_single_mode(project_config):
    resolver = ParamResolver(project_config)
    params = {"ref": "${config.Para.Para_ref}"}
    assert resolver.detect_mode(params) == "single"


def test_detect_conflict_mode(project_config):
    resolver = ParamResolver(project_config)
    params = {"name": "${sample.sample_name}", "case": "${cmp.case}"}
    with pytest.raises(ValueError, match="Cannot mix"):
        resolver.detect_mode(params)


def test_expand_sample_params(project_config):
    resolver = ParamResolver(project_config)
    params = {"name": "${sample.sample_name}", "ref": "${config.Para.Para_ref}"}
    results = resolver.expand(params)
    assert len(results) == 3
    assert results[0] == {"name": "0H", "ref": "/path/to/ref"}
    assert results[1] == {"name": "24H", "ref": "/path/to/ref"}


def test_expand_cmp_params(project_config):
    resolver = ParamResolver(project_config)
    params = {"case": "${cmp.case}", "control": "${cmp.control}"}
    results = resolver.expand(params)
    assert len(results) == 2
    assert results[0] == {"case": "Perfu24h", "control": "CTRL"}


def test_expand_single_params(project_config):
    resolver = ParamResolver(project_config)
    params = {"ref": "${config.Para.Para_ref}"}
    results = resolver.expand(params)
    assert len(results) == 1
    assert results[0] == {"ref": "/path/to/ref"}


def test_render_command(project_config):
    resolver = ParamResolver(project_config)
    command = "cellranger count --id=${name} --ref=${ref}"
    resolved_params = {"name": "0H", "ref": "/path/to/ref"}
    result = resolver.render_command(command, resolved_params)
    assert result == "cellranger count --id=0H --ref=/path/to/ref"


def test_render_direct_sample_refs_in_command(project_config):
    resolver = ParamResolver(project_config)
    expanded = resolver.expand({}, command="echo ${sample.sample_name}")
    commands = [resolver.render_command("echo ${sample.sample_name}", p) for p in expanded]
    assert commands == ["echo 0H", "echo 24H", "echo 48H"]


def test_render_direct_cmp_refs_in_command(project_config):
    resolver = ParamResolver(project_config)
    expanded = resolver.expand({}, command="echo ${cmp.case} ${cmp.control}")
    commands = [resolver.render_command("echo ${cmp.case} ${cmp.control}", p) for p in expanded]
    assert commands == ["echo Perfu24h CTRL", "echo Perfu48h CTRL"]


def test_resolve_deps_param():
    project_config = {"Para": {}}
    deps = {"cellranger": "/opt/cellranger", "reference": "/data/ref"}
    resolver = ParamResolver(project_config, deps=deps)
    result = resolver.resolve_string("${deps.cellranger}")
    assert result == "/opt/cellranger"


def test_resolve_deps_in_command():
    project_config = {"Para": {}}
    deps = {"cellranger": "/opt/cellranger"}
    resolver = ParamResolver(project_config, deps=deps)
    command = "${deps.cellranger}/cellranger count --id=${name}"
    resolved_params = {"name": "sample1"}
    result = resolver.render_command(command, resolved_params)
    assert result == "/opt/cellranger/cellranger count --id=sample1"


def test_resolve_deps_undeclared_raises_error():
    project_config = {"Para": {}}
    deps = {"cellranger": "/opt/cellranger"}
    resolver = ParamResolver(project_config, deps=deps)
    with pytest.raises(ValueError, match="Undeclared deps reference"):
        resolver.resolve_string("${deps.unknown_tool}")


# ===== B1: Optional field syntax =====


class TestOptionalFields:
    def test_optional_field_present(self):
        """When the optional field exists and is truthy, expand the content."""
        config = {
            "sample": [
                {"sample_name": "S1", "adapter": "AGATCGGAAGAGC"},
            ],
        }
        resolver = ParamResolver(config)
        params = {"cmd": "trim ${sample.sample_name} ${sample.adapter? --adapter ${sample.adapter}}"}
        results = resolver.expand(params)
        assert len(results) == 1
        assert results[0]["cmd"] == "trim S1 --adapter AGATCGGAAGAGC"

    def test_optional_field_missing(self):
        """When the optional field is missing, remove the entire block."""
        config = {
            "sample": [
                {"sample_name": "S1"},
            ],
        }
        resolver = ParamResolver(config)
        params = {"cmd": "trim ${sample.sample_name} ${sample.adapter? --adapter ${sample.adapter}}"}
        results = resolver.expand(params)
        assert len(results) == 1
        assert results[0]["cmd"] == "trim S1 "

    def test_optional_field_empty_string(self):
        """When the optional field is empty string (falsy), remove the block."""
        config = {
            "sample": [
                {"sample_name": "S1", "adapter": ""},
            ],
        }
        resolver = ParamResolver(config)
        params = {"cmd": "trim ${sample.sample_name} ${sample.adapter? --adapter ${sample.adapter}}"}
        results = resolver.expand(params)
        assert len(results) == 1
        assert results[0]["cmd"] == "trim S1 "

    def test_multiple_optional_fields(self):
        """Multiple optional blocks in one command."""
        config = {
            "sample": [
                {"sample_name": "S1", "adapter": "AGATC", "umi": "8"},
                {"sample_name": "S2", "adapter": "AGATC"},
            ],
        }
        resolver = ParamResolver(config)
        params = {
            "cmd": "trim ${sample.sample_name} ${sample.adapter? --adapter ${sample.adapter}} ${sample.umi? --umi-len ${sample.umi}}"
        }
        results = resolver.expand(params)
        assert len(results) == 2
        assert "--adapter AGATC" in results[0]["cmd"]
        assert "--umi-len 8" in results[0]["cmd"]
        assert "--adapter AGATC" in results[1]["cmd"]
        assert "--umi-len" not in results[1]["cmd"]

    def test_optional_field_cmp_mode(self):
        """Optional blocks also work in cmp mode."""
        config = {
            "sample": [],
            "cmp": {
                "group": [
                    {"case": "treat", "control": "ctrl", "name": "t_vs_c"},
                    {"case": "treat2", "control": "ctrl"},
                ]
            },
        }
        resolver = ParamResolver(config)
        params = {"cmd": "diff ${cmp.case} ${cmp.control} ${cmp.name? --name ${cmp.name}}"}
        results = resolver.expand(params)
        assert len(results) == 2
        assert results[0]["cmd"] == "diff treat ctrl --name t_vs_c"
        assert results[1]["cmd"] == "diff treat2 ctrl "


# ===== B2: group_by + cross-reference =====


class TestGroupByCrossRef:
    @pytest.fixture
    def chipseq_config(self):
        return {
            "sample": [
                {"sample_name": "IP1", "type": "IP", "group": "G1"},
                {"sample_name": "Input1", "type": "input", "group": "G1"},
                {"sample_name": "IP2", "type": "IP", "group": "G2"},
                {"sample_name": "Input2", "type": "input", "group": "G2"},
            ],
        }

    def test_cross_ref_chipseq(self, chipseq_config):
        """IP samples resolve ${sample[type=input].sample_name} to their group's input."""
        resolver = ParamResolver(chipseq_config)
        params = {
            "cmd": "callpeak -t ${sample.sample_name} -c ${sample[type=input].sample_name}"
        }
        results = resolver.expand(params, group_by="group")
        # Only IP samples can resolve (input samples can't find another input in group)
        assert len(results) == 2
        assert results[0]["cmd"] == "callpeak -t IP1 -c Input1"
        assert results[1]["cmd"] == "callpeak -t IP2 -c Input2"

    def test_cross_ref_skip_unresolvable(self, chipseq_config):
        """Samples that can't resolve a cross-ref are skipped."""
        resolver = ParamResolver(chipseq_config)
        params = {
            "cmd": "callpeak -t ${sample.sample_name} -c ${sample[type=input].sample_name}"
        }
        results = resolver.expand(params, group_by="group")
        # Input1 and Input2 can't find another 'input' type in their group (only themselves)
        sample_names = [r["cmd"].split("-t ")[1].split(" ")[0] for r in results]
        assert "Input1" not in sample_names
        assert "Input2" not in sample_names

    def test_no_group_by_no_cross_ref(self):
        """Without group_by, regular sample expansion works normally."""
        config = {
            "sample": [
                {"sample_name": "S1", "group": "A"},
                {"sample_name": "S2", "group": "B"},
            ],
        }
        resolver = ParamResolver(config)
        params = {"name": "${sample.sample_name}"}
        results = resolver.expand(params)
        assert len(results) == 2
        assert results[0]["name"] == "S1"
        assert results[1]["name"] == "S2"

    def test_detect_mode_with_cross_ref(self):
        """Cross-reference syntax is detected as sample mode."""
        config = {"sample": [], "cmp": {"group": []}}
        resolver = ParamResolver(config)
        params = {"cmd": "${sample[type=input].sample_name}"}
        assert resolver.detect_mode(params) == "sample"


# ===== B3: Enhanced cmp with by field =====


class TestEnhancedCmp:
    @pytest.fixture
    def cmp_by_config(self):
        return {
            "sample": [
                {"sample_name": "S1", "condition": "treat"},
                {"sample_name": "S2", "condition": "treat"},
                {"sample_name": "S3", "condition": "ctrl"},
                {"sample_name": "S4", "condition": "ctrl"},
            ],
            "cmp": [
                {"name": "treat_vs_ctrl", "case": "treat", "control": "ctrl", "by": "condition"},
            ],
        }

    @pytest.fixture
    def cmp_list_config(self):
        return {
            "sample": [
                {"sample_name": "S1", "group": "A"},
                {"sample_name": "S2", "group": "A"},
                {"sample_name": "S3", "group": "B"},
                {"sample_name": "S4", "group": "B"},
            ],
            "cmp": [
                {"name": "custom", "case": ["S1", "S2"], "control": ["S3", "S4"]},
            ],
        }

    def test_cmp_with_by_field(self, cmp_by_config):
        """cmp with 'by' field filters samples by that field."""
        resolver = ParamResolver(cmp_by_config)
        params = {"cmd": "diff --case ${cmp.case_samples.sample_name} --ctrl ${cmp.control_samples.sample_name}"}
        results = resolver.expand(params)
        assert len(results) == 1
        assert results[0]["cmd"] == "diff --case S1,S2 --ctrl S3,S4"

    def test_cmp_with_list_case_control(self, cmp_list_config):
        """cmp with list-style case/control matches by sample_name."""
        resolver = ParamResolver(cmp_list_config)
        params = {"cmd": "diff --case ${cmp.case_samples.sample_name} --ctrl ${cmp.control_samples.sample_name}"}
        results = resolver.expand(params)
        assert len(results) == 1
        assert results[0]["cmd"] == "diff --case S1,S2 --ctrl S3,S4"

    def test_cmp_case_samples_field(self, cmp_by_config):
        """${cmp.case_samples.xxx} resolves to comma-separated field values."""
        resolver = ParamResolver(cmp_by_config)
        params = {"samples": "${cmp.case_samples.sample_name}"}
        results = resolver.expand(params)
        assert results[0]["samples"] == "S1,S2"

    def test_cmp_backward_compat_scalar(self):
        """Old-style ${cmp.case}/${cmp.control} still works."""
        config = {
            "sample": [],
            "cmp": {
                "group": [
                    {"case": "Perfu24h", "control": "CTRL"},
                ]
            },
        }
        resolver = ParamResolver(config)
        params = {"case": "${cmp.case}", "control": "${cmp.control}"}
        results = resolver.expand(params)
        assert len(results) == 1
        assert results[0] == {"case": "Perfu24h", "control": "CTRL"}

    def test_cmp_direct_list_format(self):
        """cmp as a direct list (not under cmp.group) works."""
        config = {
            "sample": [],
            "cmp": [
                {"case": "A", "control": "B"},
                {"case": "C", "control": "D"},
            ],
        }
        resolver = ParamResolver(config)
        params = {"case": "${cmp.case}", "control": "${cmp.control}"}
        results = resolver.expand(params)
        assert len(results) == 2
        assert results[0] == {"case": "A", "control": "B"}
        assert results[1] == {"case": "C", "control": "D"}

    def test_cmp_name_field_accessible(self, cmp_by_config):
        """${cmp.name} resolves to the comparison name."""
        resolver = ParamResolver(cmp_by_config)
        params = {"label": "${cmp.name}"}
        results = resolver.expand(params)
        assert results[0]["label"] == "treat_vs_ctrl"
