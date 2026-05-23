from pathlib import Path
from click.testing import CliRunner
from annopi.cli.main import cli

FIXTURE_DIR = Path(__file__).parent / "fixtures"


def test_run_requires_conf_first(tmp_path):
    runner = CliRunner()
    result = runner.invoke(cli, ["run", "-o", str(tmp_path)])
    assert result.exit_code != 0


def test_run_already_done(tmp_path):
    runner = CliRunner()

    runner.invoke(cli, [
        "conf",
        "-p", str(FIXTURE_DIR / "pipeline.yml"),
        "-c", str(FIXTURE_DIR / "project.yml"),
        "-o", str(tmp_path),
    ])

    # touch .sign for all tasks
    shell_dir = tmp_path / "shell"
    for sh_file in shell_dir.glob("*.sh"):
        (shell_dir / (sh_file.name + ".sign")).touch()

    result = runner.invoke(cli, ["run", "-o", str(tmp_path)])
    assert result.exit_code == 0
    assert "done" in result.output.lower()


def test_run_with_custom_outdir(tmp_path):
    runner = CliRunner()
    custom_outdir = tmp_path / "custom" / "output"
    custom_outdir.mkdir(parents=True)

    conf_result = runner.invoke(cli, [
        "conf",
        "-p", str(FIXTURE_DIR / "pipeline.yml"),
        "-c", str(FIXTURE_DIR / "project.yml"),
        "-o", str(custom_outdir),
    ])
    assert conf_result.exit_code == 0

    shell_dir = custom_outdir / "shell"
    assert shell_dir.exists()
    assert any(shell_dir.glob("*.sh"))

    for sh_file in shell_dir.glob("*.sh"):
        (shell_dir / (sh_file.name + ".sign")).touch()

    run_result = runner.invoke(cli, ["run", "-o", str(custom_outdir)])
    assert run_result.exit_code == 0
