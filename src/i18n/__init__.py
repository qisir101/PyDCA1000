"""
轻量级国际化 (i18n) 模块，支持简体中文 (zh_CN) 与英文 (en_US) 即时切换。
"""

from __future__ import annotations

import locale
from typing import Any

from src.i18n.en_US import TRANSLATIONS as EN_US_TRANSLATIONS
from src.i18n.zh_CN import TRANSLATIONS as ZH_CN_TRANSLATIONS

LANG_ZH_CN = "zh_CN"
LANG_EN_US = "en_US"

SUPPORTED_LANGUAGES: tuple[tuple[str, str], ...] = (
    (LANG_ZH_CN, "简体中文"),
    (LANG_EN_US, "English"),
)

_CATALOGS: dict[str, dict[str, str]] = {
    LANG_ZH_CN: ZH_CN_TRANSLATIONS,
    LANG_EN_US: EN_US_TRANSLATIONS,
}

_current_language: str = LANG_ZH_CN


def is_supported_language(lang: str | None) -> bool:
    return bool(lang) and lang in _CATALOGS


def detect_system_language(qt_locale_name: str | None = None) -> str:
    """根据系统语言检测默认界面语言，无法识别时回退为 zh_CN。"""
    candidates: list[str] = []
    if qt_locale_name:
        candidates.append(qt_locale_name)

    try:
        loc_lang, _ = locale.getlocale()
        if loc_lang:
            candidates.append(loc_lang)
    except Exception:
        pass

    for name in candidates:
        lowered = name.lower()
        if lowered.startswith("zh") or "chinese" in lowered:
            return LANG_ZH_CN
        if lowered.startswith("en") or "english" in lowered:
            return LANG_EN_US

    return LANG_ZH_CN


def resolve_initial_language(saved_language: str | None, qt_locale_name: str | None = None) -> str:
    """优先使用已保存语言，否则按系统语言自动选择。"""
    if is_supported_language(saved_language):
        return saved_language  # type: ignore[return-value]
    return detect_system_language(qt_locale_name)


def get_language() -> str:
    return _current_language


def set_language(lang: str) -> str:
    global _current_language
    if lang not in _CATALOGS:
        raise ValueError(f"Unsupported language: {lang}")
    _current_language = lang
    return _current_language


def tr(key: str, lang: str | None = None, **kwargs: Any) -> str:
    """按翻译键获取文本并应用可选格式化参数。"""
    active = lang if lang in _CATALOGS else _current_language
    template = _CATALOGS[active].get(key)
    if template is None:
        template = _CATALOGS[LANG_ZH_CN].get(key, key)
    if kwargs:
        return template.format(**kwargs)
    return template
