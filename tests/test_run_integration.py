import pytest
from pathlib import Path
from click.testing import CliRunner
from annomonitor.cli.main import cli

FIXTURE_DIR = Path(__file__).parent / "fixtures"


def test_run_requires_conf_first(tmp_path):
    runner = CliRunner()
    result = runner.invoke(cli, [
        "run",
        "-p", str(FIXTURE_DIR / "pipeline.yml"),
        "-c", str(FIXTURE_DIR / "project.yml"),
        "-o", str(tmp_path),
    ])
    assert result.exit_code != 0


def test_run_already_done(tmp_path):
    runner = CliRunner()

    # First run conf
    runner.invoke(cli, [
        "conf",
        "-p", str(FIXTURE_DIR / "pipeline.yml"),
        "-c", str(FIXTURE_DIR / "project.yml"),
        "-o", str(tmp_path),
    ])

    # Create .sign files for all tasks
    shell_dir = tmp_path / "shell"
    for sh_file in shell_dir.glob("*.sh"):
        if not sh_file.name.endswith(".sh.run"):
            sign_name = sh_file.name + ".sign"
            (shell_dir / sign_name).touch()

    result = runner.invoke(cli, [
        "run",
        "-p", str(FIXTURE_DIR / "pipeline.yml"),
        "-c", str(FIXTURE_DIR / "project.yml"),
        "-o", str(tmp_path),
    ])
    assert result.exit_code == 0
    assert "completed" in result.output.lower() or "done" in result.output.lower()


def test_run_with_custom_outdir(tmp_path):
    """Verify that run -o works with a non-default subdirectory."""
    runner = CliRunner()
    custom_outdir = tmp_path / "custom" / "output"
    custom_outdir.mkdir(parents=True)

    # Run conf with custom outdir
    conf_result = runner.invoke(cli, [
        "conf",
        "-p", str(FIXTURE_DIR / "pipeline.yml"),
        "-c", str(FIXTURE_DIR / "project.yml"),
        "-o", str(custom_outdir),
    ])
    assert conf_result.exit_code == 0

    # Verify shell dir was created in custom outdir
    shell_dir = custom_outdir / "shell"
    assert shell_dir.exists()
    assert any(shell_dir.glob("*.sh"))

    # Create .sign files so run considers everything done
    for sh_file in shell_dir.glob("*.sh"):
        if not sh_file.name.endswith(".sh.run"):
            (shell_dir / (sh_file.name + ".sign")).touch()

    # Run with the same custom outdir
    run_result = runner.invoke(cli, [
        "run",
        "-p", str(FIXTURE_DIR / "pipeline.yml"),
        "-c", str(FIXTURE_DIR / "project.yml"),
        "-o", str(custom_outdir),
    ])
    assert run_result.exit_code == 0
