"""stats.dat 版本号、v0→v1 迁移与 fail-closed 行为。"""
import struct

import pytest

from shared_types.aes_gcm import encrypt_gcm
from utils import StatsRecord, stats_dat

KEY = bytes(range(16))


def encode_v0(record: StatsRecord) -> bytes:
    """按版本 0 布局（84 字节头，is_official/is_fair 各一字节，无 nf）打包明文。"""
    buf = bytearray()
    buf.extend(record.game_state.to_bytes(1, "big"))
    buf.extend(record.row.to_bytes(1, "big"))
    buf.extend(record.column.to_bytes(1, "big"))
    buf.extend(record.mine_num.to_bytes(2, "big"))
    buf.extend(record.rtime_ms.to_bytes(4, "big"))
    buf.extend(record.left.to_bytes(4, "big"))
    buf.extend(record.right.to_bytes(4, "big"))
    buf.extend(record.double.to_bytes(4, "big"))
    buf.extend(record.rce.to_bytes(4, "big"))
    buf.extend(record.lce.to_bytes(4, "big"))
    buf.extend(record.dce.to_bytes(4, "big"))
    buf.extend(record.bbbv.to_bytes(2, "big"))
    buf.extend(record.bbbv_solved.to_bytes(2, "big"))
    buf.extend(record.zini.to_bytes(2, "big"))
    buf.extend(record.flag.to_bytes(4, "big"))
    buf.extend(struct.pack("!d", record.path))
    buf.extend(struct.pack("!d", record.pluck))
    buf.extend(record.start_time.to_bytes(8, "big"))
    buf.extend(record.mode.to_bytes(1, "big"))
    buf.append(1 if record.is_official else 0)
    buf.append(1 if record.is_fair else 0)
    buf.extend(record.op.to_bytes(2, "big"))
    buf.extend(record.isl.to_bytes(2, "big"))
    buf.extend(record.short_md5.ljust(8, b"\0")[:8])
    buf.extend(len(record.board_bytes).to_bytes(2, "big"))
    buf.extend(record.board_bytes)
    return bytes(buf)


def make_record(**changes):
    base = dict(
        game_state=6, row=8, column=8, mine_num=10, rtime_ms=12345,
        left=5, right=2, double=1, rce=1, lce=30, dce=3,
        bbbv=20, bbbv_solved=18, zini=4, flag=3, path=12.5, pluck=0.25,
        start_time=1700000000000000, mode=0, is_official=True, is_fair=True,
        nf=False, op=17, isl=5, short_md5=b"\x01\x02\x03\x04\x05\x06\x07\x08",
        board_bytes=b"\xaa\x55\x0f",
    )
    base.update(changes)
    return StatsRecord(**base)


def write_dat(path, records, version: int, *, raw_blobs=None):
    with path.open("wb") as handle:
        handle.write(bytes([version]))
        for index, record in enumerate(records):
            plaintext = raw_blobs[index] if raw_blobs is not None else (
                encode_v0(record) if version == 0 else record.encode())
            blob = encrypt_gcm(KEY, plaintext)
            handle.write(len(blob).to_bytes(2, "big") + blob)


def test_migrate_v0_to_v1_preserves_every_field_and_board(tmp_path):
    # rce=0 的局迁移后 nf 近似为 True；rce>0 的局为 False。
    nf_case = make_record(rce=0, nf=True)
    flag_case = make_record(rce=7, flag=7, nf=False, rtime_ms=999)
    dat = tmp_path / "stats.dat"
    write_dat(dat, [nf_case, flag_case], version=0)

    assert stats_dat.ensure_migrated(dat, KEY) is True

    data = dat.read_bytes()
    assert data[0] == 1, "迁移后版本字节必须是 1"
    migrated = stats_dat.read_records(dat, KEY)
    assert len(migrated) == 2
    for original, after in zip([nf_case, flag_case], migrated):
        # 逐字段比对；只有 nf 由 (rce == 0) 近似得到，其余必须完全一致。
        for field in ("game_state", "row", "column", "mine_num", "rtime_ms",
                      "left", "right", "double", "rce", "lce", "dce", "bbbv",
                      "bbbv_solved", "zini", "flag", "path", "start_time",
                      "mode", "is_official", "is_fair", "op", "isl", "pluck",
                      "short_md5"):
            assert getattr(after, field) == getattr(original, field), field
        assert after.board_bytes == original.board_bytes, "棋盘字节必须逐字节一致"
        assert after.nf is (original.rce == 0)


def test_migration_is_idempotent(tmp_path):
    dat = tmp_path / "stats.dat"
    write_dat(dat, [make_record()], version=0)
    assert stats_dat.ensure_migrated(dat, KEY) is True
    first = dat.read_bytes()

    assert stats_dat.ensure_migrated(dat, KEY) is False
    assert dat.read_bytes() == first

    records = stats_dat.read_records(dat, KEY)
    assert len(records) == 1


def test_v1_file_is_not_migrated_again(tmp_path):
    dat = tmp_path / "stats.dat"
    write_dat(dat, [make_record(nf=True), make_record(rce=3)], version=1)
    before = dat.read_bytes()

    assert stats_dat.ensure_migrated(dat, KEY) is False
    assert dat.read_bytes() == before, "已是 v1 的文件不应被重写（避免重加密/变更 nonce）"


def test_unknown_version_is_rejected(tmp_path):
    dat = tmp_path / "stats.dat"
    write_dat(dat, [make_record()], version=1)
    dat.write_bytes(bytes([2]) + dat.read_bytes()[1:])

    with pytest.raises(stats_dat.StatsDatError, match="不支持的 stats.dat 版本"):
        stats_dat.read_records(dat, KEY)
    with pytest.raises(stats_dat.StatsDatError, match="不支持的 stats.dat 版本"):
        stats_dat.ensure_migrated(dat, KEY)


def test_reserved_flag_bits_are_rejected(tmp_path):
    record = make_record(nf=True, is_official=True, is_fair=False)
    plaintext = bytearray(record.encode())
    plaintext[68] |= 0b1000  # flags 保留位（bit3）非 0
    dat = tmp_path / "stats.dat"
    write_dat(dat, [record], version=1, raw_blobs=[bytes(plaintext)])

    with pytest.raises(stats_dat.StatsDatError, match="保留位"):
        stats_dat.read_records(dat, KEY)


def test_truncated_record_is_rejected(tmp_path):
    dat = tmp_path / "stats.dat"
    write_dat(dat, [make_record(), make_record(rtime_ms=2)], version=1)
    data = dat.read_bytes()
    dat.write_bytes(data[:-5])  # 砍掉最后一条记录的尾部

    with pytest.raises(stats_dat.StatsDatError, match="截断"):
        stats_dat.read_records(dat, KEY)


def test_corrupt_ciphertext_is_rejected(tmp_path):
    dat = tmp_path / "stats.dat"
    write_dat(dat, [make_record()], version=1)
    data = bytearray(dat.read_bytes())
    data[20] ^= 0xFF  # 破坏密文，GCM 认证失败
    dat.write_bytes(bytes(data))

    # 认证失败与结构损坏分开提示：前者多半是旧版本密钥写的记录。
    with pytest.raises(stats_dat.StatsDatError, match="旧版本密钥"):
        stats_dat.read_records(dat, KEY)


def test_failed_migration_keeps_original_file(tmp_path):
    dat = tmp_path / "stats.dat"
    records = [make_record(), make_record(rtime_ms=7)]
    write_dat(dat, records, version=0)
    data = bytearray(dat.read_bytes())
    data[-1] ^= 0xFF  # 破坏最后一条记录
    dat.write_bytes(bytes(data))
    before = dat.read_bytes()

    with pytest.raises(stats_dat.StatsDatError):
        stats_dat.ensure_migrated(dat, KEY)

    assert dat.read_bytes() == before, "迁移失败时不得改动原文件"
    assert data[0] == 0
    assert not stats_dat.backup_path(dat).exists(), "解析失败不应产生半成品备份"
    assert [p.name for p in tmp_path.iterdir() if p.suffix == ".tmp"] == []


def test_append_record_migrates_then_writes_v1(tmp_path):
    dat = tmp_path / "stats.dat"
    write_dat(dat, [make_record(rce=0)], version=0)
    stats_dat.append_record(dat, KEY, make_record(rce=0, nf=True, rtime_ms=555))

    data = dat.read_bytes()
    assert data[0] == 1
    records = stats_dat.read_records(dat, KEY)
    assert [rec.rtime_ms for rec in records] == [12345, 555]
    assert records[0].nf is True and records[1].nf is True


def test_append_record_creates_v1_file(tmp_path):
    dat = tmp_path / "stats.dat"
    stats_dat.append_record(dat, KEY, make_record(nf=False))

    assert dat.read_bytes()[0] == 1
    assert len(stats_dat.read_records(dat, KEY)) == 1


def test_read_records_never_touches_v0_file(tmp_path):
    dat = tmp_path / "stats.dat"
    write_dat(dat, [make_record(rce=0), make_record(rce=6)], version=0)
    before = dat.read_bytes()
    mtime = dat.stat().st_mtime_ns

    assert len(stats_dat.read_records(dat, KEY)) == 2

    assert dat.read_bytes() == before, "读路径不得改写 v0 文件"
    assert dat.stat().st_mtime_ns == mtime, "读路径不得触碰 v0 文件的 mtime"
    assert dat.read_bytes()[0] == 0, "读路径不得把文件升级成 v1"
    assert not stats_dat.backup_path(dat).exists()
    assert [p.name for p in tmp_path.iterdir() if p.suffix == ".tmp"] == []


def test_csv_export_reads_v0_without_touching_file(tmp_path):
    from utils.csv_export import export_csv

    dat = tmp_path / "stats.dat"
    target = tmp_path / "out.csv"
    write_dat(dat, [make_record(rce=0), make_record(rce=4)], version=0)
    before = dat.read_bytes()
    mtime = dat.stat().st_mtime_ns

    assert export_csv(dat, target, KEY) == 2

    assert dat.read_bytes() == before
    assert dat.stat().st_mtime_ns == mtime
    assert not stats_dat.backup_path(dat).exists(), "导出不得生成备份"


def test_write_path_backs_up_v0_before_upgrade(tmp_path):
    dat = tmp_path / "stats.dat"
    write_dat(dat, [make_record(rce=0)], version=0)
    before = dat.read_bytes()

    stats_dat.append_record(dat, KEY, make_record(rce=0, nf=True, rtime_ms=555))

    backup = stats_dat.backup_path(dat)
    assert backup.name == "stats.dat.v0.bak"
    assert backup.read_bytes() == before, "备份必须是升级前的原始字节"
    assert dat.read_bytes()[0] == 1
    assert [p.name for p in tmp_path.iterdir() if p.suffix == ".tmp"] == []


def test_backup_is_created_once_and_never_overwritten(tmp_path):
    dat = tmp_path / "stats.dat"
    write_dat(dat, [make_record(rce=0)], version=0)
    stats_dat.append_record(dat, KEY, make_record(rtime_ms=1))
    backup = stats_dat.backup_path(dat)
    first_bytes = backup.read_bytes()
    first_mtime = backup.stat().st_mtime_ns

    stats_dat.append_record(dat, KEY, make_record(rtime_ms=2))
    stats_dat.append_record(dat, KEY, make_record(rtime_ms=3))

    assert backup.read_bytes() == first_bytes
    assert backup.stat().st_mtime_ns == first_mtime, "重复写入不得重建/覆盖备份"
    assert [p.name for p in tmp_path.iterdir() if p.name.startswith("stats.dat.v0.bak")] == [
        "stats.dat.v0.bak"]


def test_import_external_v0_file_is_never_rewritten(tmp_path):
    external_dir = tmp_path / "external"
    external_dir.mkdir()
    external = external_dir / "stats.dat"
    write_dat(external, [make_record(rce=0), make_record(rce=5, rtime_ms=777)], version=0)
    before = external.read_bytes()
    mtime = external.stat().st_mtime_ns

    local_dir = tmp_path / "local"
    local_dir.mkdir()
    local = local_dir / "stats.dat"
    write_dat(local, [make_record(rtime_ms=42)], version=0)

    imported = stats_dat.read_records(external, KEY)      # 导入：只读解析
    for record in imported:
        stats_dat.append_record(local, KEY, record)       # 导入：写入本地库

    assert external.read_bytes() == before, "被导入的外部文件必须保持原样"
    assert external.stat().st_mtime_ns == mtime
    assert external.read_bytes()[0] == 0
    assert not stats_dat.backup_path(external).exists(), "外部文件不得生成备份"

    local_records = stats_dat.read_records(local, KEY)
    assert [rec.rtime_ms for rec in local_records] == [42, 12345, 777]
    assert local_records[1].nf is True, "v0 记录按 nf=(rce==0) 的近似语义进入 v1"
    assert local_records[2].nf is False
    assert stats_dat.backup_path(local).exists(), "本地库升级才有备份"
