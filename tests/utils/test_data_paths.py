"""设置目录/数据目录规则、指针与迁移的单元测试。"""
from pathlib import Path

from app import data_paths


def _force_windows(monkeypatch, system_drive: str, local_appdata: Path):
    monkeypatch.setattr(data_paths.sys, "platform", "win32")
    monkeypatch.setenv("SystemDrive", system_drive)
    monkeypatch.setenv("LOCALAPPDATA", str(local_appdata))


# ── 设置目录（固定规则） ──────────────────────────────

def test_setting_dir_on_system_drive_uses_local_appdata(tmp_path, monkeypatch):
    local = tmp_path / "local"
    exe = tmp_path / "app" / "metasweeper.exe"
    _force_windows(monkeypatch, Path(tmp_path).drive or "C:", local)

    assert data_paths.resolve_setting_dir(exe) == local / "Metasweeper"


def test_setting_dir_on_other_drive_and_writable(tmp_path, monkeypatch):
    local = tmp_path / "local"
    exe = tmp_path / "app" / "metasweeper.exe"
    _force_windows(monkeypatch, "Z:", local)

    assert data_paths.resolve_setting_dir(exe) == exe.parent


def test_setting_dir_not_writable_falls_back(tmp_path, monkeypatch):
    local = tmp_path / "local"
    exe = tmp_path / "app" / "metasweeper.exe"
    _force_windows(monkeypatch, "Z:", local)
    monkeypatch.setattr(data_paths, "is_dir_writable", lambda _path: False)

    assert data_paths.resolve_setting_dir(exe) == local / "Metasweeper"


# ── 数据目录指针（存放在设置目录内） ──────────────────

def test_data_dir_defaults_to_setting_dir(tmp_path, monkeypatch):
    _force_windows(monkeypatch, Path(tmp_path).drive or "C:", tmp_path / "local")
    setting_dir = tmp_path / "setting"

    assert data_paths.read_data_dir_pointer(setting_dir) is None
    assert data_paths.resolve_data_dir(setting_dir) == setting_dir
    # 默认数据目录下录像固定为 replay
    assert data_paths.replay_dir(setting_dir) == setting_dir / "replay"


def test_pointer_lives_in_setting_dir_and_overrides(tmp_path, monkeypatch):
    _force_windows(monkeypatch, Path(tmp_path).drive or "C:", tmp_path / "local")
    setting_dir = tmp_path / "setting"
    custom = tmp_path / "custom"
    custom.mkdir()

    assert data_paths.write_data_dir_pointer(setting_dir, custom) is True
    assert data_paths.location_file(setting_dir) == (
        setting_dir / data_paths.LOCATION_FILE_NAME)
    assert data_paths.read_data_dir_pointer(setting_dir) == custom
    assert data_paths.resolve_data_dir(setting_dir) == custom

    data_paths.clear_data_dir_pointer(setting_dir)
    assert data_paths.read_data_dir_pointer(setting_dir) is None
    assert data_paths.resolve_data_dir(setting_dir) == setting_dir


def test_relative_pointer_is_ignored(tmp_path, monkeypatch):
    _force_windows(monkeypatch, Path(tmp_path).drive or "C:", tmp_path / "local")
    setting_dir = tmp_path / "setting"
    setting_dir.mkdir()
    data_paths.location_file(setting_dir).write_text(
        "path=relative/not/absolute\n", encoding="utf-8")

    assert data_paths.read_data_dir_pointer(setting_dir) is None
    assert data_paths.resolve_data_dir(setting_dir) == setting_dir


def test_missing_pointer_target_falls_back(tmp_path, monkeypatch):
    _force_windows(monkeypatch, Path(tmp_path).drive or "C:", tmp_path / "local")
    setting_dir = tmp_path / "setting"
    missing = tmp_path / "unplugged" / "Metasweeper"
    assert data_paths.write_data_dir_pointer(setting_dir, missing) is True

    # 指针存在但目录不存在：回退设置目录，不会静默使用空目录
    assert data_paths.read_data_dir_pointer(setting_dir) == missing
    assert data_paths.resolve_data_dir(setting_dir) == setting_dir


def test_unwritable_pointer_target_falls_back(tmp_path, monkeypatch):
    _force_windows(monkeypatch, Path(tmp_path).drive or "C:", tmp_path / "local")
    setting_dir = tmp_path / "setting"
    locked = tmp_path / "locked"
    locked.mkdir()
    assert data_paths.write_data_dir_pointer(setting_dir, locked) is True
    monkeypatch.setattr(
        data_paths, "is_dir_writable", lambda path: Path(path) != locked)

    assert data_paths.resolve_data_dir(setting_dir) == setting_dir


def test_corrupt_pointer_is_ignored(tmp_path, monkeypatch):
    _force_windows(monkeypatch, Path(tmp_path).drive or "C:", tmp_path / "local")
    setting_dir = tmp_path / "setting"
    setting_dir.mkdir()
    data_paths.location_file(setting_dir).write_text("[data]\n", encoding="utf-8")

    assert data_paths.read_data_dir_pointer(setting_dir) is None


# ── 旧数据发现与迁移 ──────────────────────────────────

def _make_legacy(root: Path) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    (root / "gameSetting.ini").write_text("[DEFAULT]\nlanguage=zh_CN\n", encoding="utf-8")
    (root / "record.ini").write_text("[EXPERT]\ntime=1.0\n", encoding="utf-8")
    (root / "scoreBoardSetting.ini").write_text("[DEFAULT]\nlayout=x\n", encoding="utf-8")
    (root / "stats.dat").write_bytes(b"\x00legacy")
    (root / "params.onnx").write_bytes(b"model")
    replay = root / "replay"
    replay.mkdir()
    (replay / "old.evf").write_bytes(b"old")
    (replay / "same.evf").write_bytes(b"legacy")
    data = root / "data" / "plugin_data" / "demo"
    data.mkdir(parents=True)
    (data / "config.json").write_text("{}", encoding="utf-8")
    return root


def test_legacy_data_dirs_scans_appdata_glob(tmp_path, monkeypatch):
    data_dir = tmp_path / "new"
    legacy_a = _make_legacy(tmp_path / "roaming" / "Metasweeper3.3.0")
    legacy_b = _make_legacy(tmp_path / "roaming" / "Metasweeper3.4.0-alpha")
    monkeypatch.setenv("APPDATA", str(tmp_path / "roaming"))
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "local"))

    sources = data_paths.legacy_data_dirs(tmp_path / "exe", data_dir)

    assert legacy_a in sources
    assert legacy_b in sources


def test_migrate_settings_only_copies_ini(tmp_path):
    legacy = _make_legacy(tmp_path / "legacy")
    setting_dir = tmp_path / "setting"

    report = data_paths.migrate_settings(setting_dir, [legacy])

    assert report.errors == []
    for name in data_paths.SETTING_FILES:
        assert (setting_dir / name).is_file(), name
    assert not (setting_dir / "stats.dat").exists()
    assert not (setting_dir / "replay").exists()


def test_migrate_payload_copies_stats_data_and_replay(tmp_path):
    legacy = _make_legacy(tmp_path / "legacy")
    data_dir = tmp_path / "data"
    (data_dir / "replay").mkdir(parents=True)
    (data_dir / "replay" / "same.evf").write_bytes(b"current")

    report = data_paths.migrate_payload(data_dir, [legacy])

    assert report.errors == []
    assert (data_dir / "stats.dat").read_bytes() == b"\x00legacy"
    assert (data_dir / "data" / "plugin_data" / "demo" / "config.json").is_file()
    assert (data_dir / "replay" / "same.evf").read_bytes() == b"current"
    assert (data_dir / "replay" / "old.evf").read_bytes() == b"old"
    assert not (data_dir / "gameSetting.ini").exists()


def test_migration_is_idempotent(tmp_path):
    legacy = _make_legacy(tmp_path / "legacy")
    data_dir = tmp_path / "data"
    sources = [legacy]

    first = data_paths.migrate_payload(data_dir, sources)
    data_paths.write_migration_marker(data_dir, first)
    stat_before = (data_dir / "stats.dat").stat().st_mtime_ns
    (legacy / "stats.dat").write_bytes(b"\x00newer")
    second = data_paths.migrate_payload(data_dir, sources)

    assert second.files == []
    assert second.data_entries == []
    assert second.replay_count == 0
    assert (data_dir / "stats.dat").stat().st_mtime_ns == stat_before
    assert data_paths.needs_migration(data_dir) is False


# ── 用户改数据目录时的整体迁移 ────────────────────────

def test_migrate_data_dir_copies_payload_only(tmp_path):
    old = _make_legacy(tmp_path / "old")
    new = tmp_path / "new"

    report = data_paths.migrate_data_dir(old, new)

    assert report.errors == []
    assert (new / "stats.dat").is_file()
    assert (new / "data" / "plugin_data" / "demo" / "config.json").is_file()
    assert (new / "replay" / "old.evf").is_file()
    assert (new / "replay" / "same.evf").is_file()
    # onnx 若存在也复制
    assert (new / "params.onnx").is_file()
    # 设置文件与指针不跟着数据目录走
    assert not (new / "gameSetting.ini").exists()
    assert not (new / data_paths.LOCATION_FILE_NAME).exists()
    # 源文件保留
    assert (old / "stats.dat").is_file()


def test_migrate_data_dir_is_idempotent(tmp_path):
    old = _make_legacy(tmp_path / "old")
    new = tmp_path / "new"

    first = data_paths.migrate_data_dir(old, new)
    stat_before = (new / "stats.dat").stat().st_mtime_ns
    (old / "stats.dat").write_bytes(b"\x00newer")
    second = data_paths.migrate_data_dir(old, new)

    assert first.replay_count == 2
    assert second.files == []
    assert second.data_entries == []
    assert second.replay_count == 0
    assert (new / "stats.dat").stat().st_mtime_ns == stat_before


def test_migrate_data_dir_writes_destination_marker(tmp_path):
    old = _make_legacy(tmp_path / "old")
    new = tmp_path / "new"

    report = data_paths.migrate_data_dir(old, new)
    data_paths.write_migration_marker(new, report)

    assert data_paths.needs_migration(new) is False
    assert (new / data_paths.MIGRATION_MARKER).is_file()


def test_browser_blocked_reason(tmp_path, monkeypatch):
    monkeypatch.setattr(data_paths.sys, "platform", "win32")
    program_files = tmp_path / "Program Files"
    allowed = tmp_path / "docs"
    monkeypatch.setenv("ProgramFiles", str(program_files))
    monkeypatch.setenv("APPDATA", str(tmp_path / "appdata"))
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "localappdata"))
    monkeypatch.setenv("ProgramData", str(tmp_path / "programdata"))
    monkeypatch.setenv("SystemRoot", str(tmp_path / "windows"))

    assert data_paths.browser_blocked_reason(
        program_files / "Metasweeper" / "replay") is not None
    assert data_paths.browser_blocked_reason(allowed) is None
