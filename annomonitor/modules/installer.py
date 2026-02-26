import shutil
import subprocess
import tempfile
from pathlib import Path

import click

from annomonitor.modules.namespace_resolver import ModuleRef, NamespaceResolver


class Installer:
    def __init__(self, namespace_resolver: NamespaceResolver | None = None):
        self.resolver = namespace_resolver or NamespaceResolver()

    def install(self, source: str, update: bool = False):
        ref = self.resolver.parse(source)

        if ref.is_local:
            self._install_local(ref)
        else:
            self._install_git(ref, update)

    def _install_local(self, ref: ModuleRef):
        src = Path(ref.local_path)
        if not src.exists():
            raise FileNotFoundError(f"Local path not found: {src}")
        click.echo(f"Local module registered: {src}")

    def _install_git(self, ref: ModuleRef, update: bool):
        install_dir = self.resolver.get_install_dir(ref)

        if install_dir.exists() and not update:
            click.echo(f"Already installed: {install_dir}")
            return

        repo_url = f"https://{ref.host}/{'/'.join(ref.path.split('/')[:2])}.git"
        task_subpath = "/".join(ref.path.split("/")[2:])

        with tempfile.TemporaryDirectory() as tmpdir:
            subprocess.run(
                ["git", "clone", "--depth", "1", repo_url, tmpdir],
                check=True,
                capture_output=True,
            )

            if ref.version != "latest":
                subprocess.run(
                    ["git", "-C", tmpdir, "checkout", ref.version],
                    check=True,
                    capture_output=True,
                )

            src = Path(tmpdir) / task_subpath if task_subpath else Path(tmpdir)
            install_dir.mkdir(parents=True, exist_ok=True)

            for item in src.iterdir():
                dest = install_dir / item.name
                if item.is_dir():
                    shutil.copytree(item, dest, dirs_exist_ok=True)
                else:
                    shutil.copy2(item, dest)

        latest_link = install_dir.parent / "latest"
        if latest_link.is_symlink():
            latest_link.unlink()
        if ref.version != "latest":
            latest_link.symlink_to(ref.version)

        click.echo(f"Installed: {ref.host}/{ref.path}@{ref.version} -> {install_dir}")
