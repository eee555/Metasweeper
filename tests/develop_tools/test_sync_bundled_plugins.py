"""Tests for syncing bundled plugins and installing their dependencies."""
from __future__ import annotations

import importlib.util
import os
import shutil
import subprocess
import sys
from pathlib import Path
from types import ModuleType

import pytest

from plugin_manager import plugin_lib_env
from plugin_manager.settings_manager import SettingsManager

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "develop_tools" / "sync_bundled_plugins.py"


def _load_sync_module() -> ModuleType:
    spec = importlib.util.spec_from_file_location("sync_bundled_plugins", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def _git(repo: Path, *args: str) -> None:
    result = subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    assert result.returncode == 0, result.stderr or result.stdout


def _make_plugin_repo(repo: Path, package_name: str, requirements: str) -> None:
    package = repo / package_name
    package.mkdir(parents=True)
    (package / "__init__.py").write_text("", encoding="utf-8")
    (package / "requirements.txt").write_text(requirements, encoding="utf-8")
    _git(repo, "init")
    _git(repo, "config", "user.email", "test@example.com")
    _git(repo, "config", "user.name", "Test")
    _git(repo, "add", ".")
    _git(repo, "commit", "-m", "initial")
    _git(repo, "remote", "add", "origin", f"https://github.com/example/{package_name}")


def test_has_effective_requirements_ignores_comments_and_blanks(tmp_path):
    module = _load_sync_module()
    empty = tmp_path / "empty.txt"
    empty.write_text("\n# comment\n   # indented comment\n\n", encoding="utf-8")
    assert not module.has_effective_requirements(empty)
    assert not module.has_effective_requirements(tmp_path / "missing.txt")

    effective = tmp_path / "effective.txt"
    effective.write_text(
        "\n# comment\nkeyring>=25.6  # inline comment\n", encoding="utf-8"
    )
    assert module.has_effective_requirements(effective)


def test_main_installs_only_effective_requirements_into_data_dir(
    tmp_path, monkeypatch, capsys
):
    module = _load_sync_module()
    source = tmp_path / "source"
    source.mkdir()
    _make_plugin_repo(source / "empty-plugin", "empty_plugin", "# no dependencies\n\n")
    _make_plugin_repo(
        source / "keyring-plugin", "keyring_plugin", "\nkeyring>=25.6\n"
    )
    dest = tmp_path / "dist" / "user_plugins"
    data_dir = tmp_path / "dist" / "data"
    calls: list[tuple[Path, Path]] = []

    def fake_install(
        actual_data_dir, requirements, *, output_callback=None, index_url=None
    ):
        assert index_url is None
        calls.append((actual_data_dir, requirements))
        if output_callback is not None:
            output_callback("fake pip output")
        return None

    monkeypatch.setattr(plugin_lib_env, "install_plugin_requirements", fake_install)
    assert module.main([
        "--source", str(source),
        "--dest", str(dest),
        "--install-deps",
        "--data-dir", str(data_dir),
    ]) == 0

    assert [requirements for _, requirements in calls] == [
        dest / "github_example_keyring_plugin" / "requirements.txt"
    ]
    assert calls[0][0] == data_dir
    output = capsys.readouterr().out
    assert "Installing dependencies for github_example_keyring_plugin" in output
    assert "Installing dependencies for github_example_empty_plugin" not in output


def test_main_forwards_explicit_index_url_without_writing_settings(
    tmp_path, monkeypatch
):
    module = _load_sync_module()
    source = tmp_path / "source"
    source.mkdir()
    _make_plugin_repo(
        source / "keyring-plugin", "keyring_plugin", "keyring>=25.6\n"
    )
    dest = tmp_path / "dist" / "user_plugins"
    data_dir = tmp_path / "dist" / "data"
    index_url = "https://pypi.org/simple"
    calls = []

    def fake_install(
        actual_data_dir, requirements, *, output_callback=None, index_url=None
    ):
        calls.append((actual_data_dir, requirements, index_url))
        return None

    monkeypatch.setattr(plugin_lib_env, "install_plugin_requirements", fake_install)
    assert module.main([
        "--source", str(source),
        "--dest", str(dest),
        "--install-deps",
        "--data-dir", str(data_dir),
        "--index-url", index_url,
    ]) == 0

    assert calls == [
        (data_dir, dest / "github_example_keyring_plugin" / "requirements.txt", index_url)
    ]
    assert not (data_dir / "plugin_manager_settings.json").exists()


def test_install_synced_dependencies_passes_index_url_to_plugin_lib_env(
    tmp_path, monkeypatch
):
    module = _load_sync_module()
    requirements = tmp_path / "requirements.txt"
    requirements.write_text("keyring>=25.6\n", encoding="utf-8")
    result = module.SyncResult(
        source=tmp_path,
        destination=tmp_path,
        module_name="keyring_plugin",
        repository="https://github.com/example/keyring_plugin",
        platform="github",
        tag="",
        commit="0" * 40,
        version="",
    )
    directories = []
    commands = []
    monkeypatch.setattr(plugin_lib_env, "find_matching_python", lambda: sys.executable)
    monkeypatch.setattr(plugin_lib_env, "is_frozen", lambda: True)
    monkeypatch.setattr(sys, "path", list(sys.path))

    def fake_run_install(command, *_):
        commands.append(list(command))
        args = command
        target_index = args.index("--target")
        directories.append(args[target_index + 1])
        return None

    monkeypatch.setattr(plugin_lib_env, "_run_install", fake_run_install)

    installed = module.install_synced_dependencies(
        [result],
        tmp_path / "data",
        index_url="https://pypi.org/simple",
        output=lambda _message: None,
    )

    assert installed == [result]
    assert directories == [str(tmp_path / "data" / "plugin_libs")]
    assert commands[0][commands[0].index("--index-url") + 1] == (
        "https://pypi.org/simple"
    )
    assert "--extra-index-url" not in commands[0]
    assert not (tmp_path / "data" / "plugin_manager_settings.json").exists()


def test_main_without_install_deps_does_not_import_pip(tmp_path, monkeypatch):
    module = _load_sync_module()
    source = tmp_path / "source"
    source.mkdir()
    _make_plugin_repo(source / "keyring-plugin", "keyring_plugin", "keyring>=25.6\n")
    monkeypatch.setattr(
        plugin_lib_env,
        "install_plugin_requirements",
        lambda *_args, **_kwargs: pytest.fail("unexpected dependency installation"),
    )
    assert module.main([
        "--source", str(source),
        "--dest", str(tmp_path / "user_plugins"),
        "--data-dir", str(tmp_path / "ignored_data"),
    ]) == 0
    assert not (tmp_path / "ignored_data").exists()


def test_main_returns_nonzero_when_dependency_install_fails(
    tmp_path, monkeypatch, capsys
):
    module = _load_sync_module()
    source = tmp_path / "source"
    source.mkdir()
    _make_plugin_repo(source / "keyring-plugin", "keyring_plugin", "keyring>=25.6\n")
    monkeypatch.setattr(
        plugin_lib_env,
        "install_plugin_requirements",
        lambda *_args, **_kwargs: "network unavailable",
    )
    assert module.main([
        "--source", str(source),
        "--dest", str(tmp_path / "user_plugins"),
        "--install-deps",
        "--data-dir", str(tmp_path / "data"),
    ]) == 1
    assert "Dependency installation failed" in capsys.readouterr().err


def test_installed_plain_library_remains_importable_after_relocation(tmp_path):
    """A pip --target directory must not embed the build path in imports."""
    package = "portable_dep"
    site_source = tmp_path / "site_source"
    package_dir = site_source / package
    package_dir.mkdir(parents=True)
    (package_dir / "__init__.py").write_text("VALUE = 42\n", encoding="utf-8")
    info = site_source / f"{package}-1.0.dist-info"
    info.mkdir()
    (info / "METADATA").write_text(
        "Metadata-Version: 2.1\nName: portable-dep\nVersion: 1.0\n",
        encoding="utf-8",
    )
    (info / "RECORD").write_text(
        f"{package}/__init__.py,,\n{package}-1.0.dist-info/METADATA,,\n"
        f"{package}-1.0.dist-info/RECORD,,\n",
        encoding="utf-8",
    )

    data_dir = tmp_path / "dist" / "data"
    data_dir.mkdir(parents=True)
    settings = SettingsManager(data_dir)
    assert settings.plugin_lib_dir == str(data_dir / "plugin_libs")
    library = Path(settings.plugin_lib_dir)
    shutil.copytree(site_source, library)
    assert not (library / "pyvenv.cfg").exists()

    relocated = tmp_path / "relocated" / "data"
    relocated.mkdir(parents=True)
    shutil.copytree(data_dir, relocated, dirs_exist_ok=True)
    relocated_library = relocated / "plugin_libs"
    target, message = plugin_lib_env.resolve_lib_path(str(relocated_library))
    assert target == relocated_library
    assert "库目录" in message

    env = os.environ.copy()
    env.pop("PYTHONPATH", None)
    env["PYTHONPATH"] = os.pathsep.join(
        (str(ROOT / "src"), str(relocated_library))
    )
    proc = subprocess.run(
        [
            sys.executable,
            "-c",
            "import portable_dep; print(portable_dep.VALUE)",
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=env,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "42"
