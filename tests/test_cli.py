from annomonitor.cli.main import cli


def test_cli_help(runner):
    result = runner.invoke(cli, ["--help"])
    assert result.exit_code == 0
    assert "conf" in result.output
    assert "run" in result.output
    assert "install" in result.output
