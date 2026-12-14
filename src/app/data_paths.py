"""设置目录、数据目录与录像/统计文件的路径决策。

设置目录按“exe 同级是否可写”决定，不看盘符，也不假设管理员权限：

1. exe 同级可写且已有配置文件（见 ``has_config_files``）→ 绿色模式，就地沿用，
   不迁入任何旧文件；
2. exe 同级可写但没有配置文件 → 绿色模式，就地新建；
3. exe 同级不可写（典型：装在 Program Files 且非管理员运行）→ 设置目录固定为
   ``%LOCALAPPDATA%\\Metasweeper``：``%APPDATA%\\Metasweeper<版本号>`` 里有旧配置
   就迁入，没有就新建；
4. 程序文件目录（exe 同级）永不写入，除非命中第 1、2 条的可写情形。

“可写”一律实测（``is_dir_writable``：建目录 → 写临时文件 → 删除），不读盘符、
不查权限位。迁移源只保留 ``%APPDATA%\\Metasweeper<版本号>``。

数据目录（可配置，默认等于设置目录）统一存放 ``replay/``、``stats.dat``、
``data/``、onnx 模型等可变内容。它的位置记在 ``<设置目录>/location.ini``，
指针永远能在设置目录里找到，不会因为数据目录自己挪走而丢失。绿色模式下数据
目录默认就是 exe 同级；录像目录恒为数据目录下的 ``replay``。

单个配置文件的判定（``bootstrap``）只以“目标位置是否已有该文件”为依据：
目标已有 → 直接使用；目标没有 → 从旧位置迁入；两处都没有 → 新建。
整个流程幂等，不使用任何“已迁移”标记文件。

macOS 的可写目录仍由 superGUI 的既有分支决定，本模块不改变其行为。
"""
from __future__ import annotations

import os
import shutil
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

from utils.app_logger import logger

APP_DIR_NAME = "Metasweeper"
LOCATION_FILE_NAME = "location.ini"
SETTING_FILES = ("gameSetting.ini", "record.ini", "scoreBoardSetting.ini")
STATS_FILE = "stats.dat"
REPLAY_DIR_NAME = "replay"
DATA_DIR_NAME = "data"
ONNX_SUFFIX = ".onnx"
# “已有配置文件”算这几个：三个设置 ini + 统计库 + 数据目录指针。
# replay/、data/ 是数据不是配置，不作为“已有配置”的证据（见 has_config_files）。
CONFIG_FILE_NAMES = (*SETTING_FILES, STATS_FILE, LOCATION_FILE_NAME)


# ── 基础工具 ──────────────────────────────────────────

def _path_key(path: Path) -> str:
    """用于比较/去重的规范化绝对路径。"""
    try:
        return os.path.normcase(str(Path(path).resolve()))
    except OSError:
        return os.path.normcase(str(path))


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
    return _path_key(a) == _path_key(b)


# ── 设置目录（按写权限判定） ──────────────────────────

def has_config_files(directory: Path) -> bool:
    """目录里是否已有任一配置文件（绿色模式的判定依据）。

    算数的是 ``CONFIG_FILE_NAMES``：gameSetting.ini / record.ini /
    scoreBoardSetting.ini / stats.dat / location.ini 中任一存在即算“有配置”。
    ``replay/``、``data/`` 只是数据目录内容，不作为已有配置的证据。
    """
    directory = Path(directory)
    return any((directory / name).is_file() for name in CONFIG_FILE_NAMES)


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


# ── 旧数据发现与逐个文件的配置判定 ────────────────────

KEEP = "keep"            # 目标已有，直接使用，不迁移不覆盖
MIGRATED = "migrated"    # 目标没有、旧位置有，已复制过来
CREATED = "created"      # 两处都没有，已新建（ini 为空文件）
PENDING = "pending"      # 两处都没有，交给应用在需要时创建（stats.dat 等）

# 本次启动命中的判定分支，对应模块文档里的 1/2/3a/3b 四种情形
MODE_GREEN_EXISTING = "green_existing"    # 绿色模式且已有配置：就地沿用
MODE_GREEN_NEW = "green_new"              # 绿色模式且无配置：就地新建
MODE_LEGACY_EXISTING = "legacy_existing"  # 不可写且 LOCALAPPDATA 已有配置：沿用
MODE_LEGACY_MIGRATED = "legacy_migrated"  # 不可写，本次从 %APPDATA% 旧目录迁入
MODE_LEGACY_NEW = "legacy_new"            # 不可写，两处都没有：新建


@dataclass
class ConfigDecision:
    """单个配置文件的判定结果。"""
    name: str
    target: Path
    action: str
    source: Path | None = None


@dataclass
class BootstrapReport:
    """启动时逐个配置文件的判定汇总。"""
    setting_dir: Path
    data_dir: Path
    green: bool = False
    mode: str = ""  # 见 MODE_*，由 bootstrap 填写
    sources: list[Path] = field(default_factory=list)
    decisions: list[ConfigDecision] = field(default_factory=list)
    data_entries: list[str] = field(default_factory=list)
    replay_count: int = 0
    errors: list[str] = field(default_factory=list)

    def action_of(self, name: str) -> str | None:
        for decision in self.decisions:
            if decision.name == name:
                return decision.action
        return None

    def migrated_files(self) -> list[str]:
        return [str(d.target) for d in self.decisions if d.action == MIGRATED]


@dataclass
class MigrationReport:
    """用户主动切换数据目录时的搬运结果。"""
    data_dir: Path
    sources: list[Path] = field(default_factory=list)
    files: list[str] = field(default_factory=list)
    data_entries: list[str] = field(default_factory=list)
    replay_count: int = 0
    errors: list[str] = field(default_factory=list)
    skipped: bool = False


def _looks_like_data_dir(path: Path) -> bool:
    try:
        if not path.is_dir():
            return False
        names = {child.name for child in path.iterdir()}
    except OSError:
        return False
    markers = set(SETTING_FILES) | {
        LOCATION_FILE_NAME, STATS_FILE, REPLAY_DIR_NAME, DATA_DIR_NAME}
    return bool(names & markers)


def _settings_mtime(path: Path) -> float:
    try:
        return (path / "gameSetting.ini").stat().st_mtime
    except OSError:
        return 0.0


def legacy_setting_dirs(*excluded: Path) -> list[Path]:
    """旧版本存放设置的目录：``%APPDATA%\\Metasweeper<版本号>``。

    只认 Windows 的带版本号目录（旧代码 ``appdata_dir / ('Metasweeper' +
    version[1:])`` 写出的位置）；``%LOCALAPPDATA%\\Metasweeper*``、VirtualStore
    重定向残留、exe 同级都不再作为迁移源。``excluded`` 是本次的目标目录。
    """
    if sys.platform != "win32":
        return []
    base = os.environ.get("APPDATA")
    if not base:
        return []
    blocked = {_path_key(path) for path in excluded}
    candidates: list[Path] = []
    seen: set[str] = set()
    try:
        entries = list(Path(base).glob(f"{APP_DIR_NAME}*"))
    except OSError:
        return []
    for entry in entries:
        # 版本号目录才可能是旧设置目录，光秃秃的 Metasweeper 不是
        suffix = entry.name[len(APP_DIR_NAME):]
        if not suffix or not suffix[0].isdigit():
            continue
        try:
            resolved = entry.resolve()
        except OSError:
            continue
        key = _path_key(resolved)
        if key in blocked or key in seen or not _looks_like_data_dir(resolved):
            continue
        seen.add(key)
        candidates.append(resolved)
    # 最新的设置文件优先：缺文件时由它提供基准配置。
    candidates.sort(key=_settings_mtime, reverse=True)
    return candidates


def _copy_missing_tree(src: Path, dst: Path,
                       report: MigrationReport | BootstrapReport,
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


def _first_existing(sources: list[Path], name: str) -> Path | None:
    """按优先级返回旧位置里第一个存在的同名文件。"""
    for src in sources:
        candidate = Path(src) / name
        if candidate.is_file():
            return candidate
    return None


def _adopt_file(name: str, target: Path, sources: list[Path],
                report: BootstrapReport, create_empty: bool = False) -> ConfigDecision:
    """判定单个配置文件：目标已有 → 用；旧位置有 → 迁入；都没有 → 新建。"""
    target = Path(target)
    if target.exists():
        return ConfigDecision(name=name, target=target, action=KEEP)
    source = _first_existing(sources, name)
    if source is not None:
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)
            return ConfigDecision(name=name, target=target,
                                  action=MIGRATED, source=source)
        except OSError as exc:
            report.errors.append(f"{source}: {exc}")
            return ConfigDecision(name=name, target=target, action=PENDING)
    if create_empty:
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(b"")
            return ConfigDecision(name=name, target=target, action=CREATED)
        except OSError as exc:
            report.errors.append(f"{target}: {exc}")
    return ConfigDecision(name=name, target=target, action=PENDING)


def bootstrap(exe_path: Path) -> BootstrapReport:
    """按写权限决定设置目录，并逐个配置文件判定。

    设置目录的判定顺序（严格按此）：

    1. exe 同级可写且已有配置（``has_config_files``）→ 绿色模式，就地沿用；
       绝不去 ``%APPDATA%`` 找旧文件，所以删掉某个 ini 后得到的是全新默认值；
    2. exe 同级可写但没有配置 → 绿色模式，就地新建；
    3. exe 同级不可写 → 设置目录固定为 ``%LOCALAPPDATA%\\Metasweeper``，
       ``%APPDATA%\\Metasweeper<版本号>`` 里找到配置就迁入，找不到就新建；
    4. 程序文件目录永不写入，除非命中第 1、2 条（可写）。

    单个文件的判定：``location.ini`` 最先（决定数据目录），随后三个设置 ini、
    ``stats.dat``；每个文件都是“目标已有 → 保留；旧位置有 → 迁入；都没有 →
    新建”（ini 建空文件，``stats.dat`` 留给首次保存成绩）。录像 ``replay/`` 与
    插件数据 ``data/`` 只补缺失文件、不覆盖同名文件。

    绿色模式下 ``sources`` 为空，因此不会从任何旧目录迁入文件或录像。
    """
    exe_path = Path(exe_path)
    exe_dir = exe_path.parent
    green = is_dir_writable(exe_dir)
    setting_dir = exe_dir if green else local_appdata_dir() / APP_DIR_NAME
    setting_dir.mkdir(parents=True, exist_ok=True)
    existing_config = has_config_files(setting_dir)
    report = BootstrapReport(
        setting_dir=setting_dir, data_dir=setting_dir, green=green)
    report.sources = [] if green else legacy_setting_dirs(setting_dir)

    # 数据目录的位置依赖指针，指针必须最先判定
    report.decisions.append(_adopt_file(
        LOCATION_FILE_NAME, location_file(setting_dir), report.sources, report))
    data_dir = resolve_data_dir(setting_dir)
    data_dir.mkdir(parents=True, exist_ok=True)
    report.data_dir = data_dir
    # 数据目录本身是本次目标，不能再被当成旧位置
    report.sources = [src for src in report.sources
                      if not same_path(src, data_dir)]

    for name in SETTING_FILES:
        report.decisions.append(_adopt_file(
            name, setting_dir / name, report.sources, report, create_empty=True))

    report.decisions.append(_adopt_file(
        STATS_FILE, data_dir / STATS_FILE, report.sources, report))

    for src in report.sources:
        src = Path(src)
        source_data = src / DATA_DIR_NAME
        if source_data.is_dir():
            target_data = data_dir / DATA_DIR_NAME
            target_data.mkdir(parents=True, exist_ok=True)
            _copy_missing_tree(source_data, target_data, report)
        count, errors = _copy_replay_files(
            src / REPLAY_DIR_NAME, replay_dir(data_dir))
        report.replay_count += count
        report.errors.extend(errors)

    if green:
        report.mode = MODE_GREEN_EXISTING if existing_config else MODE_GREEN_NEW
    elif existing_config:
        report.mode = MODE_LEGACY_EXISTING
    elif any(d.action == MIGRATED for d in report.decisions):
        report.mode = MODE_LEGACY_MIGRATED
    else:
        report.mode = MODE_LEGACY_NEW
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
