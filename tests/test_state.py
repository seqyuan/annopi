import pytest
from pathlib import Path
from annomonitor.state.sign_checker import SignChecker
from annomonitor.state.log_manager import LogManager, TaskStatus


@pytest.fixture
def tmp_shell_dir(tmp_path):
    shell_dir = tmp_path / "shell"
    shell_dir.mkdir()
    return shell_dir


def test_sign_not_exists(tmp_shell_dir):
    checker = SignChecker(tmp_shell_dir)
    assert checker.is_done("1-0-cellranger") is False


def test_sign_exists(tmp_shell_dir):
    (tmp_shell_dir / "1-0-cellranger.sh.sign").touch()
    checker = SignChecker(tmp_shell_dir)
    assert checker.is_done("1-0-cellranger") is True


def test_log_init(tmp_shell_dir):
    log = LogManager(tmp_shell_dir / "pipeline.log")
    log.init_tasks(["1-0-cellranger", "2-0-qc"])
    entries = log.read_all()
    assert len(entries) == 2
    assert entries["1-0-cellranger"].status == "pending"
    assert entries["2-0-qc"].status == "pending"


def test_log_update_status(tmp_shell_dir):
    log = LogManager(tmp_shell_dir / "pipeline.log")
    log.init_tasks(["1-0-cellranger"])
    log.update("1-0-cellranger", status="running", pid=12345)
    entries = log.read_all()
    assert entries["1-0-cellranger"].status == "running"
    assert entries["1-0-cellranger"].pid == 12345


def test_log_update_done(tmp_shell_dir):
    log = LogManager(tmp_shell_dir / "pipeline.log")
    log.init_tasks(["1-0-cellranger"])
    log.update("1-0-cellranger", status="running", pid=12345)
    log.update("1-0-cellranger", status="done")
    entries = log.read_all()
    assert entries["1-0-cellranger"].status == "done"
    assert entries["1-0-cellranger"].end_time is not None


def test_log_persistence(tmp_shell_dir):
    log_path = tmp_shell_dir / "pipeline.log"
    log1 = LogManager(log_path)
    log1.init_tasks(["1-0-cellranger"])
    log1.update("1-0-cellranger", status="running", pid=99)

    log2 = LogManager(log_path)
    entries = log2.read_all()
    assert entries["1-0-cellranger"].status == "running"
    assert entries["1-0-cellranger"].pid == 99
