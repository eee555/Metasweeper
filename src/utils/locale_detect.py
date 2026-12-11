"""首次启动的语言自动检测。

优先级（张老师 2026-12-11 定，IP 优先）：
1. 通过当前 IP 反解国家/地区，映射到应用可用语言——国内用户无论
   操作系统是什么语言都出中文；IP 检测只定语言，不写国家/地区设置
   （张老师 2026-12-11 追加：国家让用户自己选）；
2. IP 反解失败（离线/超时/服务异常）时，读取操作系统语言兜底
   （macOS 直接读 AppleLanguages，Windows/Linux 用 QLocale.system()）；
3. 都失败时返回 "en_US"，由调用方沿用默认值。
"""
import re
import subprocess
import sys
import threading

import requests
from PySide6.QtCore import QLocale

from utils.app_logger import logger

# IP 反解的总时限（秒）：requests 的 timeout 管不住 DNS 解析（getaddrinfo），
# 国内直连境外服务时 DNS 可能长时间黑洞，必须用线程 + 限时 join 硬保底，
# 绝不让首次启动卡死。
_IP_DETECT_DEADLINE = 3.0

# 应用当前提供的界面语言（与 src/ 下的 .qm 文件对应）
AVAILABLE_LANGUAGES = ("zh_CN", "en_US", "de_DE", "ja_JP", "pl_PL")

# 语言主码 -> 应用语言的兜底映射（QLocale 只给出语言、不带国家时使用）
_LANGUAGE_FALLBACK = {
    "zh": "zh_CN",
    "en": "en_US",
    "de": "de_DE",
    "ja": "ja_JP",
    "pl": "pl_PL",
}

# IP 反解出的国家码 -> 可用语言（未列出的国家一律回退 en_US）
_COUNTRY_LANGUAGE = {
    "cn": "zh_CN",
    "sg": "zh_CN",   # 新加坡华语为主
    "tw": "zh_CN",
    "hk": "zh_CN",
    "mo": "zh_CN",
    "jp": "ja_JP",
    "de": "de_DE",
    "at": "de_DE",
    "li": "de_DE",
    "pl": "pl_PL",
}

# IP 反解服务列表：按顺序尝试，命中即返回 ISO 3166-1 alpha-2 国家码。
# 实测（2026-12-11 国内直连）：ip-api.com 0.77s ✅、ipwho.is ~1s ✅、
# myip.ipip.net 3.0s ✅；ipapi.co 被 Cloudflare 人机盾 403 挡死，弃用。
# 解析器接收 requests 响应对象，返回两位国家码或 None。
def _parse_ip_api(resp) -> str | None:
    try:
        data = resp.json()
    except ValueError:
        return None
    if data.get("status") != "success":
        return None
    code = data.get("countryCode")
    return code if (isinstance(code, str) and len(code) == 2
                    and code.isalpha()) else None


def _parse_ipwhois(resp) -> str | None:
    try:
        data = resp.json()
    except ValueError:
        return None
    if not data.get("success"):
        return None
    code = data.get("country_code")
    return code if (isinstance(code, str) and len(code) == 2
                    and code.isalpha()) else None


# ipip.net 文本格式："当前 IP：x.x.x.x  来自于：中国 河南 开封  联通"，
# 国名是中文，只需映射语言判定涉及的国家
_CHINESE_COUNTRY_CODES = {
    "中国": "CN", "香港": "HK", "澳门": "MO", "台湾": "TW",
    "日本": "JP", "新加坡": "SG",
    "德国": "DE", "奥地利": "AT", "列支敦士登": "LI",
    "波兰": "PL",
}


def _parse_ipip(resp) -> str | None:
    match = re.search(r"来自于：\s*(\S+)", resp.text)
    if not match:
        return None
    return _CHINESE_COUNTRY_CODES.get(match.group(1))


_IP_GEO_SERVICES = (
    ("http://ip-api.com/json/?fields=status,countryCode", _parse_ip_api),
    ("https://ipwho.is/", _parse_ipwhois),
    ("https://myip.ipip.net", _parse_ipip),
)


def _macos_preferred_locale() -> str | None:
    """读取 macOS 用户首选语言（AppleLanguages 第一项）。

    实测（2026-12-11，PySide6 6.x）：QLocale.system() 在 macOS 上并不读取
    AppleLanguages——无 LANG 环境变量时返回 "C"，有 LANG 时优先读 LANG
    （如 WorkBuddy/终端注入的 en_US.UTF-8）。两种情况都拿不到真实系统语言，
    所以 macOS 必须直接读 defaults。返回形如 "zh_CN" / "zh" / None。
    """
    try:
        out = subprocess.run(
            ["defaults", "read", "-g", "AppleLanguages"],
            capture_output=True, text=True, timeout=2, check=True).stdout
    except (OSError, subprocess.SubprocessError):
        return None
    # 输出形如：
    # (
    #     "zh-Hans-CN",
    #     "en-CN"
    # )
    match = re.search(
        r'"([A-Za-z]{2,3}(?:-[A-Za-z0-9]{4})?(?:-[A-Za-z]{2})?)"', out)
    if not match:
        return None
    parts = match.group(1).split("-")
    lang = parts[0].lower()
    region = next(
        (p.upper() for p in parts[1:] if len(p) == 2 and p.isalpha()), None)
    return f"{lang}_{region}" if region else lang


def detect_os_language() -> str | None:
    """读取操作系统语言，返回可用的应用语言；不在可用范围内返回 None。

    macOS 上直接读 AppleLanguages（见 _macos_preferred_locale 的实测说明）；
    Windows/Linux 上 QLocale.system() 能正确读取系统区域语言，
    .name() 形如 "zh_CN"、"de_DE"。
    """
    if sys.platform == "darwin":
        name = _macos_preferred_locale()
        if not name:
            name = QLocale.system().name() or ""
    else:
        name = QLocale.system().name() or ""
    if name in AVAILABLE_LANGUAGES:
        return name
    # 语言主码命中、地区码不同（如 zh_SG、de_AT）时按主码兜底
    return _LANGUAGE_FALLBACK.get(name.split("_", 1)[0].lower())


def _run_with_deadline(func, deadline_s: float):
    """在守护线程里执行 func 并限时等待结果；超时放弃（后台结果丢弃）。

    requests 的 timeout 只覆盖 connect/read，不覆盖 DNS 解析（getaddrinfo），
    后者可能长时间阻塞，所以网络检测必须加硬性总时限。
    """
    box: dict = {}

    def worker():
        try:
            box["value"] = func()
        except Exception:
            box["value"] = None

    thread = threading.Thread(target=worker, daemon=True)
    thread.start()
    thread.join(deadline_s)
    return box.get("value")


def detect_country_code_by_ip(timeout: float = 2.5) -> str | None:
    """通过当前 IP 反解国家/地区，返回两位国家码（大写）；失败返回 None。

    依次尝试多个服务，任一成功即返回；网络不可用或服务异常时静默失败，
    不阻塞启动流程太久（timeout 按单服务计）。
    """
    for url, parse in _IP_GEO_SERVICES:
        try:
            resp = requests.get(url, timeout=timeout)
            code = parse(resp)
            if code:
                return code.upper()
        except (requests.RequestException, ValueError):
            continue
    return None


def country_code_to_language(code: str | None) -> str:
    """国家码 -> 可用语言；未命中映射表时回退 en_US。"""
    if not code:
        return "en_US"
    return _COUNTRY_LANGUAGE.get(code.lower(), "en_US")


def apply_first_launch_detection(game_setting) -> str:
    """首次启动时检测并持久化语言，返回最终语言（未命中返回 "en_US"）。

    IP 反解优先（张老师 2026-12-11 定）：按当前 IP 适配可用语言，**只设
    语言，不写国家/地区设置**（国家让用户自己在设置页选）；IP 不可用
    （离线/超时）时按操作系统语言兜底；都失败不写键。
    做成模块级函数而非 Ui_MainWindow 方法，便于测试用 SimpleNamespace
    伪造对象直接复用 read_or_create_game_setting。
    """
    # 1) IP 反解地区：映射到可用语言（不碰国家设置）。
    #    硬性总时限 3s，超时视为反解失败，避免 DNS 黑洞卡死首启。
    code = _run_with_deadline(detect_country_code_by_ip, _IP_DETECT_DEADLINE)
    if code:
        language = country_code_to_language(code)
        logger.info(f"首启检测：IP 反解国家 {code} -> 语言 {language}")
        game_setting.set_value("DEFAULT/language", language)
        game_setting.sync()
        return language
    # 2) IP 不可用：按操作系统语言兜底（不碰国家设置）
    language = detect_os_language()
    logger.info(f"首启检测：IP 反解失败，OS 语言兜底 -> {language}")
    if language:
        game_setting.set_value("DEFAULT/language", language)
        game_setting.sync()
    return language or "en_US"
