import subprocess
import sys
import time
from pathlib import Path

import click

from annomonitor.config.pipeline_parser import parse_pipeline_config
from annomonitor.executor.dag_builder import DAGBuilder
from annomonitor.executor.process_monitor import ProcessMonitor
from annomonitor.executor.task_scheduler import TaskScheduler
from annomonitor.state.log_manager import LogManager
from annomonitor.state.sign_checker import SignChecker


def run_pipeline(pipeline_path: str, config_path: str, outdir: str, interval: int):
    pipeline = parse_pipeline_config(Path(pipeline_path))
    shell_dir = Path(outdir) / "shell"

    if not shell_dir.exists():
        click.echo("Error: shell directory not found. Run 'annomonitor conf' first.")
        sys.exit(1)

    task_names = list(pipeline.tasks.keys())
    dag = DAGBuilder(task_names, pipeline.dependencies)
    numbered_names = dag.get_numbered_names()

    log = LogManager(shell_dir / "pipeline.log")
    log.init_tasks(list(numbered_names.values()))
    sign_checker = SignChecker(shell_dir)
    process_monitor = ProcessMonitor()

    scheduler = TaskScheduler(dag, log, sign_checker, process_monitor)

    click.echo(f"Starting pipeline with {len(task_names)} tasks...")

    scheduler.refresh_statuses()

    while True:
        if scheduler.is_all_done():
            click.echo("All tasks completed successfully.")
            sys.exit(0)

        if scheduler.has_failed() and not scheduler.has_running():
            entries = log.read_all()
            failed = [k for k, v in entries.items() if v.status in ("failed", "blocked")]
            click.echo(f"Pipeline stopped. Failed/blocked tasks: {', '.join(failed)}")
            sys.exit(1)

        ready = scheduler.get_ready_tasks()
        for task_name in ready:
            numbered_name = numbered_names[task_name]
            run_script = shell_dir / f"{numbered_name}.sh.run"
            if not run_script.exists():
                click.echo(f"Warning: {run_script} not found, skipping")
                continue

            click.echo(f"Launching {numbered_name}...")
            proc = subprocess.Popen(
                ["bash", str(run_script)],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            log.update(numbered_name, status="running", pid=proc.pid)

        time.sleep(interval)
