"""设置目录、数据目录与录像/统计文件的路径决策。

设置目录（不可配置，由安装规则决定，目录名不含版本号）：
1. exe 位于系统盘 → ``%LOCALAPPDATA%\\Metasweeper``；
2. exe 位于非系统盘且 exe 同级可写 → exe 同级（绿色软件形态）；
3. 否则 → ``%LOCALAPPDATA%\\Metasweeper``。

数据目录（可配置，默认等于设置目录）统一存放 ``replay/``、``stats.dat``、
``data/``、onnx 模型等可变内容。它的位置记在 ``<设置目录>/location.ini``，
指针永远能在设置目录里找到，不会因为数据目录自己挪走而丢失。

macOS 的可写目录仍由 superGUI 的既有分支决定，本模块不改变其行为。
"""
from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from utils.app_logger import logger

APP_DIR_NAME = "Metasweeper"
MIGRATION_MARKER = ".migrated"
LOCATION_FILE_NAME = "location.ini"
SETTING_FILES = ("gameSetting.ini", "record.ini", "scoreBoardSetting.ini")
STATS_FILE = "stats.dat"
REPLAY_DIR_NAME = "replay"
DATA_DIR_NAME = "data"
ONNX_SUFFIX = ".onnx"


# ── 基础工具 ──────────────────────────────────────────

def _drive_of(path: Path) -> str:
    drive = Path(path).drive
    return drive.rstrip("\\/").upper()


def system_drive() -> str:
    return (os.environ.get("SystemDrive") or "C:").rstrip("\\/").upper()


def local_appdata_dir() -> Path:
    """用户本机应用数据目录（Windows: %LOCALAPPDATA%）。"""
    if sys.platform == "win32":
        base = os.environ.get("LOCALAPPDATA") or os.environ.get("APPDATA")
        if base:
            return Path(base)
    return Path.home() / ".local" / "share"


def is_dir_writable(directory: Path) -> bool:
    """用一次真实的创建/删除操作判断目录是否可写。"""
    try:
        directory = Path(directory)
        directory.mkdir(parents=True, exist_ok=True)
        fd, probe = tempfile.mkstemp(prefix=".write_probe_", dir=str(directory))
        os.close(fd)
        os.unlink(probe)
        return True
    except OSError:
        return False


def same_path(a: Path, b: Path) -> bool:
    try:
        return os.path.normcase(str(Path(a).resolve())) == os.path.normcase(
            str(Path(b).resolve()))
    except OSError:
        return os.path.normcase(str(a)) == os.path.normcase(str(b))


# ── 设置目录（固定，不可配置） ────────────────────────

def resolve_setting_dir(exe_path: Path) -> Path:
    """按安装位置给出设置目录（与启动权限无关）。"""
    exe_dir = Path(exe_path).parent
    fallback = local_appdata_dir() / APP_DIR_NAME
    if sys.platform != "win32":
        return exe_dir if is_dir_writable(exe_dir) else fallback
    if _drive_of(exe_dir) == system_drive():
        return fallback
    if is_dir_writable(exe_dir):
        return exe_dir
    return fallback


# ── 数据目录指针（存放在设置目录内） ──────────────────

def location_file(setting_dir: Path) -> Path:
    """数据目录指针路径；位于设置目录，永远找得到。"""
    return Path(setting_dir) / LOCATION_FILE_NAME


def read_data_dir_pointer(setting_dir: Path) -> Path | None:
    """读取指针；文件缺失、损坏或路径不是绝对路径时返回 None。"""
    try:
        text = location_file(setting_dir).read_text(encoding="utf-8")
    except OSError:
        return None
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith(("#", ";", "[")):
            continue
        value = line.split("=", 1)[1] if "=" in line else line
        value = value.strip().strip('"').strip("'")
        if not value:
            continue
        try:
            path = Path(os.path.expandvars(os.path.expanduser(value)))
        except (OSError, ValueError):
            return None
        if path.is_absolute():
            return path
    return None


def write_data_dir_pointer(setting_dir: Path, data_dir: Path) -> bool:
    """写入指针；失败返回 False（调用方应保持原数据目录）。"""
    try:
        target = location_file(setting_dir)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(f"path={Path(data_dir)}\n", encoding="utf-8")
        return True
    except OSError as exc:
        logger.warning("写入数据目录指针失败：{}（{}）", location_file(setting_dir), exc)
        return False


def clear_data_dir_pointer(setting_dir: Path) -> None:
    """删除指针，数据目录回到默认值（= 设置目录）。"""
    try:
        location_file(setting_dir).unlink()
    except OSError:
        pass


def resolve_data_dir(setting_dir: Path) -> Path:
    """数据目录：优先用指针，缺失/失效时回退设置目录。"""
    setting_dir = Path(setting_dir)
    pointer = read_data_dir_pointer(setting_dir)
    if pointer is not None:
        if pointer.is_dir() and is_dir_writable(pointer):
            return pointer
        logger.warning(
            "配置的数据目录不可用（不存在或不可写）：{}，本次回退设置目录", pointer)
    return setting_dir


def replay_dir(data_dir: Path) -> Path:
    """录像目录固定为数据目录下的 replay。"""
    return Path(data_dir) / REPLAY_DIR_NAME


# ── 旧数据发现与迁移 ──────────────────────────────────

@dataclass
class MigrationReport:
    data_dir: Path
    sources: list[Path] = field(default_factory=list)
    files: list[str] = field(default_factory=list)
    data_entries: list[str] = field(default_factory=list)
    replay_count: int = 0
    errors: list[str] = field(default_factory=list)
    skipped: bool = False


def needs_migration(setting_dir: Path) -> bool:
    return not (Path(setting_dir) / MIGRATION_MARKER).exists()


def _looks_like_data_dir(path: Path) -> bool:
    try:
        if not path.is_dir():
            return False
        names = {child.name for child in path.iterdir()}
    except OSError:
        return False
    return bool(names & set(SETTING_FILES)) or REPLAY_DIR_NAME in names or DATA_DIR_NAME in names


def _settings_mtime(path: Path) -> float:
    try:
        return (path / "gameSetting.ini").stat().st_mtime
    except OSError:
        return 0.0


def legacy_data_dirs(exe_dir: Path, target_dir: Path) -> list[Path]:
    """按优先级列出可能存放旧数据的目录。

    覆盖：exe 同级（绿色版/旧版直接写安装目录）、``%APPDATA%\\Metasweeper*``
    （历史版本目录、名称带版本号）、UAC VirtualStore 里的写入重定向残留。
    """
    target_dir = Path(target_dir).resolve()
    candidates: list[Path] = []
    seen: set[Path] = set()

    def add(path: Path) -> None:
        try:
            resolved = Path(path).resolve()
        except OSError:
            return
        if resolved == target_dir or resolved in seen:
            return
        if _looks_like_data_dir(resolved):
            seen.add(resolved)
            candidates.append(resolved)

    add(exe_dir)
    if sys.platform == "win32":
        roaming = os.environ.get("APPDATA")
        if roaming:
            for path in Path(roaming).glob(f"{APP_DIR_NAME}*"):
                add(path)
        local = os.environ.get("LOCALAPPDATA")
        if local:
            virtual_store = Path(local) / "VirtualStore"
            for parent in ("Program Files", "Program Files (x86)"):
                for path in (virtual_store / parent).glob(f"{APP_DIR_NAME}*"):
                    add(path)
    # 最新的设置文件优先：复制“缺失文件”时由它提供基准配置。
    candidates.sort(key=_settings_mtime, reverse=True)
    return candidates


def _copy_missing_tree(src: Path, dst: Path, report: MigrationReport,
                       skip_names: tuple[str, ...] = ()) -> None:
    """递归复制缺失的文件，不覆盖目标已存在的文件。"""
    try:
        children = list(src.iterdir())
    except OSError as exc:
        report.errors.append(f"{src}: {exc}")
        return
    for child in children:
        if child.name in skip_names:
            continue
        target = dst / child.name
        try:
            if child.is_dir():
                target.mkdir(parents=True, exist_ok=True)
                _copy_missing_tree(child, target, report, skip_names)
            elif child.is_file() and not target.exists():
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(child, target)
                report.data_entries.append(str(target))
        except OSError as exc:
            report.errors.append(f"{child}: {exc}")


def migrate_settings(setting_dir: Path, sources: list[Path]) -> MigrationReport:
    """把旧目录的 ini 设置复制到设置目录（只补缺失文件）。"""
    setting_dir = Path(setting_dir)
    setting_dir.mkdir(parents=True, exist_ok=True)
    report = MigrationReport(data_dir=setting_dir, sources=list(sources))
    for src in sources:
        for name in SETTING_FILES:
            source = Path(src) / name
            target = setting_dir / name
            if source.is_file() and not target.exists():
                try:
                    shutil.copy2(source, target)
                    report.files.append(str(target))
                except OSError as exc:
                    report.errors.append(f"{source}: {exc}")
    return report


def _copy_replay_files(source_replay: Path, replay_target: Path) -> tuple[int, list[str]]:
    """把 source_replay 里的文件按并集复制到 replay_target。"""
    copied = 0
    errors: list[str] = []
    source_replay = Path(source_replay)
    if not source_replay.is_dir():
        return copied, errors
    try:
        if source_replay.resolve() == Path(replay_target).resolve():
            return copied, errors
        entries = list(source_replay.iterdir())
    except OSError as exc:
        errors.append(f"{source_replay}: {exc}")
        return copied, errors
    for entry in entries:
        if not entry.is_file():
            continue
        target = Path(replay_target) / entry.name
        if target.exists():
            continue
        try:
            Path(replay_target).mkdir(parents=True, exist_ok=True)
            shutil.copy2(entry, target)
            copied += 1
        except OSError as exc:
            errors.append(f"{entry}: {exc}")
    return copied, errors


def migrate_payload(data_dir: Path, sources: list[Path]) -> MigrationReport:
    """把旧目录的 stats.dat / data/ / replay/ 复制到数据目录。"""
    data_dir = Path(data_dir)
    data_dir.mkdir(parents=True, exist_ok=True)
    report = MigrationReport(data_dir=data_dir, sources=list(sources))
    for src in sources:
        src = Path(src)
        stats = src / STATS_FILE
        if stats.is_file() and not (data_dir / STATS_FILE).exists():
            try:
                shutil.copy2(stats, data_dir / STATS_FILE)
                report.files.append(str(data_dir / STATS_FILE))
            except OSError as exc:
                report.errors.append(f"{stats}: {exc}")
        source_data = src / DATA_DIR_NAME
        if source_data.is_dir():
            target_data = data_dir / DATA_DIR_NAME
            target_data.mkdir(parents=True, exist_ok=True)
            _copy_missing_tree(source_data, target_data, report)
        count, errors = _copy_replay_files(
            src / REPLAY_DIR_NAME, replay_dir(data_dir))
        report.replay_count += count
        report.errors.extend(errors)
    return report


def migrate_data_dir(old_dir: Path, new_dir: Path) -> MigrationReport:
    """用户改数据目录时，把 stats.dat / data/ / replay/ / onnx 整体搬到新目录。

    只复制缺失文件、不删除源文件，因此可重复调用；复制错误记录在
    ``report.errors`` 里，调用方据此决定是否提交指针变更。
    """
    old_dir = Path(old_dir)
    new_dir = Path(new_dir)
    new_dir.mkdir(parents=True, exist_ok=True)
    report = MigrationReport(data_dir=new_dir, sources=[old_dir])

    stats = old_dir / STATS_FILE
    if stats.is_file() and not (new_dir / STATS_FILE).exists():
        try:
            shutil.copy2(stats, new_dir / STATS_FILE)
            report.files.append(str(new_dir / STATS_FILE))
        except OSError as exc:
            report.errors.append(f"{stats}: {exc}")

    # onnx 模型目前随安装包放在 exe 同级的当前工作目录（见 README / 打包脚本），
    # 通常不在数据目录里；若用户自行放了一份在数据目录，则一起迁移。
    try:
        onnx_files = [p for p in old_dir.glob(f"*{ONNX_SUFFIX}") if p.is_file()]
    except OSError as exc:
        onnx_files = []
        report.errors.append(f"{old_dir}: {exc}")
    for onnx in onnx_files:
        target = new_dir / onnx.name
        if target.exists():
            continue
        try:
            shutil.copy2(onnx, target)
            report.files.append(str(target))
        except OSError as exc:
            report.errors.append(f"{onnx}: {exc}")

    source_data = old_dir / DATA_DIR_NAME
    if source_data.is_dir():
        target_data = new_dir / DATA_DIR_NAME
        target_data.mkdir(parents=True, exist_ok=True)
        _copy_missing_tree(source_data, target_data, report)

    count, errors = _copy_replay_files(
        old_dir / REPLAY_DIR_NAME, replay_dir(new_dir))
    report.replay_count += count
    report.errors.extend(errors)
    return report


def write_migration_marker(data_dir: Path, report: MigrationReport) -> None:
    """写入迁移标记，保证重复启动不会重复复制。"""
    payload = {
        "migrated_at": datetime.now().isoformat(timespec="seconds"),
        "skipped": report.skipped,
        "sources": [str(path) for path in report.sources],
        "files": report.files,
        "data_entries": len(report.data_entries),
        "replays": report.replay_count,
    }
    try:
        (Path(data_dir) / MIGRATION_MARKER).write_text(
            json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    except OSError:
        pass


# ── 浏览器受保护目录提示 ──────────────────────────────

def _blocked_roots() -> list[tuple[Path, str]]:
    if sys.platform != "win32":
        return []
    roots: list[tuple[Path, str]] = []
    for env_name, label in (
        ("ProgramFiles", "Program Files"),
        ("ProgramFiles(x86)", "Program Files (x86)"),
        ("ProgramW6432", "Program Files"),
        ("APPDATA", "AppData\\Roaming"),
        ("LOCALAPPDATA", "AppData\\Local"),
        ("ProgramData", "ProgramData"),
        ("SystemRoot", "Windows"),
    ):
        value = os.environ.get(env_name)
        if value:
            roots.append((Path(value), label))
    return roots


def browser_blocked_reason(path: Path) -> str | None:
    """若目录位于 Chromium File System Access 屏蔽区，返回中文原因。

    Chromium 对 Program Files、AppData、ProgramData、Windows 等系统目录一律
    拒绝授予读写句柄（提示“此文件夹包含系统文件”），文档/桌面/下载不受限。
    """
    try:
        target = os.path.normcase(str(Path(path).resolve()))
    except OSError:
        return None
    for root, label in _blocked_roots():
        try:
            prefix = os.path.normcase(str(root.resolve()))
        except OSError:
            continue
        if target == prefix or target.startswith(prefix + os.sep):
            return (f"该位置位于 {label}，Chromium 浏览器会把它视为受保护目录，"
                    "在网页上传录像时可能无法选择此文件夹。")
    return None
