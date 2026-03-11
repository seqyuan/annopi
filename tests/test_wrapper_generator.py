import pytest
from pathlib import Path
from annomonitor.generator.wrapper_generator import WrapperGenerator


@pytest.fixture
def tmp_shell_dir(tmp_path):
    shell_dir = tmp_path / "shell"
    shell_dir.mkdir()
    return shell_dir


def test_generate_qsubsge_wrapper(tmp_shell_dir):
    gen = WrapperGenerator(tmp_shell_dir)
    resources = {"cpu": 8, "mem": 32, "queue": "sci.q", "executor": "qsubsge", "mode": "pe_smp"}
    annotask_opts = {"lines": 1, "threads": 3, "project": "PM-001"}
    path = gen.generate_wrapper("1-0-cellranger", resources, annotask_opts)
    assert path.exists()
    assert path.name == "1-0-cellranger.sh.run"
    content = path.read_text()
    assert "annotask qsubsge" in content
    assert "1-0-cellranger.sh" in content
    assert "--cpu 8" in content
    assert "--mem 32" in content
    assert "--queue sci.q" in content
    assert "--mode pe_smp" in content
    assert "-l 1" in content
    assert "-t 3" in content
    assert "--project PM-001" in content
    assert "touch" in content
    assert "1-0-cellranger.sh.sign" in content


def test_generate_local_wrapper(tmp_shell_dir):
    gen = WrapperGenerator(tmp_shell_dir)
    resources = {"cpu": 4, "mem": 16, "executor": "local"}
    annotask_opts = {"lines": 2, "threads": 5, "project": "PM-001"}
    path = gen.generate_wrapper("2-0-qc", resources, annotask_opts)
    content = path.read_text()
    # local 模式使用 `annotask local`，不带集群资源参数
    assert "annotask local" in content
    assert "qsubsge" not in content
    # local 模式不传 --cpu / --mem（这些是 qsubsge 专属参数）
    assert "--cpu" not in content
    assert "--mem" not in content
    assert "-l 2" in content
    assert "-t 5" in content
    assert "touch" in content
    assert "2-0-qc.sh.sign" in content


def test_wrapper_is_executable(tmp_shell_dir):
    gen = WrapperGenerator(tmp_shell_dir)
    resources = {"executor": "local"}
    annotask_opts = {"lines": 1, "threads": 1, "project": "test"}
    path = gen.generate_wrapper("1-0-test", resources, annotask_opts)
    content = path.read_text()
    assert content.startswith("#!/bin/bash")
    assert "set -e" in content
