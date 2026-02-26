"""End-to-end test: conf generates correct scripts, run detects all-done state."""
import pytest
from pathlib import Path
from click.testing import CliRunner
from annomonitor.cli.main import cli

FIXTURE_DIR = Path(__file__).parent / "fixtures"


def test_e2e_conf_then_run_already_done(tmp_path):
    runner = CliRunner()

    # Step 1: conf
    result = runner.invoke(cli, [
        "conf",
        "-p", str(FIXTURE_DIR / "pipeline.yml"),
        "-c", str(FIXTURE_DIR / "project.yml"),
        "-o", str(tmp_path),
    ])
    assert result.exit_code == 0

    shell_dir = tmp_path / "shell"

    # Verify all expected files
    assert (shell_dir / "1-0-cellranger.sh").exists()
    assert (shell_dir / "1-0-cellranger.sh.run").exists()
    assert (shell_dir / "2-0-qc.sh").exists()
    assert (shell_dir / "2-0-qc.sh.run").exists()

    # Verify cellranger.sh has 3 lines (3 samples)
    cr_content = (shell_dir / "1-0-cellranger.sh").read_text().strip()
    assert len(cr_content.split("\n")) == 3

    # Verify wrapper references annotask qsubsge
    run_content = (shell_dir / "1-0-cellranger.sh.run").read_text()
    assert "annotask qsubsge" in run_content
    assert "--cpu 8" in run_content

    # Verify qc wrapper uses local mode
    qc_run = (shell_dir / "2-0-qc.sh.run").read_text()
    assert "qsubsge" not in qc_run

    # Step 2: simulate all done
    for sh_file in shell_dir.glob("*.sh"):
        if not sh_file.name.endswith(".run"):
            sign = shell_dir / (sh_file.name + ".sign")
            sign.touch()

    # Step 3: run should detect all done
    result = runner.invoke(cli, [
        "run",
        "-p", str(FIXTURE_DIR / "pipeline.yml"),
        "-c", str(FIXTURE_DIR / "project.yml"),
        "-o", str(tmp_path),
    ])
    assert result.exit_code == 0
