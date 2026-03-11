import pytest
from annomonitor.config.validator import Validator


def test_validate_task_format_missing_command():
    """Task without command field should add error."""
    validator = Validator()
    task_def = {"params": {"x": "y"}}
    validator.validate_task_format("test_task", task_def)
    assert validator.has_errors()
    assert any("missing required field 'command'" in e for e in validator.errors)


def test_validate_task_format_empty_command():
    """Task with empty command should add error."""
    validator = Validator()
    task_def = {"command": ""}
    validator.validate_task_format("test_task", task_def)
    assert validator.has_errors()


def test_validate_task_format_valid():
    """Task with command should pass."""
    validator = Validator()
    task_def = {"command": "echo hello"}
    validator.validate_task_format("test_task", task_def)
    assert not validator.has_errors()


def test_validate_deps_declared_finds_undeclared():
    """Should find undeclared ${deps.xxx} references."""
    validator = Validator()
    command = "${deps.cellranger}/cellranger count"
    params = {"ref": "${deps.reference}"}
    deps = {"cellranger": "/opt/cellranger"}
    undeclared = validator.validate_deps_declared(command, params, deps)
    assert "reference" in undeclared
    assert "cellranger" not in undeclared


def test_validate_deps_declared_all_ok():
    """Should return empty list when all deps are declared."""
    validator = Validator()
    command = "${deps.cellranger}/cellranger count"
    params = {"ref": "${deps.reference}"}
    deps = {"cellranger": "/opt/cellranger", "reference": "/data/ref"}
    undeclared = validator.validate_deps_declared(command, params, deps)
    assert len(undeclared) == 0


def test_validate_deps_declared_no_deps():
    """Should return empty list when no deps references."""
    validator = Validator()
    command = "echo hello"
    params = {"x": "y"}
    deps = {}
    undeclared = validator.validate_deps_declared(command, params, deps)
    assert len(undeclared) == 0


def test_validate_config_refs_invalid():
    """Should find invalid ${config.xxx} references."""
    validator = Validator()
    command = "echo ${config.Para.ref}"
    params = {"out": "${config.Para.outdir}"}
    project_raw = {"Para": {"ref": "/path/to/ref"}}
    invalid = validator.validate_config_refs(command, params, project_raw)
    assert "Para.outdir" in invalid
    assert "Para.ref" not in invalid


def test_validate_config_refs_all_ok():
    """Should return empty list when all config refs are valid."""
    validator = Validator()
    command = "echo ${config.Para.ref}"
    params = {"out": "${config.Para.outdir}"}
    project_raw = {"Para": {"ref": "/path/to/ref", "outdir": "/out"}}
    invalid = validator.validate_config_refs(command, params, project_raw)
    assert len(invalid) == 0


def test_validate_config_refs_nested():
    """Should validate nested config paths."""
    validator = Validator()
    command = "echo ${config.Para.nested.value}"
    params = {}
    project_raw = {"Para": {"nested": {"value": "test"}}}
    invalid = validator.validate_config_refs(command, params, project_raw)
    assert len(invalid) == 0


def test_validate_sample_refs_invalid():
    """Should find invalid ${sample.xxx} references."""
    validator = Validator()
    command = "process ${sample.sample_name}"
    params = {"id": "${sample.sample_id}"}
    samples = [
        {"sample_name": "S1", "group": "A"},
        {"sample_name": "S2", "group": "B"},
    ]
    invalid = validator.validate_sample_refs(command, params, samples)
    assert "sample_id" in invalid
    assert "sample_name" not in invalid


def test_validate_sample_refs_all_ok():
    """Should return empty list when all sample refs are valid."""
    validator = Validator()
    command = "process ${sample.sample_name}"
    params = {"id": "${sample.sample_id}"}
    samples = [
        {"sample_name": "S1", "sample_id": "ID1"},
        {"sample_name": "S2", "sample_id": "ID2"},
    ]
    invalid = validator.validate_sample_refs(command, params, samples)
    assert len(invalid) == 0


def test_validate_sample_refs_field_in_some_samples():
    """Should pass if field exists in at least one sample."""
    validator = Validator()
    command = "process ${sample.adapter}"
    params = {}
    samples = [
        {"sample_name": "S1", "adapter": "AGATCG"},
        {"sample_name": "S2"},  # No adapter field
    ]
    invalid = validator.validate_sample_refs(command, params, samples)
    assert len(invalid) == 0


def test_validate_deps_paths_not_exist(tmp_path):
    """Should add warnings for non-existent paths."""
    validator = Validator()
    deps = {
        "cellranger": "/nonexistent/path",
        "reference": str(tmp_path),  # This exists
    }
    source_map = {
        "cellranger": "pipeline.yml",
        "reference": "task.yml default",
    }
    validator.validate_deps_paths(deps, source_map)
    assert len(validator.warnings) == 1
    assert "cellranger" in validator.warnings[0]
    assert "/nonexistent/path" in validator.warnings[0]


def test_validate_deps_paths_all_exist(tmp_path):
    """Should not add warnings when all paths exist."""
    validator = Validator()
    deps = {"reference": str(tmp_path)}
    source_map = {"reference": "pipeline.yml"}
    validator.validate_deps_paths(deps, source_map)
    assert len(validator.warnings) == 0


def test_print_results_format(capsys):
    """Should print results in [CHECK]/[WARN]/[ERROR] format."""
    validator = Validator()
    validator.checks.append("task 'test' ... OK")
    validator.warnings.append("path not found")
    validator.errors.append("missing field")

    validator.print_results()
    captured = capsys.readouterr()

    assert "[CHECK] task 'test' ... OK" in captured.out
    assert "[WARN]  path not found" in captured.out
    assert "[ERROR] missing field" in captured.out


def test_has_errors_true():
    """Should return True when errors exist."""
    validator = Validator()
    validator.errors.append("some error")
    assert validator.has_errors()


def test_has_errors_false():
    """Should return False when no errors."""
    validator = Validator()
    validator.warnings.append("some warning")
    assert not validator.has_errors()


def test_validate_deps_declared_deduplicates():
    """Should not return duplicate undeclared deps."""
    validator = Validator()
    command = "${deps.tool} ${deps.tool}"
    params = {"x": "${deps.tool}"}
    deps = {}
    undeclared = validator.validate_deps_declared(command, params, deps)
    assert undeclared.count("tool") == 1
