"""设置目录/数据目录规则、指针与迁移的单元测试。"""
from pathlib import Path

from app import data_paths


def _isolate_env(monkeypatch, tmp_path: Path) -> None:
    """把 APPDATA/LOCALAPPDATA 指到临时目录，避免扫到真实用户的历史目录。"""
    monkeypatch.setattr(data_paths.sys, "platform", "win32")
    monkeypatch.setenv("APPDATA", str(tmp_path / "roaming"))
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "local"))


# ── 设置目录（按 exe 同级写权限判定） ────────────────

def test_setting_dir_writable_exe_dir_is_used(tmp_path, monkeypatch):
    _isolate_env(monkeypatch, tmp_path)
    exe = tmp_path / "app" / "metasweeper.exe"

    report = data_paths.bootstrap(exe)

    assert report.green is True
    assert report.setting_dir == exe.parent
    assert report.data_dir == exe.parent


def test_setting_dir_not_writable_uses_local_appdata(tmp_path, monkeypatch):
    _isolate_env(monkeypatch, tmp_path)
    exe = tmp_path / "app" / "metasweeper.exe"
    exe.parent.mkdir(parents=True)
    monkeypatch.setattr(
        data_paths, "is_dir_writable", lambda path: Path(path) != exe.parent)

    report = data_paths.bootstrap(exe)

    assert report.green is False
    assert report.setting_dir == tmp_path / "local" / "Metasweeper"


# ── 数据目录指针（存放在设置目录内） ──────────────────

def test_data_dir_defaults_to_setting_dir(tmp_path, monkeypatch):
    _isolate_env(monkeypatch, tmp_path)
    setting_dir = tmp_path / "setting"

    assert data_paths.read_data_dir_pointer(setting_dir) is None
    assert data_paths.resolve_data_dir(setting_dir) == setting_dir
    # 默认数据目录下录像固定为 replay
    assert data_paths.replay_dir(setting_dir) == setting_dir / "replay"


def test_pointer_lives_in_setting_dir_and_overrides(tmp_path, monkeypatch):
    _isolate_env(monkeypatch, tmp_path)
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
    _isolate_env(monkeypatch, tmp_path)
    setting_dir = tmp_path / "setting"
    setting_dir.mkdir()
    data_paths.location_file(setting_dir).write_text(
        "path=relative/not/absolute\n", encoding="utf-8")

    assert data_paths.read_data_dir_pointer(setting_dir) is None
    assert data_paths.resolve_data_dir(setting_dir) == setting_dir


def test_missing_pointer_target_falls_back(tmp_path, monkeypatch):
    _isolate_env(monkeypatch, tmp_path)
    setting_dir = tmp_path / "setting"
    missing = tmp_path / "unplugged" / "Metasweeper"
    assert data_paths.write_data_dir_pointer(setting_dir, missing) is True

    # 指针存在但目录不存在：回退设置目录，不会静默使用空目录
    assert data_paths.read_data_dir_pointer(setting_dir) == missing
    assert data_paths.resolve_data_dir(setting_dir) == setting_dir


def test_unwritable_pointer_target_falls_back(tmp_path, monkeypatch):
    _isolate_env(monkeypatch, tmp_path)
    setting_dir = tmp_path / "setting"
    locked = tmp_path / "locked"
    locked.mkdir()
    assert data_paths.write_data_dir_pointer(setting_dir, locked) is True
    monkeypatch.setattr(
        data_paths, "is_dir_writable", lambda path: Path(path) != locked)

    assert data_paths.resolve_data_dir(setting_dir) == setting_dir


def test_corrupt_pointer_is_ignored(tmp_path, monkeypatch):
    _isolate_env(monkeypatch, tmp_path)
    setting_dir = tmp_path / "setting"
    setting_dir.mkdir()
    data_paths.location_file(setting_dir).write_text("[data]\n", encoding="utf-8")

    assert data_paths.read_data_dir_pointer(setting_dir) is None


# ── 旧位置发现与四条判定分支 ─────────────────────────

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


def _lock_exe_dir(monkeypatch, exe_dir: Path) -> None:
    """模拟“exe 同级不可写”，其它目录仍用真实探测。"""
    monkeypatch.setattr(
        data_paths, "is_dir_writable", lambda path: Path(path) != exe_dir)


def test_legacy_setting_dirs_only_versioned_appdata(tmp_path, monkeypatch):
    """迁移源只剩 %APPDATA%\\Metasweeper<版本号>。"""
    _isolate_env(monkeypatch, tmp_path)
    legacy = _make_legacy(tmp_path / "roaming" / "Metasweeper3.3.0")
    _make_legacy(tmp_path / "roaming" / "Metasweeper")            # 无版本号：不认
    _make_legacy(tmp_path / "local" / "Metasweeper3.3.0")         # LOCALAPPDATA：不认
    _make_legacy(tmp_path / "local" / "VirtualStore" / "Program Files"
                 / "Metasweeper3.3.0")                            # VirtualStore：不认
    _make_legacy(tmp_path / "app")                                # exe 同级：不认

    assert data_paths.legacy_setting_dirs() == [legacy]


def test_green_mode_with_existing_config_does_not_migrate(tmp_path, monkeypatch):
    """分支 1：exe 同级可写且已有配置 → 就地沿用，绝不回迁。"""
    _isolate_env(monkeypatch, tmp_path)
    exe = tmp_path / "app" / "metasweeper.exe"
    exe.parent.mkdir(parents=True)
    for name in data_paths.SETTING_FILES:
        (exe.parent / name).write_text("[DEFAULT]\nowner=green\n", encoding="utf-8")
    legacy = _make_legacy(tmp_path / "roaming" / "Metasweeper3.3.1")

    report = data_paths.bootstrap(exe)

    assert report.mode == data_paths.MODE_GREEN_EXISTING
    assert report.green is True
    assert report.setting_dir == exe.parent
    assert report.sources == []
    for name in data_paths.SETTING_FILES:
        assert report.action_of(name) == data_paths.KEEP
        assert (exe.parent / name).read_text(encoding="utf-8") == (
            "[DEFAULT]\nowner=green\n")
    assert report.action_of(data_paths.STATS_FILE) == data_paths.PENDING
    assert not (exe.parent / data_paths.STATS_FILE).exists()
    assert report.replay_count == 0
    assert not (exe.parent / "replay" / "old.evf").exists()
    # 旧位置保持原样，没有被搬走
    assert (legacy / data_paths.STATS_FILE).read_bytes() == b"\x00legacy"


def test_green_mode_empty_dir_creates_new(tmp_path, monkeypatch):
    """分支 2：exe 同级可写但没有配置 → 就地新建。"""
    _isolate_env(monkeypatch, tmp_path)
    exe = tmp_path / "app" / "metasweeper.exe"
    _make_legacy(tmp_path / "roaming" / "Metasweeper3.3.1")

    report = data_paths.bootstrap(exe)

    assert report.mode == data_paths.MODE_GREEN_NEW
    assert report.setting_dir == exe.parent
    assert report.data_dir == exe.parent
    for name in data_paths.SETTING_FILES:
        assert report.action_of(name) == data_paths.CREATED
        assert (exe.parent / name).stat().st_size == 0
    assert report.action_of(data_paths.STATS_FILE) == data_paths.PENDING
    assert not data_paths.location_file(exe.parent).exists()
    assert report.sources == []


def test_green_mode_deleted_ini_is_not_restored(tmp_path, monkeypatch):
    """绿色模式删掉 scoreBoardSetting.ini 后必须得到全新默认表。"""
    _isolate_env(monkeypatch, tmp_path)
    exe = tmp_path / "app" / "metasweeper.exe"
    exe.parent.mkdir(parents=True)
    (exe.parent / "gameSetting.ini").write_text(
        "[DEFAULT]\nowner=green\n", encoding="utf-8")
    (exe.parent / "record.ini").write_text(
        "[DEFAULT]\nowner=green\n", encoding="utf-8")
    legacy = _make_legacy(tmp_path / "roaming" / "Metasweeper3.3.1")

    report = data_paths.bootstrap(exe)

    target = exe.parent / "scoreBoardSetting.ini"
    assert report.mode == data_paths.MODE_GREEN_EXISTING
    assert report.action_of("scoreBoardSetting.ini") == data_paths.CREATED
    assert target.is_file()
    assert target.stat().st_size == 0
    assert target.read_bytes() != (legacy / "scoreBoardSetting.ini").read_bytes()


def test_non_writable_exe_dir_migrates_from_appdata(tmp_path, monkeypatch):
    """分支 3a：exe 同级不可写 + %APPDATA% 有配置 → 迁入 LOCALAPPDATA。"""
    _isolate_env(monkeypatch, tmp_path)
    exe = tmp_path / "app" / "metasweeper.exe"
    exe.parent.mkdir(parents=True)
    _lock_exe_dir(monkeypatch, exe.parent)
    legacy = _make_legacy(tmp_path / "roaming" / "Metasweeper3.3.1")

    report = data_paths.bootstrap(exe)

    setting_dir = tmp_path / "local" / "Metasweeper"
    assert report.mode == data_paths.MODE_LEGACY_MIGRATED
    assert report.green is False
    assert report.setting_dir == setting_dir
    assert report.data_dir == setting_dir
    assert report.sources == [legacy]
    for name in data_paths.SETTING_FILES:
        assert report.action_of(name) == data_paths.MIGRATED
        assert (setting_dir / name).read_bytes() == (legacy / name).read_bytes()
    assert report.action_of(data_paths.STATS_FILE) == data_paths.MIGRATED
    assert (setting_dir / "replay" / "old.evf").read_bytes() == b"old"
    assert (setting_dir / "data" / "plugin_data" / "demo" / "config.json").is_file()
    assert report.errors == []
    # 程序文件目录一个文件都不写
    assert list(exe.parent.iterdir()) == []


def test_non_writable_exe_dir_without_appdata_creates_new(tmp_path, monkeypatch):
    """分支 3b：exe 同级不可写 + %APPDATA% 没有任何配置 → 新建。"""
    _isolate_env(monkeypatch, tmp_path)
    exe = tmp_path / "app" / "metasweeper.exe"
    exe.parent.mkdir(parents=True)
    _lock_exe_dir(monkeypatch, exe.parent)

    report = data_paths.bootstrap(exe)

    setting_dir = tmp_path / "local" / "Metasweeper"
    assert report.mode == data_paths.MODE_LEGACY_NEW
    assert report.setting_dir == setting_dir
    for name in data_paths.SETTING_FILES:
        assert report.action_of(name) == data_paths.CREATED
        assert (setting_dir / name).stat().st_size == 0
    assert report.action_of(data_paths.STATS_FILE) == data_paths.PENDING
    assert report.errors == []
    assert list(exe.parent.iterdir()) == []


def test_green_mode_ignores_legacy_pointer(tmp_path, monkeypatch):
    """绿色模式不读 %APPDATA% 的指针，数据目录就是 exe 同级。"""
    _isolate_env(monkeypatch, tmp_path)
    exe = tmp_path / "app" / "metasweeper.exe"
    custom = tmp_path / "custom"
    custom.mkdir()
    legacy = _make_legacy(tmp_path / "roaming" / "Metasweeper3.3.1")
    (legacy / data_paths.LOCATION_FILE_NAME).write_text(
        f"path={custom}\n", encoding="utf-8")

    report = data_paths.bootstrap(exe)

    assert report.action_of(data_paths.LOCATION_FILE_NAME) == data_paths.PENDING
    assert report.data_dir == exe.parent
    assert not data_paths.location_file(exe.parent).exists()


def test_non_writable_adopts_legacy_pointer(tmp_path, monkeypatch):
    """不可写时旧指针迁入设置目录，数据目录按指针走。"""
    _isolate_env(monkeypatch, tmp_path)
    exe = tmp_path / "app" / "metasweeper.exe"
    exe.parent.mkdir(parents=True)
    _lock_exe_dir(monkeypatch, exe.parent)
    custom = tmp_path / "custom"
    custom.mkdir()
    legacy = _make_legacy(tmp_path / "roaming" / "Metasweeper3.3.1")
    (legacy / data_paths.LOCATION_FILE_NAME).write_text(
        f"path={custom}\n", encoding="utf-8")

    report = data_paths.bootstrap(exe)

    setting_dir = tmp_path / "local" / "Metasweeper"
    assert report.action_of(data_paths.LOCATION_FILE_NAME) == data_paths.MIGRATED
    assert report.setting_dir == setting_dir
    assert report.data_dir == custom
    assert (custom / data_paths.STATS_FILE).read_bytes() == b"\x00legacy"
    assert (custom / "replay" / "old.evf").is_file()
    assert (setting_dir / "gameSetting.ini").read_bytes() == (
        (legacy / "gameSetting.ini").read_bytes())


def test_legacy_migration_is_idempotent(tmp_path, monkeypatch):
    _isolate_env(monkeypatch, tmp_path)
    exe = tmp_path / "app" / "metasweeper.exe"
    exe.parent.mkdir(parents=True)
    _lock_exe_dir(monkeypatch, exe.parent)
    legacy = _make_legacy(tmp_path / "roaming" / "Metasweeper3.3.1")

    first = data_paths.bootstrap(exe)
    setting_dir = tmp_path / "local" / "Metasweeper"
    stat_before = (setting_dir / data_paths.STATS_FILE).stat().st_mtime_ns
    (legacy / "stats.dat").write_bytes(b"\x00newer")
    second = data_paths.bootstrap(exe)

    assert first.mode == data_paths.MODE_LEGACY_MIGRATED
    assert second.mode == data_paths.MODE_LEGACY_EXISTING
    assert first.errors == [] and second.errors == []
    for name in (*data_paths.SETTING_FILES, data_paths.STATS_FILE):
        assert second.action_of(name) == data_paths.KEEP
    assert second.replay_count == 0
    assert second.data_entries == []
    assert (setting_dir / data_paths.STATS_FILE).stat().st_mtime_ns == stat_before
    assert (setting_dir / data_paths.STATS_FILE).read_bytes() == b"\x00legacy"
    assert list(tmp_path.rglob(".migrated")) == []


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


def test_migrate_data_dir_writes_no_marker(tmp_path):
    old = _make_legacy(tmp_path / "old")
    new = tmp_path / "new"

    data_paths.migrate_data_dir(old, new)

    assert list(new.rglob(".migrated")) == []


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
