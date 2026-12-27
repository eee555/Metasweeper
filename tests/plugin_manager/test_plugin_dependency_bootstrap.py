"""Focused startup dependency bootstrap tests; no real pip/network calls."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from plugin_manager import plugin_lib_env as env
from plugin_manager.settings_manager import SettingsManager


def make_venv(path: Path) -> tuple[Path, Path]:
    path.mkdir(parents=True, exist_ok=True)
    (path / "pyvenv.cfg").write_text("home = test-python\n", encoding="utf-8")
    if sys.platform == "win32":
        site = path / "Lib" / "site-packages"
        executable = path / "Scripts" / "python.exe"
    else:
        major, minor, _ = env.current_python_tag()
        site = path / "lib" / f"python{major}.{minor}" / "site-packages"
        executable = path / "bin" / "python"
    site.mkdir(parents=True)
    executable.parent.mkdir(parents=True)
    executable.write_text("test executable placeholder", encoding="utf-8")
    return site, executable


def test_startup_creates_absolute_default_without_installing(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "path", list(sys.path))
    monkeypatch.setattr(env.subprocess, "run", lambda *_a, **_kw: pytest.fail("unexpected pip"))

    result = env.prepare_plugin_dependency_environment(Path("data"))

    directory = tmp_path / "data" / "plugin_libs"
    assert result.library_path == directory
    assert result.errors == []
    assert directory.is_dir()
    assert str(directory) in sys.path
    assert SettingsManager(Path("data")).plugin_lib_dir == str(directory)


def test_default_library_can_install_without_saving_settings(tmp_path, monkeypatch):
    monkeypatch.setattr(sys, "path", list(sys.path))
    requirements = tmp_path / "requirements.txt"
    requirements.write_text("humanize>=4\n", encoding="utf-8")
    commands = []
    monkeypatch.setattr(env, "_run_install", lambda command, *_: commands.append(command))

    assert env.install_plugin_requirements(tmp_path, requirements) is None

    directory = tmp_path / "plugin_libs"
    command, = commands
    assert directory.is_dir()
    assert command[command.index("--target") + 1] == str(directory)


def test_default_library_creation_failure_can_be_retried(tmp_path, monkeypatch):
    monkeypatch.setattr(sys, "path", list(sys.path))
    directory = tmp_path / "plugin_libs"
    directory.touch()

    result = env.prepare_plugin_dependency_environment(tmp_path)
    assert result.library_path is None
    assert result.errors

    directory.unlink()
    retry = env.prepare_plugin_dependency_environment(tmp_path)
    assert retry.library_path == directory
    assert retry.errors == []


def test_existing_venv_reused_and_debugpy_detection_skips_install(tmp_path, monkeypatch):
    data_dir = tmp_path / "data"
    target = tmp_path / "shared-venv"
    site, executable = make_venv(target)
    SettingsManager(data_dir).set_plugin_lib_dir(str(target))
    monkeypatch.setattr(env, "create_venv", lambda *args: (_ for _ in ()).throw(AssertionError("must reuse venv")))
    monkeypatch.setattr(env, "_probe_python", lambda exe: env.current_python_tag())
    monkeypatch.setattr(env.subprocess, "run", lambda *a, **k: (_ for _ in ()).throw(AssertionError("unexpected pip")))
    monkeypatch.setattr(sys, "path", list(sys.path))

    result = env.prepare_plugin_dependency_environment(data_dir)

    assert result.library_path == site
    assert result.python_executable == executable
    assert result.errors == []
    assert str(site) in sys.path


def test_mismatched_existing_venv_is_not_used_for_installation(tmp_path, monkeypatch):
    data_dir = tmp_path / "data"
    target = tmp_path / "shared-venv"
    site, _ = make_venv(target)
    SettingsManager(data_dir).set_plugin_lib_dir(str(target))
    other = (env.current_python_tag()[0], env.current_python_tag()[1] + 1,
             env.current_python_tag()[2])
    monkeypatch.setattr(env, "_probe_python", lambda exe: other)
    monkeypatch.setattr(env.subprocess, "run",
                        lambda *a, **k: (_ for _ in ()).throw(
                            AssertionError("must not install into mismatched venv")))

    result = env.prepare_plugin_dependency_environment(data_dir)

    assert result.library_path == site
    assert result.python_executable is None
    assert any("does not match" in error for error in result.errors)


@pytest.mark.parametrize("venv", [False, True])
def test_manual_plugin_install_uses_selected_environment(tmp_path, monkeypatch, venv):
    data_dir = tmp_path / "data"
    target = tmp_path / "library"
    if venv:
        _, executable = make_venv(target)
        monkeypatch.setattr(env, "_probe_python", lambda _: env.current_python_tag())
    else:
        target.mkdir()
        executable = Path(sys.executable)
    SettingsManager(data_dir).set_plugin_lib_dir(str(target))
    requirement_file = tmp_path / "requirements.txt"
    requirement_file.write_text("humanize>=4,<5\n", encoding="utf-8")
    commands = []

    def fake_run(command, **kwargs):
        commands.append(command)
        assert kwargs["capture_output"] is True
        return SimpleNamespace(returncode=0, stdout="ok", stderr="")

    monkeypatch.setattr(env, "find_matching_python", lambda: sys.executable)
    monkeypatch.setattr(env.subprocess, "run", fake_run)
    monkeypatch.setattr(sys, "path", list(sys.path))

    error = env.install_plugin_requirements(data_dir, requirement_file)

    assert error is None
    if venv:
        assert commands[0][:4] == [str(executable), "-m", "pip", "install"]
        assert "--target" not in commands[0]
    else:
        assert commands[0][0] == sys.executable
        assert Path(commands[0][1]).name == "_pip_worker.py"
        assert "--only-binary=:all:" in commands[0]
        assert commands[0][4:6] == ["--target", str(target)]
    assert "--index-url" in commands[0]
    assert commands[0][commands[0].index("--index-url") + 1] == (
        "https://pypi.tuna.tsinghua.edu.cn/simple"
    )
    assert "--extra-index-url" in commands[0]
    assert commands[0][commands[0].index("--extra-index-url") + 1] == (
        "https://pypi.org/simple"
    )
    assert "--upgrade" in commands[0] and "--no-input" in commands[0]
    if venv:
        assert commands[0][-2:] == ["-r", str(requirement_file)]


def test_manual_plugin_install_can_override_index_without_writing_settings(
    tmp_path, monkeypatch,
):
    data_dir = tmp_path / "data"
    target = tmp_path / "library"
    target.mkdir()
    requirements = tmp_path / "requirements.txt"
    requirements.write_text("humanize>=4\n", encoding="utf-8")
    commands = []
    monkeypatch.setattr(env, "find_matching_python", lambda: sys.executable)
    monkeypatch.setattr(env, "is_frozen", lambda: True)
    monkeypatch.setattr(sys, "path", list(sys.path))
    monkeypatch.setattr(
        env,
        "_run_install",
        lambda command, *_: commands.append(list(command)),
    )

    assert env.install_plugin_requirements(
        data_dir,
        requirements,
        index_url="https://pypi.org/simple",
    ) is None

    assert commands[0][commands[0].index("--index-url") + 1] == (
        "https://pypi.org/simple"
    )
    assert "--extra-index-url" not in commands[0]
    assert not (data_dir / "plugin_manager_settings.json").exists()


def test_startup_only_prepares_environment_and_never_runs_pip(tmp_path, monkeypatch):
    data_dir = tmp_path / "data"
    target = tmp_path / "target"
    target.mkdir()
    SettingsManager(data_dir).set_plugin_lib_dir(str(target))
    monkeypatch.setattr(env, "find_matching_python", lambda: sys.executable)
    monkeypatch.setattr(env.subprocess, "run", lambda *a, **k: (_ for _ in ()).throw(
        AssertionError("startup must not install dependencies")))
    monkeypatch.setattr(sys, "path", list(sys.path))

    result = env.prepare_plugin_dependency_environment(data_dir)

    assert result.library_path == target
    assert result.python_executable == Path(sys.executable)
    assert result.errors == []
    assert str(target) in sys.path


@pytest.mark.parametrize("venv", [False, True])
def test_debugpy_installs_only_after_explicit_call(tmp_path, monkeypatch, venv):
    data_dir = tmp_path / "data"
    target = tmp_path / "target"
    if venv:
        _, executable = make_venv(target)
        monkeypatch.setattr(env, "_probe_python", lambda _: env.current_python_tag())
    else:
        target.mkdir()
        executable = Path(sys.executable)
        monkeypatch.setattr(env, "find_matching_python", lambda: str(executable))
    SettingsManager(data_dir).set_plugin_lib_dir(str(target))
    monkeypatch.setattr(env, "_has_debugpy", lambda path: False)
    monkeypatch.setattr(sys, "path", list(sys.path))
    commands = []

    def fake_run(command, **kwargs):
        commands.append((command, Path(command[-1]).read_text(encoding="utf-8")))
        return SimpleNamespace(returncode=0, stdout="installed", stderr="")

    monkeypatch.setattr(env.subprocess, "run", fake_run)
    assert env.prepare_plugin_dependency_environment(data_dir).errors == []
    assert commands == []

    error = env.install_debugpy(data_dir)

    assert error is None
    assert len(commands) == 1
    assert "debugpy>=1.8.20" in commands[0][1]
    assert commands[0][0][0] == str(executable)
    if venv:
        assert "--target" not in commands[0][0]
    else:
        assert commands[0][0][4:6] == ["--target", str(target)]


def test_stream_install_delivers_output_lines_in_order():
    lines = []
    command = [
        sys.executable, "-u", "-c",
        "print('Collecting example'); print('Successfully installed example')",
    ]
    assert env._run_install(command, "stream test", lines.append) is None
    assert lines == ["Collecting example", "Successfully installed example"]


def test_pip_timeout_output_is_returned_and_logged(monkeypatch):
    def timeout(*args, **kwargs):
        raise subprocess.TimeoutExpired(args[0], kwargs["timeout"], output=b"partial stdout", stderr=b"partial stderr")
    monkeypatch.setattr(env.subprocess, "run", timeout)

    error = env._run_install(["python", "-m", "pip"], "test install")

    assert error is not None
    assert "timed out" in error
    assert "partial stdout" in error and "partial stderr" in error


def test_manual_plugin_install_passes_selected_requirements_file(tmp_path, monkeypatch):
    data_dir = tmp_path / "data"
    target = tmp_path / "venv"
    make_venv(target)
    SettingsManager(data_dir).set_plugin_lib_dir(str(target))
    requirement_file = tmp_path / "requirements.txt"
    requirement_file.write_text("invalid !!!\n", encoding="utf-8")
    monkeypatch.setattr(env, "_probe_python", lambda _: env.current_python_tag())
    monkeypatch.setattr(sys, "path", list(sys.path))
    commands = []
    monkeypatch.setattr(env.subprocess, "run", lambda command, **kwargs: (
        commands.append(command) or SimpleNamespace(returncode=0, stdout="", stderr="")))

    error = env.install_plugin_requirements(data_dir, requirement_file)

    assert error is None
    assert commands[0][-2:] == ["-r", str(requirement_file)]


@pytest.mark.parametrize("command", ["demo>=1  # comment", "--no-binary=:all:",
                                     "demo @ https://example.org/source.tar.gz"])
def test_frozen_install_uses_bundled_pip_with_index_requirements(tmp_path, monkeypatch, command):
    target = tmp_path / "plugin_libs"
    target.mkdir()
    SettingsManager(tmp_path).set_plugin_lib_dir(str(target))
    requirements = tmp_path / "requirements.txt"
    requirements.write_text(command + "\n", encoding="utf-8")
    monkeypatch.setattr(env, "is_frozen", lambda: True)
    monkeypatch.setattr(env, "find_matching_python", lambda: pytest.fail("external Python searched"))
    monkeypatch.setattr(sys, "path", list(sys.path))
    calls = []

    def install(args, *_):
        calls.append(args)
        assert Path(args[-1]).read_text(encoding="utf-8") == "demo>=1\n"
        return None

    monkeypatch.setattr(env, "_run_install", install)
    result = env.prepare_plugin_dependency_environment(tmp_path)
    assert result.errors == []
    assert str(target) in sys.path
    error = env.install_plugin_requirements(tmp_path, requirements)

    if command.startswith("demo>="):
        assert error is None
        assert calls[0][:3] == [sys.executable, env.FLAG, "install"]
        assert "--only-binary=:all:" in calls[0]
        assert calls[0][calls[0].index("--target") + 1] == str(target)
        assert not Path(calls[0][-1]).exists()
    else:
        assert "requirements.txt:1" in error
        assert not calls


def test_settings_create_dependency_directory_without_python(qtbot, tmp_path, monkeypatch):
    from plugin_manager import main_window

    monkeypatch.setattr(main_window, "get_data_dir", lambda: tmp_path)
    dialog = main_window.PluginEnvironmentDialog(SettingsManager(tmp_path))
    qtbot.addWidget(dialog)
    directory = tmp_path / "plugin_libs"
    assert dialog._lib_dir_edit.text() == str(directory)
    assert dialog._create_btn.isEnabled()
    dialog._create_btn.click()
    qtbot.waitUntil(lambda: dialog._worker is None, timeout=5000)
    dialog._on_accept()

    assert directory.is_dir()
    assert not (directory / "pyvenv.cfg").exists()
    assert SettingsManager(tmp_path).plugin_lib_dir == str(directory)
