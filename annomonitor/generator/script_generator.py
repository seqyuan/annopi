from pathlib import Path


class ScriptGenerator:
    def __init__(self, shell_dir: Path):
        self.shell_dir = Path(shell_dir)

    def generate_task_script(self, numbered_name: str, commands: list[str]) -> Path:
        self.shell_dir.mkdir(parents=True, exist_ok=True)
        path = self.shell_dir / f"{numbered_name}.sh"
        path.write_text("\n".join(commands) + "\n")
        return path
