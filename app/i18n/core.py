"""Per-user locale (ru | uk | en) persisted in data/user_locales.json."""
from __future__ import annotations

import json
import logging
import os
import threading
from typing import Optional

import settings as config

from app.i18n.strings import FALLBACK, LOCALES, STRINGS

logger = logging.getLogger(__name__)

_lock = threading.Lock()
_cache: dict[str, str] = {}
_initialized = False
_FILE = os.path.join(config.DATA_DIR, "user_locales.json")


def _load_file() -> None:
    global _cache
    os.makedirs(config.DATA_DIR, exist_ok=True)
    try:
        with open(_FILE, "r", encoding="utf-8") as f:
            raw = json.load(f)
        if isinstance(raw, dict):
            out: dict[str, str] = {}
            for k, v in raw.items():
                if isinstance(k, str) and isinstance(v, str) and v in LOCALES:
                    out[k] = v
            _cache = out
        else:
            _cache = {}
    except (FileNotFoundError, json.JSONDecodeError):
        _cache = {}


def _save_file() -> None:
    os.makedirs(config.DATA_DIR, exist_ok=True)
    tmp = _FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(_cache, f, ensure_ascii=False, indent=2)
    if os.path.exists(_FILE):
        os.replace(tmp, _FILE)
    else:
        os.rename(tmp, _FILE)


def get_locale(user_id: Optional[int]) -> Optional[str]:
    """None — пользователь ещё не выбрал язык."""
    if user_id is None:
        return None
    key = str(user_id)
    global _initialized
    with _lock:
        if not _initialized:
            _load_file()
            _initialized = True
        loc = _cache.get(key)
    return loc if loc in LOCALES else None


def set_locale(user_id: int, locale: str) -> None:
    if locale not in LOCALES:
        raise ValueError(f"invalid locale: {locale!r}")
    key = str(user_id)
    global _initialized
    with _lock:
        _initialized = True
        _cache[key] = locale
        try:
            _save_file()
        except Exception as e:
            logger.error("Failed to save user locale: %s", e)


def tr(locale: str, key: str, **kwargs: object) -> str:
    loc = locale if locale in LOCALES else FALLBACK
    table = STRINGS.get(loc) or STRINGS[FALLBACK]
    s = table.get(key)
    if s is None:
        s = STRINGS[FALLBACK].get(key) or STRINGS["ru"].get(key) or key
    try:
        return s.format(**kwargs) if kwargs else s
    except Exception:
        return s


def routes_summary_tr(locale: str) -> str:
    n, wt, ts = config.routes_counts()
    return tr(locale, "routes_summary", n=n, wt=wt, ts=ts)