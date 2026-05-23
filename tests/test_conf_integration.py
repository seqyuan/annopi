import pytest
from pathlib import Path
from click.testing import CliRunner
from annopi.cli.main import cli
import yaml

FIXTURE_DIR = Path(__file__).parent / "fixtures"


def test_conf_generates_scripts(tmp_path):
    runner = CliRunner()
    result = runner.invoke(cli, [
        "conf",
        "-p", str(FIXTURE_DIR / "pipeline.yml"),
        "-c", str(FIXTURE_DIR / "project.yml"),
        "-o", str(tmp_path),
    ])
    assert result.exit_code == 0, result.output

    shell_dir = tmp_path / "shell"
    assert shell_dir.exists()

    sh_files = list(shell_dir.glob("1-0-cellranger.sh"))
    assert len(sh_files) == 1
    content = sh_files[0].read_text()
    lines = content.strip().split("\n")
    assert len(lines) == 3  # 3 samples

    tasks_yml = tmp_path / "tasks.yml"
    assert tasks_yml.exists()
    content = tasks_yml.read_text()
    assert "annotask qsubsge" in content
    assert "ata -i" in content
    assert "1-0-cellranger" in content

    qc_files = list(shell_dir.glob("2-0-qc.sh"))
    assert len(qc_files) == 1


def test_conf_output_dir_created(tmp_path):
    runner = CliRunner()
    outdir = tmp_path / "new_output"
    result = runner.invoke(cli, [
        "conf",
        "-p", str(FIXTURE_DIR / "pipeline.yml"),
        "-c", str(FIXTURE_DIR / "project.yml"),
        "-o", str(outdir),
    ])
    assert result.exit_code == 0
    assert (outdir / "shell").exists()


def test_conf_validation_undeclared_deps(tmp_path):
    """Test that conf exits with error when ${deps.xxx} is undeclared."""
    runner = CliRunner()

    # Create a pipeline with undeclared deps reference
    pipeline_content = """
name: test_pipeline
version: 1.0.0
tasks:
  test_task:
    command: ${deps.undeclared_tool}/run.sh
    params:
      output: /tmp/out
"""
    project_content = """
Para:
  project_id: TEST001
sample:
  - sample_name: S1
"""

    pipeline_file = tmp_path / "pipeline_bad.yml"
    project_file = tmp_path / "project.yml"
    pipeline_file.write_text(pipeline_content)
    project_file.write_text(project_content)

    result = runner.invoke(cli, [
        "conf",
        "-p", str(pipeline_file),
        "-c", str(project_file),
        "-o", str(tmp_path / "output"),
    ])

    assert result.exit_code == 1
    assert "[ERROR]" in result.output
    assert "undeclared_tool" in result.output
    assert "is not declared" in result.output


def test_conf_validation_invalid_config_ref(tmp_path):
    """Test that conf exits with error when ${config.xxx} field not found."""
    runner = CliRunner()

    pipeline_content = """
name: test_pipeline
version: 1.0.0
tasks:
  test_task:
    command: echo ${config.Para.nonexistent}
"""
    project_content = """
Para:
  project_id: TEST001
"""

    pipeline_file = tmp_path / "pipeline_bad.yml"
    project_file = tmp_path / "project.yml"
    pipeline_file.write_text(pipeline_content)
    project_file.write_text(project_content)

    result = runner.invoke(cli, [
        "conf",
        "-p", str(pipeline_file),
        "-c", str(project_file),
        "-o", str(tmp_path / "output"),
    ])

    assert result.exit_code == 1
    assert "[ERROR]" in result.output
    assert "Para.nonexistent" in result.output
    assert "field not found" in result.output


def test_conf_validation_invalid_sample_ref(tmp_path):
    """Test that conf exits with error when ${sample.xxx} field not found."""
    runner = CliRunner()

    pipeline_content = """
name: test_pipeline
version: 1.0.0
tasks:
  test_task:
    command: echo ${sample.nonexistent_field}
"""
    project_content = """
sample:
  - sample_name: S1
  - sample_name: S2
"""

    pipeline_file = tmp_path / "pipeline_bad.yml"
    project_file = tmp_path / "project.yml"
    pipeline_file.write_text(pipeline_content)
    project_file.write_text(project_content)

    result = runner.invoke(cli, [
        "conf",
        "-p", str(pipeline_file),
        "-c", str(project_file),
        "-o", str(tmp_path / "output"),
    ])

    assert result.exit_code == 1
    assert "[ERROR]" in result.output
    assert "nonexistent_field" in result.output
    assert "field not found in any sample" in result.output


def test_conf_validation_success_output(tmp_path):
    """Test that successful validation prints [CHECK] messages."""
    runner = CliRunner()

    result = runner.invoke(cli, [
        "conf",
        "-p", str(FIXTURE_DIR / "pipeline.yml"),
        "-c", str(FIXTURE_DIR / "project.yml"),
        "-o", str(tmp_path),
    ])

    assert result.exit_code == 0
    assert "[CHECK]" in result.output
    assert "... OK" in result.output


def test_conf_loads_task_from_local_path_reference(tmp_path):
    runner = CliRunner()

    task_dir = tmp_path / "tasks" / "local_align"
    task_dir.mkdir(parents=True)
    task_yml = {
        "name": "local_align",
        "params": {
            "sample_name": "${sample.sample_name}",
        },
        "command": "echo ${sample_name}",
        "resources": {
            "executor": "local",
        },
        "annotask": {
            "lines": 1,
            "threads": 1,
        },
    }
    (task_dir / "task.yml").write_text(yaml.dump(task_yml))

    pipeline_content = """
name: test_pipeline
version: 1.0.0
tasks:
  local_align:
    path: ./tasks/local_align
"""
    project_content = """
sample:
  - sample_name: S1
  - sample_name: S2
"""

    pipeline_file = tmp_path / "pipeline.yml"
    project_file = tmp_path / "project.yml"
    pipeline_file.write_text(pipeline_content)
    project_file.write_text(project_content)

    result = runner.invoke(
        cli,
        [
            "conf",
            "-p",
            str(pipeline_file),
            "-c",
            str(project_file),
            "-o",
            str(tmp_path / "output"),
        ],
    )

    assert result.exit_code == 0, result.output
    shell_script = tmp_path / "output" / "shell" / "1-0-local_align.sh"
    assert shell_script.exists()
    assert shell_script.read_text().strip().splitlines() == ["echo S1", "echo S2"]
