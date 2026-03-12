from pathlib import Path


class SignChecker:
    def __init__(self, shell_dir: Path):
        self.shell_dir = Path(shell_dir)

    def is_done(self, numbered_name: str) -> bool:
        return (self.shell_dir / f"{numbered_name}.sh.sign").exists()
