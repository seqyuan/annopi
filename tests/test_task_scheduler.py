import pytest
from pathlib import Path
from annomonitor.executor.task_scheduler import TaskScheduler
from annomonitor.executor.dag_builder import DAGBuilder
from annomonitor.state.log_manager import LogManager
from annomonitor.state.sign_checker import SignChecker


@pytest.fixture
def tmp_shell_dir(tmp_path):
    shell_dir = tmp_path / "shell"
    shell_dir.mkdir()
    return shell_dir


@pytest.fixture
def simple_dag():
    tasks = ["cellranger", "qc"]
    deps = {"qc": ["cellranger"]}
    return DAGBuilder(tasks, deps)


def test_get_ready_tasks_initial(tmp_shell_dir, simple_dag):
    log = LogManager(tmp_shell_dir / "pipeline.log")
    numbered = simple_dag.get_numbered_names()
    log.init_tasks(list(numbered.values()))
    sign_checker = SignChecker(tmp_shell_dir)
    scheduler = TaskScheduler(simple_dag, log, sign_checker)
    ready = scheduler.get_ready_tasks()
    assert "cellranger" in ready
    assert "qc" not in ready


def test_get_ready_tasks_after_dep_done(tmp_shell_dir, simple_dag):
    log = LogManager(tmp_shell_dir / "pipeline.log")
    numbered = simple_dag.get_numbered_names()
    log.init_tasks(list(numbered.values()))
    sign_checker = SignChecker(tmp_shell_dir)
    (tmp_shell_dir / f"{numbered['cellranger']}.sh.sign").touch()
    log.update(numbered["cellranger"], status="done")
    scheduler = TaskScheduler(simple_dag, log, sign_checker)
    ready = scheduler.get_ready_tasks()
    assert "qc" in ready


def test_blocked_by_failed(tmp_shell_dir, simple_dag):
    log = LogManager(tmp_shell_dir / "pipeline.log")
    numbered = simple_dag.get_numbered_names()
    log.init_tasks(list(numbered.values()))
    sign_checker = SignChecker(tmp_shell_dir)
    log.update(numbered["cellranger"], status="failed")
    scheduler = TaskScheduler(simple_dag, log, sign_checker)
    ready = scheduler.get_ready_tasks()
    assert "qc" not in ready
    assert "cellranger" not in ready


def test_all_done(tmp_shell_dir, simple_dag):
    log = LogManager(tmp_shell_dir / "pipeline.log")
    numbered = simple_dag.get_numbered_names()
    log.init_tasks(list(numbered.values()))
    sign_checker = SignChecker(tmp_shell_dir)
    for name, num_name in numbered.items():
        (tmp_shell_dir / f"{num_name}.sh.sign").touch()
        log.update(num_name, status="done")
    scheduler = TaskScheduler(simple_dag, log, sign_checker)
    assert scheduler.is_all_done() is True


def test_has_failed(tmp_shell_dir, simple_dag):
    log = LogManager(tmp_shell_dir / "pipeline.log")
    numbered = simple_dag.get_numbered_names()
    log.init_tasks(list(numbered.values()))
    sign_checker = SignChecker(tmp_shell_dir)
    log.update(numbered["cellranger"], status="failed")
    scheduler = TaskScheduler(simple_dag, log, sign_checker)
    assert scheduler.has_failed() is True
