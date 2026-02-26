import pytest
from annomonitor.modules.namespace_resolver import NamespaceResolver


def test_parse_git_url_with_version():
    resolver = NamespaceResolver()
    result = resolver.parse("github.com/user/scrna-tasks/cellranger@v1.2.3")
    assert result.host == "github.com"
    assert result.path == "user/scrna-tasks/cellranger"
    assert result.version == "v1.2.3"
    assert result.is_local is False


def test_parse_git_url_latest():
    resolver = NamespaceResolver()
    result = resolver.parse("github.com/user/repo/task@latest")
    assert result.version == "latest"


def test_parse_git_url_no_version():
    resolver = NamespaceResolver()
    result = resolver.parse("github.com/user/repo/task")
    assert result.version == "latest"


def test_parse_local_path():
    resolver = NamespaceResolver()
    result = resolver.parse("/path/to/namespace/modulename")
    assert result.is_local is True
    assert result.local_path == "/path/to/namespace/modulename"


def test_install_dir_git(tmp_path):
    resolver = NamespaceResolver(base_dir=tmp_path)
    result = resolver.parse("github.com/user/scrna-tasks/cellranger@v1.2.3")
    install_dir = resolver.get_install_dir(result)
    expected = tmp_path / "github.com" / "user" / "scrna-tasks" / "cellranger" / "v1.2.3"
    assert install_dir == expected
