import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import click

from annopi.state.tasks_state import TasksState


def _run_task(numbered_name: str, runcmd: str, state: TasksState, shell_dir: Path) -> str:
    """在线程里执行单个任务，返回 'done' 或 'failed'。"""
    state.update_status(numbered_name, "running")
    result = subprocess.run(runcmd, shell=True, cwd=shell_dir.parent)
    if result.returncode == 0:
        state.write_sign(numbered_name, shell_dir)
        state.update_status(numbered_name, "done")
        return "done"
    else:
        state.update_status(numbered_name, "failed")
        return "failed"


def run_pipeline(outdir: str):
    outdir = Path(outdir)
    tasks_path = outdir / "tasks.yml"
    shell_dir = outdir / "shell"

    if not tasks_path.exists():
        click.echo("Error: tasks.yml not found. Run 'annopi conf' first.")
        sys.exit(1)

    state = TasksState(tasks_path)
    # 启动时根据 .sign 文件修正状态，处理上次中断的 running 任务
    state.refresh_from_signs(shell_dir)

    if state.is_all_done():
        click.echo("All tasks already done.")
        sys.exit(0)

    click.echo(f"Starting pipeline with {len(state.get_tasks())} tasks...")

    futures: dict = {}

    with ThreadPoolExecutor() as executor:
        while True:
            if state.is_all_done():
                click.echo("All tasks completed successfully.")
                sys.exit(0)

            if state.has_failed() and not state.has_running():
                tasks = state.get_tasks()
                failed = [n for n, t in tasks.items() if t["status"] == "failed"]
                click.echo(f"Pipeline stopped. Failed: {', '.join(failed)}")
                sys.exit(1)

            # 提交所有 ready 的任务
            for numbered_name in state.get_ready():
                if numbered_name in futures:
                    continue
                runcmd = state.get_tasks()[numbered_name]["runcmd"]
                click.echo(f"Launching {numbered_name}...")
                future = executor.submit(_run_task, numbered_name, runcmd, state, shell_dir)
                futures[numbered_name] = future

            # 等待任意一个完成再继续循环
            if futures:
                done_iter = as_completed(list(futures.values()), timeout=1)
                try:
                    next(done_iter)
                except StopIteration:
                    pass
                except TimeoutError:
                    pass

            # 清理已完成的 future
            futures = {n: f for n, f in futures.items() if not f.done()}
