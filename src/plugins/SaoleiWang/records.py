"""
SaoleiWang - 雷网维度换算纯函数（无 PySide6 / plugin_sdk 依赖，可独立测试）

2026-12-13 起本地纪录追踪（records.json）已退役：纪录判定以雷网库为准，
上传前先调 /api/public/v1/record_check 预检（见 client/plugin）。本模块
只保留弹窗展示与日志所需的纯换算函数。

维度定义（与雷网排行维度对齐）：
  · time  —— 用时（秒），越小越好
  · 3bvs  —— 3BV/s = 3BV ÷ 用时，越大越好
  · stnb  —— STNB 综合评分，越大越好

STNB 公式与雷网 replay-core.ts 逐项对齐（胜局完成度=1 时化简）：
  STNB = (73.5·L² − 94.5·L + 57) · 3BV / t^1.7
  L 为难度档：初级 1 / 中级 2 / 高级 3。

数学性质：同一 BV 桶内三维度同源单调（3bvs=bv/t、stnb=C·bv/t^1.7），
用时更快 ⇔ 三维度全破——服务端只判 Time 一个即可覆盖全部维度。
"""
from __future__ import annotations

LEVEL_NAMES = {3: "初级", 4: "中级", 5: "高级"}
LEVEL_KEYS = {3: "beg", 4: "int", 5: "exp"}

# STNB 难度档（雷网 StatsRowSource.ln 口径）
LEVEL_LN = {3: 1, 4: 2, 5: 3}


def calc_3bvs(bv: int, rtime: float) -> float:
    """3BV/s = 3BV ÷ 用时（雷网排行维度）。"""
    return bv / rtime if rtime > 0 else 0.0


def calc_stnb(bv: int, rtime: float, level: int) -> float:
    """STNB 综合评分（雷网 replay-core.ts 胜局口径的化简式）。"""
    ln = LEVEL_LN.get(level)
    if ln is None or rtime <= 0 or bv <= 0:
        return 0.0
    cc = 73.5 * ln * ln - 94.5 * ln + 57
    return cc * bv / (rtime ** 1.7)
