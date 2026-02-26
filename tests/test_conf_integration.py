import pytest
from pathlib import Path
from click.testing import CliRunner
from annomonitor.cli.main import cli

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

    run_files = list(shell_dir.glob("1-0-cellranger.sh.run"))
    assert len(run_files) == 1
    run_content = run_files[0].read_text()
    assert "annotask" in run_content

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
