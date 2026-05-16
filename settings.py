import os
import json
import secrets
import copy
import logging
from dotenv import load_dotenv

_log = logging.getLogger(__name__)

load_dotenv()
from typing import List, Dict, Any, Optional

load_dotenv()

BOT_TOKEN: Optional[str] = os.getenv("BOT_TOKEN")
API_ID: Optional[str] = os.getenv("API_ID")
API_HASH: Optional[str] = os.getenv("API_HASH")
PHONE_NUMBER: Optional[str] = os.getenv("PHONE_NUMBER")

AI_API_KEY: Optional[str] = os.getenv("AI_API_KEY")
AI_API_URL: str = os.getenv(
    "AI_API_URL",
    "https://openrouter.ai/api/v1/chat/completions",
)
AI_MODEL: str = os.getenv("AI_MODEL", "openai/gpt-4o-mini")
AI_HTTP_REFERER: Optional[str] = os.getenv("AI_HTTP_REFERER")
AI_APP_TITLE: Optional[str] = os.getenv("AI_APP_TITLE", "easy-post")

raw_admin_ids: str = os.getenv("ADMIN_IDS", "")
ADMIN_IDS: List[int] = []
if raw_admin_ids:
    try:
        ADMIN_IDS = [int(admin_id.strip()) for admin_id in raw_admin_ids.split(',')]
    except ValueError:
        print("ERROR: ADMIN_IDS in .env contains non-numeric values.")

if not BOT_TOKEN or not API_ID or not API_HASH:
    raise ValueError(
        "One or more mandatory environment variables are not set: "
        "BOT_TOKEN, API_ID, API_HASH"
    )

SETTINGS_FILE: str = "data/settings.json"
MODERATION_QUEUE_FILE: str = "data/moderation_queue.json"
DATA_DIR: str = "data"

DEFAULT_SETTINGS: Dict[str, Any] = {
    "routes": {
        "default": {
            "name": "Основное",
            "target_channel_id": None,
            "source_channels": {},
        }
    },
    "premoderation_enabled": True,
    "moderation_chat_id": None,
}

current_settings: Dict[str, Any] = {}


def _normalize_route(route: Any) -> Dict[str, Any]:
    if not isinstance(route, dict):
        return {"name": "Без названия", "target_channel_id": None, "source_channels": {}}
    route.setdefault("name", "Маршрут")
    route.setdefault("target_channel_id", None)
    route.setdefault("source_channels", {})
    route.setdefault("ai_paraphrase_prompt", "")
    if not isinstance(route["source_channels"], dict):
        route["source_channels"] = {}
    return route


def _migrate_legacy_settings(settings: Dict[str, Any]) -> bool:
    """Переносит старые target_channel_id + source_channels в routes['default']."""
    changed = False
    routes = settings.get("routes")
    if not isinstance(routes, dict) or not routes:
        legacy_sources = (
            settings.get("source_channels") if isinstance(settings.get("source_channels"), dict) else {}
        )
        legacy_target = settings.get("target_channel_id")
        settings["routes"] = {
            "default": {
                "name": "Основное",
                "target_channel_id": legacy_target,
                "source_channels": copy.deepcopy(legacy_sources) if legacy_sources else {},
            }
        }
        settings.pop("source_channels", None)
        settings.pop("target_channel_id", None)
        changed = True
    else:
        for rid, route in list(routes.items()):
            routes[rid] = _normalize_route(route)
    return changed


def get_routes() -> Dict[str, Dict[str, Any]]:
    routes = current_settings.setdefault("routes", {})
    if not isinstance(routes, dict):
        current_settings["routes"] = {"default": _normalize_route({})}
        return current_settings["routes"]
    return routes


def ensure_routes_loaded() -> None:
    routes = get_routes()
    if not routes:
        routes["default"] = {"name": "Основное", "target_channel_id": None, "source_channels": {}}


def new_route_id() -> str:
    return secrets.token_hex(4)


def collect_tracked_source_ids_normalized() -> List[str]:
    out: List[str] = []
    for route in get_routes().values():
        for sid in route.get("source_channels", {}).keys():
            s = str(sid)
            if s not in out:
                out.append(s)
    return out


def normalized_source_key_to_telethon_chat_id(key: str) -> int:
    """
    Ключ в settings — результат normalize_channel_id (без префикса -100 для суперканалов).
    Для events.NewMessage(chats=...) Telethon ожидает полный peer id (обычно -100…).
    """
    s = str(key).strip()
    if not s:
        raise ValueError("empty source key")
    if s.startswith("-") and s[1:].replace("-", "").isdigit():
        return int(s)
    if s.isdigit():
        return int(f"-100{s}")
    raise ValueError(f"invalid source channel key: {key!r}")


def collect_telethon_source_chat_ids() -> List[int]:
    """Уникальные int id чатов для подписки Telethon NewMessage(chats=...)."""
    seen: set[int] = set()
    out: List[int] = []
    for k in collect_tracked_source_ids_normalized():
        try:
            cid = normalized_source_key_to_telethon_chat_id(k)
        except ValueError as e:
            _log.warning("Пропуск неверного ключа источника %r: %s", k, e)
            continue
        if cid not in seen:
            seen.add(cid)
            out.append(cid)
    return out


def find_route_id_for_source(normalized_source_id_str: str) -> Optional[str]:
    for rid, route in get_routes().items():
        if normalized_source_id_str in route.get("source_channels", {}):
            return rid
    return None


def resolve_target_channel_id_for_source(normalized_source_id_str: str) -> Optional[int]:
    rid = find_route_id_for_source(normalized_source_id_str)
    if not rid:
        return None
    tid = get_routes()[rid].get("target_channel_id")
    return tid if tid is not None else None


def is_tracked_source(normalized_source_id_str: str) -> bool:
    return find_route_id_for_source(normalized_source_id_str) is not None


def source_exists_in_any_route(
    normalized_source_id_str: str, exclude_route_id: Optional[str] = None
) -> bool:
    for rid, route in get_routes().items():
        if exclude_route_id and rid == exclude_route_id:
            continue
        if normalized_source_id_str in route.get("source_channels", {}):
            return True
    return False


def routes_summary_line() -> str:
    """Краткая сводка маршрутов (RU); для UI используйте routes_summary_tr из app.i18n."""
    routes = get_routes()
    n = len(routes)
    with_target = sum(1 for r in routes.values() if r.get("target_channel_id"))
    total_sources = sum(len(r.get("source_channels", {})) for r in routes.values())
    return f"{n} маршр., целей {with_target}/{n}, источников: {total_sources}"


def routes_counts() -> tuple[int, int, int]:
    routes = get_routes()
    n = len(routes)
    with_target = sum(1 for r in routes.values() if r.get("target_channel_id"))
    total_sources = sum(len(r.get("source_channels", {})) for r in routes.values())
    return n, with_target, total_sources


def load_settings() -> Dict[str, Any]:
    global current_settings
    os.makedirs(DATA_DIR, exist_ok=True)
    migrated_needs_save = False
    try:
        with open(SETTINGS_FILE, 'r', encoding='utf-8') as f:
            settings_from_file = json.load(f)
            if _migrate_legacy_settings(settings_from_file):
                migrated_needs_save = True
            for key, value in DEFAULT_SETTINGS.items():
                if key not in settings_from_file:
                    settings_from_file[key] = copy.deepcopy(value)
            current_settings = settings_from_file
            ensure_routes_loaded()
    except (FileNotFoundError, json.JSONDecodeError):
        current_settings = copy.deepcopy(DEFAULT_SETTINGS)
        ensure_routes_loaded()
        migrated_needs_save = True

    if migrated_needs_save:
        save_settings()
    return current_settings


def save_settings() -> None:
    """Атомарно сохраняет настройки через временный файл для предотвращения коррупции данных"""
    global current_settings
    os.makedirs(DATA_DIR, exist_ok=True)

    temp_file = SETTINGS_FILE + '.tmp'
    try:
        with open(temp_file, 'w', encoding='utf-8') as f:
            json.dump(current_settings, f, indent=4, ensure_ascii=False)

        if os.path.exists(SETTINGS_FILE):
            os.replace(temp_file, SETTINGS_FILE)
        else:
            os.rename(temp_file, SETTINGS_FILE)
    except Exception as e:
        if os.path.exists(temp_file):
            try:
                os.remove(temp_file)
            except Exception:
                pass
        raise e


load_settings()

moderation_queue: Dict[str, Dict[str, Any]] = {}


def load_moderation_queue() -> Dict[str, Dict[str, Any]]:
    global moderation_queue
    os.makedirs(DATA_DIR, exist_ok=True)
    try:
        with open(MODERATION_QUEUE_FILE, 'r', encoding='utf-8') as f:
            moderation_queue = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        moderation_queue = {}
    for _k, entry in list(moderation_queue.items()):
        if isinstance(entry, dict):
            entry.setdefault("pending_ai_text", None)
            entry.setdefault("route_id", None)
    return moderation_queue


def save_moderation_queue() -> None:
    global moderation_queue
    os.makedirs(DATA_DIR, exist_ok=True)

    temp_file = MODERATION_QUEUE_FILE + '.tmp'
    try:
        with open(temp_file, 'w', encoding='utf-8') as f:
            json.dump(moderation_queue, f, indent=4, ensure_ascii=False)

        if os.path.exists(MODERATION_QUEUE_FILE):
            os.replace(temp_file, MODERATION_QUEUE_FILE)
        else:
            os.rename(temp_file, MODERATION_QUEUE_FILE)
    except Exception as e:
        if os.path.exists(temp_file):
            try:
                os.remove(temp_file)
            except Exception:
                pass
        raise e


def add_to_moderation_queue(
    message_key: str,
    original_chat_id: int,
    original_message_id: int,
    target_channel_id: Optional[int] = None,
    route_id: Optional[str] = None,
) -> None:
    global moderation_queue
    moderation_queue[message_key] = {
        "original_chat_id": original_chat_id,
        "original_message_id": original_message_id,
        "target_channel_id": target_channel_id,
        "route_id": route_id,
        "pending_ai_text": None,
    }
    save_moderation_queue()


def patch_moderation_queue_entry(message_key: str, **updates: Any) -> bool:
    """Обновляет поля записи очереди модерации (например черновик AI)."""
    global moderation_queue
    if message_key not in moderation_queue:
        return False
    entry = moderation_queue[message_key]
    if not isinstance(entry, dict):
        return False
    entry.update(updates)
    save_moderation_queue()
    return True


def remove_from_moderation_queue(message_key: str) -> None:
    global moderation_queue
    if message_key in moderation_queue:
        del moderation_queue[message_key]
        save_moderation_queue()


def peek_moderation_queue(message_key: str) -> Optional[Dict[str, Any]]:
    return moderation_queue.get(message_key)


def resolve_approval_target_channel_id(message_key: str, original_chat_id: int) -> Optional[int]:
    entry = peek_moderation_queue(message_key)
    if entry:
        tid = entry.get("target_channel_id")
        if tid is not None:
            return int(tid)
    norm = normalize_channel_id(original_chat_id)
    tid = resolve_target_channel_id_for_source(norm)
    if tid is not None:
        return int(tid)
    return None


load_moderation_queue()


def normalize_channel_id(channel_id: int) -> str:
    """
    Нормализует ID канала/чата к единому формату строки для хранения и сравнения.
    Для каналов/чатов с «маркированным» peer id (-100… / -chat_id) используем
    telethon.utils.resolve_id — так же, как в event.chat_id, без хрупкого str()[4:].
    Непомеченные неотрицательные id (как у Channel.id из get_entity) остаются как есть.
    """
    if channel_id >= 0:
        return str(channel_id)
    try:
        from telethon import utils as _tg_utils

        inner, _peer = _tg_utils.resolve_id(channel_id)
        return str(inner)
    except Exception:
        if channel_id < -100000000000:
            return str(channel_id)[4:]
        return str(channel_id)