from __future__ import annotations

from unittest.mock import patch

import pytest

from superGUI import IniConfig
from utils import locale_detect
from utils.locale_detect import apply_first_launch_detection


@pytest.fixture
def fresh_config(tmp_path):
    """模拟首次启动：尚无任何设置键的 gameSetting.ini"""
    return IniConfig(str(tmp_path / 'gameSetting.ini'))


def test_ip_hit_skips_os_check(fresh_config):
    """IP 反解命中（中国 IP）：直接出中文且不写国家，不再看 OS 语言"""
    with patch.object(locale_detect, 'detect_country_code_by_ip',
                      return_value='CN'), \
         patch.object(locale_detect, 'detect_os_language') as os_mock:
        language = apply_first_launch_detection(fresh_config)
    assert language == 'zh_CN'
    os_mock.assert_not_called()
    assert fresh_config.value('DEFAULT/language', None, str) == 'zh_CN'
    assert fresh_config.value('DEFAULT/country', None, str) is None


def test_ip_country_maps_to_matching_language(fresh_config):
    """IP 反解出德国 -> 德语界面，且不写国家设置"""
    with patch.object(locale_detect, 'detect_country_code_by_ip',
                      return_value='DE'):
        language = apply_first_launch_detection(fresh_config)
    assert language == 'de_DE'
    assert fresh_config.value('DEFAULT/country', None, str) is None


def test_ip_failure_falls_back_to_os_language(fresh_config):
    """IP 反解失败（离线/超时）：按操作系统语言兜底，不写国家"""
    with patch.object(locale_detect, 'detect_country_code_by_ip',
                      return_value=None), \
         patch.object(locale_detect, 'detect_os_language',
                      return_value='de_DE'):
        language = apply_first_launch_detection(fresh_config)
    assert language == 'de_DE'
    assert fresh_config.value('DEFAULT/language', None, str) == 'de_DE'
    assert fresh_config.value('DEFAULT/country', None, str) is None


def test_ip_detection_never_writes_country(fresh_config):
    """IP 反解只定语言，无论命中什么都绝不写国家/地区键"""
    with patch.object(locale_detect, 'detect_country_code_by_ip',
                      return_value='JP'):
        language = apply_first_launch_detection(fresh_config)
    assert language == 'ja_JP'
    assert fresh_config.value('DEFAULT/language', None, str) == 'ja_JP'
    assert fresh_config.value('DEFAULT/country', None, str) is None


def test_all_detection_failures_keep_default(fresh_config):
    """IP 失败且 OS 语言也不可用：返回 en_US 且不写任何键，由调用方沿用默认值"""
    with patch.object(locale_detect, 'detect_country_code_by_ip',
                      return_value=None), \
         patch.object(locale_detect, 'detect_os_language', return_value=None):
        language = apply_first_launch_detection(fresh_config)
    assert language == 'en_US'
    assert fresh_config.value('DEFAULT/language', None, str) is None
    assert fresh_config.value('DEFAULT/country', None, str) is None


def test_existing_install_is_not_first_launch(tmp_path):
    """非首次启动（language 键已存在）：不触发检测，沿用已存语言"""
    config_path = tmp_path / 'gameSetting.ini'
    config = IniConfig(str(config_path))
    config.set_value('DEFAULT/language', 'pl_PL')
    config.sync()

    # 复刻 read_or_create_game_setting 中的首启判定顺序
    first_launch = not config.config.has_option('DEFAULT', 'language')
    language = config.get_or_set_value('DEFAULT/language', 'en_US', str)
    assert first_launch is False
    assert language == 'pl_PL'


def test_country_code_mapping():
    assert locale_detect.country_code_to_language('cn') == 'zh_CN'
    assert locale_detect.country_code_to_language('DE') == 'de_DE'
    assert locale_detect.country_code_to_language('pl') == 'pl_PL'
    assert locale_detect.country_code_to_language('FR') == 'en_US'
    assert locale_detect.country_code_to_language(None) == 'en_US'


def test_ip_service_exception_falls_back_to_os_language(fresh_config):
    """IP 服务网络异常被静默吞掉，回落操作系统语言"""
    import requests as requests_mod
    with patch.object(requests_mod, 'get',
                      side_effect=requests_mod.ConnectionError('offline')), \
         patch.object(locale_detect, 'detect_os_language',
                      return_value='pl_PL'):
        language = apply_first_launch_detection(fresh_config)
    assert language == 'pl_PL'


def test_ip_detection_deadline_bounds_startup(fresh_config):
    """IP 服务挂起（如 DNS 黑洞）时硬性时限兜底，3 秒内回落 OS 语言"""
    import time as time_mod

    def slow_detect(timeout=2.5):
        time_mod.sleep(30)

    start = time_mod.monotonic()
    with patch.object(locale_detect, 'detect_country_code_by_ip',
                      side_effect=slow_detect), \
         patch.object(locale_detect, 'detect_os_language',
                      return_value='de_DE'):
        language = apply_first_launch_detection(fresh_config)
    elapsed = time_mod.monotonic() - start
    assert elapsed < locale_detect._IP_DETECT_DEADLINE + 1
    assert language == 'de_DE'


class _FakeResp:
    """模拟 requests 响应：json() / text 两用"""

    def __init__(self, payload=None, text=""):
        self._payload = payload
        self.text = text

    def json(self):
        if self._payload is None:
            raise ValueError('not json')
        return self._payload


def test_ip_parsers():
    d = locale_detect
    assert d._parse_ip_api(_FakeResp(
        {'status': 'success', 'countryCode': 'cn'})) == 'cn'
    assert d._parse_ip_api(_FakeResp(
        {'status': 'fail', 'countryCode': 'CN'})) is None
    assert d._parse_ipwhois(_FakeResp(
        {'success': True, 'country_code': 'DE'})) == 'DE'
    assert d._parse_ipwhois(_FakeResp({'success': False})) is None
    assert d._parse_ipip(_FakeResp(
        text='当前 IP：1.2.3.4  来自于：中国 河南 开封  联通')) == 'CN'
    assert d._parse_ipip(_FakeResp(
        text='当前 IP：1.2.3.4  来自于：法国 巴黎')) is None
    assert d._parse_ip_api(_FakeResp(text='<html>blocked</html>')) is None


def _fake_defaults_output(*entries: str) -> str:
    """模拟 `defaults read -g AppleLanguages` 的输出格式"""
    lines = "".join(f'    "{e}",\n' for e in entries)
    return f"(\n{lines})\n"


def test_macos_preferred_locale_parsing():
    """AppleLanguages 各形态 -> 语言_地区 / 语言 / None"""
    d = locale_detect
    with patch.object(locale_detect.subprocess, 'run', create=True) as run:
        run.return_value.stdout = _fake_defaults_output(
            'zh-Hans-CN', 'en-CN')
        assert d._macos_preferred_locale() == 'zh_CN'
        run.return_value.stdout = _fake_defaults_output('en-US', 'zh-CN')
        assert d._macos_preferred_locale() == 'en_US'
        run.return_value.stdout = _fake_defaults_output('zh-Hant-TW')
        # 语言主码 zh 命中，地区 TW 不在可用列表，按主码在 detect_os_language 兜底
        assert d._macos_preferred_locale() == 'zh_TW'
        run.return_value.stdout = _fake_defaults_output('de')
        assert d._macos_preferred_locale() == 'de'
        run.return_value.stdout = ''
        assert d._macos_preferred_locale() is None


def test_macos_defaults_failure_returns_none():
    """defaults 命令不存在/超时：静默返回 None，不抛异常"""
    import subprocess as subprocess_mod
    with patch.object(locale_detect.subprocess, 'run',
                      side_effect=subprocess_mod.TimeoutExpired('defaults', 2)):
        assert locale_detect._macos_preferred_locale() is None
    with patch.object(locale_detect.subprocess, 'run',
                      side_effect=OSError('no binary')):
        assert locale_detect._macos_preferred_locale() is None


def test_detect_os_language_uses_applelanguages_on_macos():
    """macOS 上读 AppleLanguages 而非 QLocale（后者读不到真实系统语言）"""
    with patch.object(locale_detect.sys, 'platform', 'darwin'), \
         patch.object(locale_detect, '_macos_preferred_locale',
                      return_value='zh_CN'), \
         patch.object(locale_detect, 'QLocale') as qlocale_mock:
        assert locale_detect.detect_os_language() == 'zh_CN'
        qlocale_mock.system.assert_not_called()


def test_detect_os_language_main_code_fallback():
    """语言主码命中、地区不同（zh_SG）时按主码兜底"""
    with patch.object(locale_detect.sys, 'platform', 'darwin'), \
         patch.object(locale_detect, '_macos_preferred_locale',
                      return_value='zh_SG'):
        assert locale_detect.detect_os_language() == 'zh_CN'
