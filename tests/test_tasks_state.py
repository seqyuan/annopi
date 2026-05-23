"""Tests for TasksState (replaces test_wrapper_generator, test_task_scheduler, test_state)."""
import pytest
from pathlib import Path
import yaml
from annopi.state.tasks_state import TasksState


@pytest.fixture
def tasks_yml(tmp_path):
    data = {
        "pipeline": "test",
        "generated_at": "2026-01-01 00:00:00",
        "tasks": {
            "1-0-task_a": {
                "runcmd": "/Volumes/data/GOPATH/bin/ata -i shell/1-0-task_a.sh -l 1 -t 2",
                "depends": [],
                "status": "pending",
            },
            "2-0-task_b": {
                "runcmd": "/Volumes/data/GOPATH/bin/ata -i shell/2-0-task_b.sh -l 1 -t 2",
                "depends": ["1-0-task_a"],
                "status": "pending",
            },
            "3-0-task_c": {
                "runcmd": "/Volumes/data/GOPATH/bin/ata -i shell/3-0-task_c.sh -l 1 -t 2",
                "depends": ["2-0-task_b"],
                "status": "pending",
            },
        },
    }
    p = tmp_path / "tasks.yml"
    p.write_text(yaml.dump(data, allow_unicode=True, sort_keys=False))
    return p


def test_get_ready_initial(tasks_yml):
    state = TasksState(tasks_yml)
    ready = state.get_ready()
    assert ready == ["1-0-task_a"]


def test_get_ready_after_first_done(tasks_yml):
    state = TasksState(tasks_yml)
    state.update_status("1-0-task_a", "done")
    ready = state.get_ready()
    assert ready == ["2-0-task_b"]


def test_failed_dependency_keeps_pending(tasks_yml):
    state = TasksState(tasks_yml)
    state.update_status("1-0-task_a", "failed")
    tasks = state.get_tasks()
    # 依赖失败的任务保持 pending，不会被调度
    assert tasks["2-0-task_b"]["status"] == "pending"
    assert tasks["3-0-task_c"]["status"] == "pending"
    # get_ready 不会返回它们
    assert state.get_ready() == []


def test_is_all_done(tasks_yml):
    state = TasksState(tasks_yml)
    for name in ["1-0-task_a", "2-0-task_b", "3-0-task_c"]:
        state.update_status(name, "done")
    assert state.is_all_done()


def test_has_failed(tasks_yml):
    state = TasksState(tasks_yml)
    state.update_status("1-0-task_a", "failed")
    assert state.has_failed()


def test_sign_not_exists(tasks_yml, tmp_path):
    state = TasksState(tasks_yml)
    assert not state.is_signed("1-0-task_a", tmp_path)


def test_sign_exists(tasks_yml, tmp_path):
    state = TasksState(tasks_yml)
    (tmp_path / "1-0-task_a.sh.sign").touch()
    assert state.is_signed("1-0-task_a", tmp_path)


def test_write_sign(tasks_yml, tmp_path):
    state = TasksState(tasks_yml)
    state.write_sign("1-0-task_a", tmp_path)
    assert (tmp_path / "1-0-task_a.sh.sign").exists()


def test_refresh_from_signs(tasks_yml, tmp_path):
    state = TasksState(tasks_yml)
    # task_a 有 sign → done；task_b 处于 running → pending；task_c 处于 failed → pending
    (tmp_path / "1-0-task_a.sh.sign").touch()
    state.update_status("2-0-task_b", "running")
    state.update_status("3-0-task_c", "failed")

    state.refresh_from_signs(tmp_path)
    tasks = state.get_tasks()
    assert tasks["1-0-task_a"]["status"] == "done"
    assert tasks["2-0-task_b"]["status"] == "pending"
    assert tasks["3-0-task_c"]["status"] == "pending"


def test_refresh_resets_failed(tasks_yml, tmp_path):
    state = TasksState(tasks_yml)
    state.update_status("1-0-task_a", "failed")

    # 重新 run，无任何 sign
    state.refresh_from_signs(tmp_path)
    tasks = state.get_tasks()
    assert tasks["1-0-task_a"]["status"] == "pending"
    assert tasks["2-0-task_b"]["status"] == "pending"
    assert tasks["3-0-task_c"]["status"] == "pending"


def test_refresh_done_without_sign_resets(tasks_yml, tmp_path):
    state = TasksState(tasks_yml)
    state.update_status("1-0-task_a", "done")
    # 没有 .sign 文件，说明 sign 被手动删除，应重置为 pending
    state.refresh_from_signs(tmp_path)
    tasks = state.get_tasks()
    assert tasks["1-0-task_a"]["status"] == "pending"


def test_update_status_timestamps(tasks_yml):
    state = TasksState(tasks_yml)
    state.update_status("1-0-task_a", "running")
    tasks = state.get_tasks()
    assert tasks["1-0-task_a"]["start_time"] is not None

    state.update_status("1-0-task_a", "done")
    tasks = state.get_tasks()
    assert tasks["1-0-task_a"]["end_time"] is not None
