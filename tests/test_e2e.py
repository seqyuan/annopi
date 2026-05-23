"""End-to-end test: conf generates correct scripts, run detects all-done state."""
from pathlib import Path
from click.testing import CliRunner
from annopi.cli.main import cli
import yaml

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

    # Verify .sh scripts exist
    assert (shell_dir / "1-0-cellranger.sh").exists()
    assert (shell_dir / "2-0-qc.sh").exists()

    # Verify tasks.yml exists and has correct content
    tasks_yml = tmp_path / "tasks.yml"
    assert tasks_yml.exists()
    data = yaml.safe_load(tasks_yml.read_text())
    assert "1-0-cellranger" in data["tasks"]
    assert "2-0-qc" in data["tasks"]

    # Verify cellranger runcmd uses qsubsge with --cpu 8
    cr_runcmd = data["tasks"]["1-0-cellranger"]["runcmd"]
    assert "annotask qsubsge" in cr_runcmd
    assert "--cpu 8" in cr_runcmd

    # Verify qc runcmd uses local mode
    qc_runcmd = data["tasks"]["2-0-qc"]["runcmd"]
    assert qc_runcmd.split(" -i ", 1)[0].endswith("ata")
    assert "qsubsge" not in qc_runcmd
    assert "--project" not in qc_runcmd

    # Verify depends
    assert data["tasks"]["2-0-qc"]["depends"] == ["1-0-cellranger"]

    # Verify cellranger.sh has 3 lines (3 samples)
    cr_content = (shell_dir / "1-0-cellranger.sh").read_text().strip()
    assert len(cr_content.split("\n")) == 3

    # Step 2: simulate all done via .sign files
    for name in data["tasks"]:
        (shell_dir / f"{name}.sh.sign").touch()

    # Step 3: run should detect all done
    result = runner.invoke(cli, ["run", "-o", str(tmp_path)])
    assert result.exit_code == 0
