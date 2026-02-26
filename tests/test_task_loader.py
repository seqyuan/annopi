import pytest
from pathlib import Path
from annomonitor.config.task_loader import TaskLoader

import yaml


@pytest.fixture
def module_dir(tmp_path):
    mod_dir = tmp_path / "modules" / "github.com" / "user" / "repo" / "cellranger" / "v1.0.0"
    mod_dir.mkdir(parents=True)
    task_yml = {
        "name": "cellranger",
        "params": {"ref": "${config.Para.Para_ref}"},
        "command": "cellranger count --ref=${ref}",
        "resources": {"cpu": 8, "executor": "qsubsge"},
        "annotask": {"lines": 1, "threads": 3},
    }
    (mod_dir / "task.yml").write_text(yaml.dump(task_yml))
    return tmp_path / "modules"


@pytest.fixture
def project_tasks_dir(tmp_path):
    task_dir = tmp_path / "project" / "tasks" / "local_task"
    task_dir.mkdir(parents=True)
    task_yml = {
        "name": "local_task",
        "command": "local_script.sh",
        "resources": {"executor": "local"},
        "annotask": {"lines": 1, "threads": 1},
    }
    (task_dir / "task.yml").write_text(yaml.dump(task_yml))
    return tmp_path / "project"


def test_load_inline_task():
    inline_tasks = {
        "cellranger": {
            "name": "cellranger",
            "command": "inline_cellranger",
            "resources": {"cpu": 16},
        }
    }
    loader = TaskLoader(inline_tasks=inline_tasks)
    tasks = loader.load_all()
    assert tasks["cellranger"]["command"] == "inline_cellranger"


def test_load_from_global_modules(module_dir):
    loader = TaskLoader(
        imports=["github.com/user/repo/cellranger@v1.0.0"],
        global_modules_dir=module_dir,
    )
    tasks = loader.load_all()
    assert "cellranger" in tasks
    assert tasks["cellranger"]["resources"]["cpu"] == 8


def test_inline_overrides_import(module_dir):
    inline_tasks = {
        "cellranger": {
            "name": "cellranger",
            "command": "override_cmd",
            "resources": {"cpu": 99},
        }
    }
    loader = TaskLoader(
        inline_tasks=inline_tasks,
        imports=["github.com/user/repo/cellranger@v1.0.0"],
        global_modules_dir=module_dir,
    )
    tasks = loader.load_all()
    assert tasks["cellranger"]["resources"]["cpu"] == 99
