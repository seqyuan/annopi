import pytest
from annomonitor.generator.param_resolver import ParamResolver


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


def test_detect_cmp_mode(project_config):
    resolver = ParamResolver(project_config)
    params = {"case": "${cmp.case}", "control": "${cmp.control}"}
    assert resolver.detect_mode(params) == "cmp"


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
