from collections import deque


class DAGBuilder:
    def __init__(self, tasks: list[str], dependencies: dict[str, list[str]]):
        self.tasks = tasks
        self.dependencies = {t: dependencies.get(t, []) for t in tasks}
        self._levels: dict[str, int] = {}
        self._validate_and_build()

    def _validate_and_build(self):
        all_tasks = set(self.tasks)
        for task, deps in self.dependencies.items():
            for dep in deps:
                if dep not in all_tasks:
                    raise ValueError(f"Unknown dependency: {dep} for task {task}")

        in_degree = {t: 0 for t in self.tasks}
        adj: dict[str, list[str]] = {t: [] for t in self.tasks}
        for task, deps in self.dependencies.items():
            in_degree[task] = len(deps)
            for dep in deps:
                adj[dep].append(task)

        queue = deque([t for t in self.tasks if in_degree[t] == 0])
        sorted_tasks: list[str] = []

        while queue:
            node = queue.popleft()
            sorted_tasks.append(node)
            for neighbor in adj[node]:
                in_degree[neighbor] -= 1
                if in_degree[neighbor] == 0:
                    queue.append(neighbor)

        if len(sorted_tasks) != len(self.tasks):
            raise ValueError("Cycle detected in task dependencies")

        self._sorted = sorted_tasks

        for task in self._sorted:
            deps = self.dependencies[task]
            if not deps:
                self._levels[task] = 1
            else:
                self._levels[task] = max(self._levels[dep] for dep in deps) + 1

    def get_level(self, task: str) -> int:
        return self._levels[task]

    def get_numbered_names(self) -> dict[str, str]:
        level_groups: dict[int, list[str]] = {}
        for task in self._sorted:
            level = self._levels[task]
            if level not in level_groups:
                level_groups[level] = []
            level_groups[level].append(task)

        result = {}
        for level, tasks in sorted(level_groups.items()):
            for idx, task in enumerate(tasks):
                result[task] = f"{level}-{idx}-{task}"
        return result

    def topological_order(self) -> list[str]:
        return list(self._sorted)

    def get_dependencies(self, task: str) -> list[str]:
        return self.dependencies.get(task, [])
