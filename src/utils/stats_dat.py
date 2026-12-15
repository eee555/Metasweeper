"""stats.dat 的读写、版本号与 v0 → v1 迁移。

文件布局：``[1 字节版本号][记录]*``，每条记录 = ``[2 字节长度][12 字节 nonce][16 字节 tag][密文]``。

- 版本 0：``StatsRecord`` 固定头 84 字节（``mode`` 之后 ``is_official``、``is_fair`` 各占 1 字节，
  没有 ``nf``）。
- 版本 1：固定头 83 字节（``mode`` 之后是 1 字节 flags：bit0=is_official、bit1=is_fair、
  bit2=nf，其余位保留写 0），即 ``utils.protocol.StatsRecord.encode/decode``。

``utils.protocol`` 只认识当前版本；旧布局的知识只出现在本模块的解析/迁移路径里。

**读路径一律不写文件**：:func:`read_records` 遇到版本 0 文件时在内存里按版本 0 解析，
不迁移、不落盘、不留临时文件。导入的外部文件因此始终保持原样。

**只有写路径才升级**：:func:`append_record` 在追加前调用 :func:`ensure_migrated`，若发现
库仍是版本 0，先在同目录把原始字节原子复制成 ``stats.dat.v0.bak``（已存在则不覆盖），
再把版本 0 文件整体重写成版本 1（同目录临时文件 + fsync + ``os.replace``），最后追加新记录。
版本 0 记录物理上没有 ``nf``，真实盲扫状态已无法还原，升级时按 ``nf = (rce == 0)`` 近似
填充——这是历史数据的近似值，不是状态机口径。
"""
from __future__ import annotations

import logging
import os
import struct
import tempfile
from pathlib import Path
from time import perf_counter

from cryptography.exceptions import InvalidTag

from shared_types.aes_gcm import GCMCipher, encrypt_gcm

from utils.protocol import StatsRecord

logger = logging.getLogger(__name__)

#: 当前写出的 stats.dat 版本号（文件第 0 字节）。
STATS_DAT_VERSION = 1
#: 读取端接受的版本号：0 只在内存里按版本 0 解析，写路径才升级成 1。
SUPPORTED_VERSIONS = (0, STATS_DAT_VERSION)
#: 版本 0 库升级前留下的原始字节备份（同目录，只留一份）。
BACKUP_SUFFIX = ".v0.bak"

_MAX_RECORD_BLOB = 0xFFFF


class StatsDatError(Exception):
    """stats.dat 版本不支持、结构损坏或记录无法解析。"""


def read_version(path) -> int | None:
    """返回文件头版本号；文件不存在或为空时返回 None。"""
    path = Path(path)
    if not path.exists() or path.stat().st_size == 0:
        return None
    with open(path, 'rb') as handle:
        head = handle.read(1)
    return head[0] if head else None


def decode_v0(data: bytes) -> StatsRecord:
    """解析版本 0 记录（84 字节固定头），用于迁移。

    版本 0 没有 ``nf`` 字段，按 ``nf = (rce == 0)`` 近似填充；迁移落盘写回的就是这个值。
    """
    ptr = 0
    game_state = int.from_bytes(data[ptr:ptr+1], 'big'); ptr += 1
    row = int.from_bytes(data[ptr:ptr+1], 'big'); ptr += 1
    column = int.from_bytes(data[ptr:ptr+1], 'big'); ptr += 1
    mine_num = int.from_bytes(data[ptr:ptr+2], 'big'); ptr += 2
    rtime_ms = int.from_bytes(data[ptr:ptr+4], 'big'); ptr += 4
    left = int.from_bytes(data[ptr:ptr+4], 'big'); ptr += 4
    right = int.from_bytes(data[ptr:ptr+4], 'big'); ptr += 4
    double = int.from_bytes(data[ptr:ptr+4], 'big'); ptr += 4
    rce = int.from_bytes(data[ptr:ptr+4], 'big'); ptr += 4
    lce = int.from_bytes(data[ptr:ptr+4], 'big'); ptr += 4
    dce = int.from_bytes(data[ptr:ptr+4], 'big'); ptr += 4
    bbbv = int.from_bytes(data[ptr:ptr+2], 'big'); ptr += 2
    bbbv_solved = int.from_bytes(data[ptr:ptr+2], 'big'); ptr += 2
    zini = int.from_bytes(data[ptr:ptr+2], 'big'); ptr += 2
    flag = int.from_bytes(data[ptr:ptr+4], 'big'); ptr += 4
    path_value = struct.unpack('!d', data[ptr:ptr+8])[0]; ptr += 8
    pluck = struct.unpack('!d', data[ptr:ptr+8])[0]; ptr += 8
    start_time = int.from_bytes(data[ptr:ptr+8], 'big'); ptr += 8
    mode = int.from_bytes(data[ptr:ptr+1], 'big'); ptr += 1
    is_official = data[ptr] == 1; ptr += 1
    is_fair = data[ptr] == 1; ptr += 1
    op = int.from_bytes(data[ptr:ptr+2], 'big'); ptr += 2
    isl = int.from_bytes(data[ptr:ptr+2], 'big'); ptr += 2
    short_md5 = data[ptr:ptr+8]; ptr += 8
    board_len = int.from_bytes(data[ptr:ptr+2], 'big'); ptr += 2
    board_bytes = data[ptr:ptr+board_len]; ptr += board_len
    if ptr != len(data):
        raise ValueError(f"记录长度不符：解析 {ptr} 字节，实际 {len(data)} 字节")
    return StatsRecord(
        game_state=game_state, row=row, column=column,
        mine_num=mine_num, rtime_ms=rtime_ms,
        left=left, right=right, double=double,
        rce=rce, lce=lce, dce=dce,
        bbbv=bbbv, bbbv_solved=bbbv_solved,
        zini=zini, flag=flag,
        path=path_value, start_time=start_time, mode=mode,
        is_official=is_official, is_fair=is_fair, nf=rce == 0,
        op=op, isl=isl, pluck=pluck,
        short_md5=short_md5, board_bytes=board_bytes,
    )


def read_records(path, key, on_progress=None) -> list[StatsRecord]:
    """读取全部记录（纯只读，绝不改动文件）。

    版本 0 文件在内存里按版本 0 布局解析，不做迁移、不落盘、不留临时文件。
    严格失败：版本不支持、长度字段不完整、记录被截断、GCM 认证失败、解析失败都会抛
    :class:`StatsDatError`，由调用方提示用户，绝不静默丢记录。
    """
    path = Path(path)
    version = read_version(path)
    if version is None:
        return []
    if version not in SUPPORTED_VERSIONS:
        raise StatsDatError(f"不支持的 stats.dat 版本 (v{version})")

    cipher = GCMCipher(key)
    total = path.stat().st_size
    records: list[StatsRecord] = []
    with open(path, 'rb') as handle:
        handle.read(1)
        while True:
            len_bytes = handle.read(2)
            if not len_bytes:
                break
            index = len(records) + 1
            if len(len_bytes) < 2:
                raise StatsDatError(f"第 {index} 条记录的长度字段不完整")
            blob_length = int.from_bytes(len_bytes, 'big')
            blob = handle.read(blob_length)
            if len(blob) < blob_length:
                raise StatsDatError(
                    f"第 {index} 条记录被截断（声明 {blob_length} 字节，实际 {len(blob)} 字节）")
            try:
                plaintext = cipher.decrypt(blob)
            except InvalidTag as exc:
                # GCM 认证失败：结构没问题，而是这个密钥对不上。
                raise StatsDatError(
                    f"第 {index} 条记录无法解密：该记录可能是用旧版本密钥加密的，"
                    f"当前版本无法解密") from exc
            except Exception as exc:
                raise StatsDatError(f"第 {index} 条记录解密失败：{exc}") from exc
            try:
                records.append(decode_v0(plaintext) if version == 0
                               else StatsRecord.decode(plaintext))
            except Exception as exc:
                raise StatsDatError(f"第 {index} 条记录解析失败：{exc}") from exc
            if on_progress is not None:
                on_progress(handle.tell(), total)
    return records


def encode_records(records, key) -> bytes:
    """把记录按当前版本打包成完整文件内容（含版本字节）。"""
    buf = bytearray([STATS_DAT_VERSION])
    for record in records:
        blob = encrypt_gcm(key, record.encode())
        if len(blob) > _MAX_RECORD_BLOB:
            raise StatsDatError("单条记录过大，无法写入 stats.dat")
        buf.extend(len(blob).to_bytes(2, 'big'))
        buf.extend(blob)
    return bytes(buf)


def _atomic_write(path: Path, payload: bytes) -> None:
    """同目录临时文件 + fsync + os.replace；失败不留下半个文件。"""
    fd, tmp_name = tempfile.mkstemp(
        prefix=f".{path.name}.", suffix=".tmp", dir=str(path.parent))
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_path, path)
    except BaseException:
        try:
            tmp_path.unlink(missing_ok=True)
        except OSError:
            pass
        raise


def backup_path(path) -> Path:
    """版本 0 原始文件的备份路径（与 stats.dat 同目录）。"""
    path = Path(path)
    return path.with_name(path.name + BACKUP_SUFFIX)


def _atomic_copy_new(path: Path, payload: bytes) -> bool:
    """原子写出 payload；目标已存在时保持原样并返回 False。"""
    if path.exists():
        return False
    fd, tmp_name = tempfile.mkstemp(
        prefix=f".{path.name}.", suffix=".tmp", dir=str(path.parent))
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        if path.exists():
            tmp_path.unlink(missing_ok=True)
            return False
        os.replace(tmp_path, path)
        return True
    except BaseException:
        try:
            tmp_path.unlink(missing_ok=True)
        except OSError:
            pass
        raise


def _backup_v0(path: Path) -> Path | None:
    """把升级前的原始字节备份成 ``stats.dat.v0.bak``；已存在则不动，返回新建的路径。"""
    target = backup_path(path)
    if target.exists():
        return None
    if _atomic_copy_new(target, path.read_bytes()):
        logger.info("stats.dat 版本 0 原始文件已备份到 %s", target)
        return target
    return None


def ensure_migrated(path, key) -> bool:
    """若 stats.dat 仍是版本 0，先备份原始字节，再整体重写成版本 1；返回是否发生迁移。

    只允许写路径调用；读路径（导出/导入/去重）不得调用，否则会把用户文件改掉。
    幂等：已是当前版本时只读 1 个字节即返回。任何解析错误都会在落盘前抛出，
    原文件保持不变（此时也不会生成备份）。
    """
    path = Path(path)
    version = read_version(path)
    if version is None or version == STATS_DAT_VERSION:
        return False
    if version not in SUPPORTED_VERSIONS:
        raise StatsDatError(f"不支持的 stats.dat 版本 (v{version})")
    started = perf_counter()
    records = read_records(path, key)
    _backup_v0(path)
    _atomic_write(path, encode_records(records, key))
    logger.info("stats.dat 已从版本 %d 迁移到版本 %d：%d 条记录，耗时 %.3f s",
                version, STATS_DAT_VERSION, len(records), perf_counter() - started)
    return True


def append_record(path, key, record: StatsRecord) -> None:
    """追加一条记录（写路径：必要时先备份并升级版本 0 库，再补上版本字节）。"""
    ensure_migrated(path, key)
    blob = encrypt_gcm(key, record.encode())
    if len(blob) > _MAX_RECORD_BLOB:
        raise StatsDatError("单条记录过大，无法写入 stats.dat")
    path = Path(path)
    if not path.exists() or path.stat().st_size == 0:
        with open(path, 'wb') as handle:
            handle.write(bytes([STATS_DAT_VERSION]))
    # 写入：[2字节长度][12字节nonce][16字节tag][ciphertext]
    with open(path, 'ab') as handle:
        handle.write(len(blob).to_bytes(2, "big", signed=False))
        handle.write(blob)
