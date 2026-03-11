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


@pytest.fixture
def path_ref_dir(tmp_path):
    task_dir = tmp_path / "path_tasks" / "my_task"
    task_dir.mkdir(parents=True)
    task_yml = {
        "name": "my_task",
        "command": "path_ref_script.sh",
        "resources": {"cpu": 4, "executor": "local"},
        "annotask": {"lines": 1, "threads": 2},
    }
    (task_dir / "task.yml").write_text(yaml.dump(task_yml))
    return task_dir


def test_load_from_path_reference(path_ref_dir):
    inline_tasks = {
        "my_task": {
            "path": str(path_ref_dir),
        }
    }
    loader = TaskLoader(inline_tasks=inline_tasks)
    tasks = loader.load_all()
    assert "my_task" in tasks
    assert tasks["my_task"]["command"] == "path_ref_script.sh"
    assert tasks["my_task"]["resources"]["cpu"] == 4


def test_inline_fields_override_path_reference(path_ref_dir):
    inline_tasks = {
        "my_task": {
            "path": str(path_ref_dir),
            "resources": {"cpu": 32, "executor": "qsubsge"},
        }
    }
    loader = TaskLoader(inline_tasks=inline_tasks)
    tasks = loader.load_all()
    assert tasks["my_task"]["command"] == "path_ref_script.sh"
    assert tasks["my_task"]["resources"]["cpu"] == 32
    assert tasks["my_task"]["resources"]["executor"] == "qsubsge"


def test_path_reference_overrides_import(module_dir, path_ref_dir):
    inline_tasks = {
        "cellranger": {
            "path": str(path_ref_dir),
        }
    }
    loader = TaskLoader(
        inline_tasks=inline_tasks,
        imports=["github.com/user/repo/cellranger@v1.0.0"],
        global_modules_dir=module_dir,
    )
    tasks = loader.load_all()
    # path ref should override the import
    assert tasks["cellranger"]["command"] == "path_ref_script.sh"


def test_path_reference_nonexistent_raises_error(tmp_path):
    inline_tasks = {
        "missing_task": {
            "path": str(tmp_path / "nonexistent"),
        }
    }
    loader = TaskLoader(inline_tasks=inline_tasks)
    with pytest.raises(FileNotFoundError, match="task.yml not found"):
        loader.load_all()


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


def test_collect_deps_from_task_defaults(tmp_path):
    task_dir = tmp_path / "task_with_deps"
    task_dir.mkdir(parents=True)
    task_yml = {
        "name": "my_task",
        "command": "run.sh",
        "deps": [
            {"name": "cellranger", "default": "/opt/cellranger"},
            {"name": "reference", "default": "/data/ref"},
        ],
    }
    (task_dir / "task.yml").write_text(yaml.dump(task_yml))

    inline_tasks = {"my_task": {"path": str(task_dir)}}
    loader = TaskLoader(inline_tasks=inline_tasks)
    merged_deps, source_map = loader.collect_deps({})

    assert merged_deps["cellranger"] == "/opt/cellranger"
    assert merged_deps["reference"] == "/data/ref"
    assert "task.yml default" in source_map["cellranger"]


def test_collect_deps_pipeline_overrides_task(tmp_path):
    task_dir = tmp_path / "task_with_deps"
    task_dir.mkdir(parents=True)
    task_yml = {
        "name": "my_task",
        "command": "run.sh",
        "deps": [{"name": "cellranger", "default": "/opt/cellranger"}],
    }
    (task_dir / "task.yml").write_text(yaml.dump(task_yml))

    inline_tasks = {"my_task": {"path": str(task_dir)}}
    loader = TaskLoader(inline_tasks=inline_tasks)
    pipeline_deps = {"cellranger": "/custom/cellranger"}
    merged_deps, source_map = loader.collect_deps(pipeline_deps)

    assert merged_deps["cellranger"] == "/custom/cellranger"
    assert source_map["cellranger"] == "pipeline.yml"


def test_collect_deps_multiple_tasks_same_name(tmp_path):
    task1_dir = tmp_path / "task1"
    task1_dir.mkdir(parents=True)
    task1_yml = {
        "name": "task1",
        "command": "run1.sh",
        "deps": [{"name": "tool", "default": "/opt/tool1"}],
    }
    (task1_dir / "task.yml").write_text(yaml.dump(task1_yml))

    task2_dir = tmp_path / "task2"
    task2_dir.mkdir(parents=True)
    task2_yml = {
        "name": "task2",
        "command": "run2.sh",
        "deps": [{"name": "tool", "default": "/opt/tool2"}],
    }
    (task2_dir / "task.yml").write_text(yaml.dump(task2_yml))

    inline_tasks = {
        "task1": {"path": str(task1_dir)},
        "task2": {"path": str(task2_dir)},
    }
    loader = TaskLoader(inline_tasks=inline_tasks)
    merged_deps, _ = loader.collect_deps({})

    # First-seen default wins
    assert merged_deps["tool"] == "/opt/tool1"
