import pytest
from pathlib import Path
from annomonitor.generator.script_generator import ScriptGenerator


@pytest.fixture
def tmp_shell_dir(tmp_path):
    shell_dir = tmp_path / "shell"
    shell_dir.mkdir()
    return shell_dir


def test_generate_task_script(tmp_shell_dir):
    gen = ScriptGenerator(tmp_shell_dir)
    commands = [
        "cellranger count --id=0H --ref=/path/to/ref",
        "cellranger count --id=24H --ref=/path/to/ref",
        "cellranger count --id=48H --ref=/path/to/ref",
    ]
    path = gen.generate_task_script("1-0-cellranger", commands)
    assert path.exists()
    content = path.read_text()
    assert "cellranger count --id=0H" in content
    assert "cellranger count --id=48H" in content
    assert content.count("\n") == 3


def test_generate_single_command_script(tmp_shell_dir):
    gen = ScriptGenerator(tmp_shell_dir)
    commands = ["merge_all.py --input ./process/qc"]
    path = gen.generate_task_script("3-0-merge", commands)
    content = path.read_text()
    assert "merge_all.py" in content
    assert content.count("\n") == 1


def test_script_filename(tmp_shell_dir):
    gen = ScriptGenerator(tmp_shell_dir)
    path = gen.generate_task_script("2-0-qc", ["echo hello"])
    assert path.name == "2-0-qc.sh"
