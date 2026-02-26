from annomonitor.executor.dag_builder import DAGBuilder
from annomonitor.state.log_manager import LogManager
from annomonitor.state.sign_checker import SignChecker
from annomonitor.executor.process_monitor import ProcessMonitor


class TaskScheduler:
    def __init__(
        self,
        dag: DAGBuilder,
        log: LogManager,
        sign_checker: SignChecker,
        process_monitor: ProcessMonitor | None = None,
    ):
        self.dag = dag
        self.log = log
        self.sign_checker = sign_checker
        self.process_monitor = process_monitor or ProcessMonitor()
        self.numbered_names = dag.get_numbered_names()
        self.name_to_task = {v: k for k, v in self.numbered_names.items()}

    def refresh_statuses(self):
        entries = self.log.read_all()
        for task_name, numbered_name in self.numbered_names.items():
            entry = entries.get(numbered_name)
            if entry is None:
                continue
            if self.sign_checker.is_done(numbered_name):
                if entry.status != "done":
                    self.log.update(numbered_name, status="done")
            elif entry.status == "running":
                if not self.process_monitor.is_alive(entry.pid):
                    self.log.update(numbered_name, status="failed")

    def get_ready_tasks(self) -> list[str]:
        self.refresh_statuses()
        entries = self.log.read_all()
        ready = []

        for task_name in self.dag.topological_order():
            numbered_name = self.numbered_names[task_name]
            entry = entries.get(numbered_name)
            if entry is None:
                continue
            if entry.status in ("done", "running", "failed", "blocked"):
                continue

            deps = self.dag.get_dependencies(task_name)
            all_deps_done = all(
                entries.get(self.numbered_names[d], None) is not None
                and entries[self.numbered_names[d]].status == "done"
                for d in deps
            )
            any_dep_failed = any(
                entries.get(self.numbered_names[d], None) is not None
                and entries[self.numbered_names[d]].status in ("failed", "blocked")
                for d in deps
            )

            if any_dep_failed:
                if entry.status != "blocked":
                    self.log.update(numbered_name, status="blocked")
                continue

            if all_deps_done:
                ready.append(task_name)

        return ready

    def is_all_done(self) -> bool:
        entries = self.log.read_all()
        return all(e.status == "done" for e in entries.values())

    def has_failed(self) -> bool:
        entries = self.log.read_all()
        return any(e.status in ("failed", "blocked") for e in entries.values())

    def has_running(self) -> bool:
        entries = self.log.read_all()
        return any(e.status == "running" for e in entries.values())
