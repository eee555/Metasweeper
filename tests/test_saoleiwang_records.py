"""
SaoleiWang 维度换算纯函数测试（records.py，无 PySide6 / plugin_sdk 依赖）

关键回归保护：STNB 化简式必须与雷网 replay-core.ts 的原式在胜局
（完成度=1）时逐值恒等；三维度单调性是「服务端只判 Time 即覆盖
Time/3BV/s/STNB 三维度」预检设计的数学基础。

（本地纪录追踪 records.json 已于 2026-12-13 退役，解析/迁移测试随之移除。）
"""
from __future__ import annotations

import importlib.util
import math
from pathlib import Path

_RECORDS_PATH = (
    Path(__file__).resolve().parents[1]
    / "src" / "plugins" / "SaoleiWang" / "records.py"
)

_spec = importlib.util.spec_from_file_location("saoleiwang_records", _RECORDS_PATH)
records = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(records)


# ---------------------------------------------------------------------
# 维度公式
# ---------------------------------------------------------------------

class TestCalc:
    def test_3bvs(self):
        assert records.calc_3bvs(100, 50) == 2.0
        assert records.calc_3bvs(100, 0) == 0.0  # 除零保护
        assert abs(records.calc_3bvs(87, 29.0) - 3.0) < 1e-9

    def test_stnb_matches_saoleiwang_formula(self):
        """化简式 vs 雷网原式（胜局 solved=3BV → est=t，sqrt(1)=1）逐值恒等。"""
        for level in (3, 4, 5):
            for bv, t in [(100, 50.0), (87, 29.0), (200, 120.5), (2, 3.4)]:
                # 雷网原式（replay-core.ts statsRows 的逐行翻译）
                ln = {3: 1, 4: 2, 5: 3}[level]
                cc = 73.5 * ln * ln - 94.5 * ln + 57
                est = t * (bv / bv)          # 完整局：est = t
                qg = est ** 1.7 / bv
                expected = (cc / qg) * math.sqrt(bv / bv)
                assert abs(records.calc_stnb(bv, t, level) - expected) < 1e-9, (
                    f"level={level} bv={bv} t={t}")

    def test_stnb_guards(self):
        assert records.calc_stnb(100, 50, 6) == 0.0  # 自定义难度不在档
        assert records.calc_stnb(100, 0, 5) == 0.0   # 零用时
        assert records.calc_stnb(0, 50, 5) == 0.0    # 零BV

    def test_stnb_monotonic_in_time(self):
        """用时越短 STNB 越高（同 BV 同级别）——纪录判定依赖单调性。"""
        s = [records.calc_stnb(100, t, 5) for t in (80, 60, 45, 30)]
        assert s == sorted(s)  # t 递减 → STNB 递增（升序）

    def test_3bvs_monotonic_in_time(self):
        """用时越短 3BV/s 越高（同 BV）——三维度单调等价的另一翼。"""
        s = [records.calc_3bvs(100, t) for t in (80, 60, 45, 30)]
        assert s == sorted(s)

