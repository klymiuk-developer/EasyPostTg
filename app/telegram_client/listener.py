import asyncio
import html
import logging
from typing import Optional

from telethon import TelegramClient, events
from telethon.tl.custom.message import Message as TelethonMessage
from telethon.tl.functions.channels import JoinChannelRequest
from telethon.errors import (
    FloodWaitError,
    UserAlreadyParticipantError,
    ChannelPrivateError,
)
from aiogram import Bot as AiogramBot
from aiogram.types import (
    BufferedInputFile,
    InputMediaPhoto,
    InputMediaVideo,
    InlineKeyboardMarkup,
)
from io import BytesIO

import settings as config
from app.i18n import get_locale, tr
from app.keyboards.inline import moderation_keyboard
from app.utils.telegram_media import send_album_via_telethon

logger = logging.getLogger(__name__)

TELEGRAM_MOD_CAPTION_MAX = 1024
_PREVIEW_MAX_BYTES = 5 * 1024 * 1024
_PREVIEW_DL_TIMEOUT_SEC = 12.0

_HANDLE_SEM = asyncio.Semaphore(4)
_UNTRACKED_CHANNEL_LOG_INTERVAL = 90.0
_last_untracked_channel_log: dict[str, float] = {}

_sync_task: Optional[asyncio.Task] = None


async def _ensure_subscribed(client: TelegramClient) -> None:
    keys = config.collect_tracked_source_ids_normalized()
    for key in keys:
        try:
            peer = config.normalized_source_key_to_telethon_chat_id(key)
        except ValueError as e:
            logger.warning("LISTENER: skip invalid source key %r: %s", key, e)
            continue
        try:
            entity = await client.get_entity(peer)
            await client(JoinChannelRequest(entity))
            logger.debug("LISTENER: joined/verified source key=%s peer=%s", key, peer)
        except UserAlreadyParticipantError:
            logger.debug("LISTENER: already member key=%s peer=%s", key, peer)
        except ChannelPrivateError:
            logger.warning("LISTENER: no access to private source key=%s", key)
        except Exception as e:
            logger.warning("LISTENER: failed to join source key=%s: %s", key, e)
        await asyncio.sleep(0.2)


async def _sync_loop(client: TelegramClient) -> None:
    while True:
        try:
            await asyncio.sleep(300)
            if client.is_connected():
                await _ensure_subscribed(client)
                await client.get_dialogs(limit=120)
        except asyncio.CancelledError:
            break
        except Exception as e:
            logger.warning("LISTENER: sync_loop error: %s", e)


async def _do_catch_up(client: TelegramClient) -> None:
    try:
        await client.catch_up()
        logger.info("LISTENER: catch_up() done")
    except Exception as e:
        logger.warning("LISTENER: catch_up() failed: %s", e)


def _is_tracked_channel(event_peer_id: int) -> bool:
    try:
        if event_peer_id is None or event_peer_id > 0:
            return False
        norm = config.normalize_channel_id(event_peer_id)
        return config.is_tracked_source(norm)
    except Exception:
        return False


def _log_once_untracked(event_peer_id: int) -> None:
    try:
        norm = config.normalize_channel_id(event_peer_id)
        now = asyncio.get_event_loop().time()
        prev = _last_untracked_channel_log.get(norm, 0.0)
        if now - prev >= _UNTRACKED_CHANNEL_LOG_INTERVAL:
            _last_untracked_channel_log[norm] = now
            logger.info(
                "LISTENER: post from untracked channel peer=%s key=%s",
                event_peer_id,
                norm,
            )
    except Exception:
        pass


def _listener_filter_new_message(event: events.NewMessage.Event) -> bool:
    try:
        raw = event.chat_id
        if raw is None or raw > 0:
            return False
        norm = config.normalize_channel_id(raw)
        if not config.is_tracked_source(norm):
            _log_once_untracked(raw)
            return False
        if getattr(event.message, "grouped_id", None):
            logger.debug(
                "LISTENER: skip grouped message %s (album handler owns it)",
                event.message.id,
            )
            return False
        return True
    except Exception as e:
        logger.warning("LISTENER: NewMessage filter error: %s", e)
        return False


def _listener_filter_album(event: events.Album.Event) -> bool:
    try:
        raw = event.chat_id
        if raw is None or raw > 0:
            return False
        norm = config.normalize_channel_id(raw)
        if not config.is_tracked_source(norm):
            _log_once_untracked(raw)
            return False
        return True
    except Exception as e:
        logger.warning("LISTENER: Album filter error: %s", e)
        return False


def _truncate_caption(text: str, limit: int = TELEGRAM_MOD_CAPTION_MAX) -> str:
    if len(text) <= limit:
        return text
    return text[: max(0, limit - 3)] + "..."


async def _retry_on_flood(func, *args, max_retries: int = 3, **kwargs):
    for attempt in range(max_retries):
        try:
            return await func(*args, **kwargs)
        except FloodWaitError as e:
            if attempt < max_retries - 1:
                wait_time = getattr(e, "seconds", 60)
                logger.warning(
                    "FloodWait: sleeping %ss (attempt %s/%s)",
                    wait_time, attempt + 1, max_retries,
                )
                await asyncio.sleep(wait_time)
            else:
                logger.error("FloodWait: exhausted retries")
                raise
        except Exception:
            raise


async def _send_album_to_target(
    client: TelegramClient,
    album_messages: list[TelethonMessage],
    target_channel_id: int,
    caption: Optional[str] = None,
) -> None:
    if not album_messages:
        return
    media_items = [msg for msg in album_messages if msg.media]
    if not media_items:
        first_text = caption if caption else (album_messages[0].text or "")
        await _retry_on_flood(client.send_message, target_channel_id, message=first_text)
        return
    if caption is None:
        caption = next((msg.text or "" for msg in album_messages if msg.text), "")
    await send_album_via_telethon(
        client, target_channel_id, album_messages, caption=caption
    )


async def _download_telethon_media(msg: TelethonMessage) -> Optional[tuple[BytesIO, str]]:
    try:
        buf = BytesIO()
        await asyncio.wait_for(
            msg.download_media(file=buf),
            timeout=_PREVIEW_DL_TIMEOUT_SEC,
        )
        buf.seek(0)
        if msg.photo:
            buf.name = "photo.jpg"
        elif getattr(msg, "video", None):
            f = getattr(msg, "file", None)
            name = getattr(f, "name", None) if f else None
            buf.name = name if (name and isinstance(name, str)) else "video.mp4"
        else:
            buf.name = "file.bin"
        return buf, buf.name
    except Exception as e:
        logger.warning("LISTENER: media download failed: %s", e)
        return None


async def _send_album_to_admin_2post(
    bot: AiogramBot,
    album_messages: list[TelethonMessage],
    admin_chat_id: int,
    source_title: str,
    route_name: str,
    original_chat_id: int,
    locale: str,
) -> Optional[str]:
    album_count = len(album_messages)
    route_line = (
        tr(locale, "modcap_route", name=html.escape(str(route_name or "")))
        if route_name
        else ""
    )
    header_text = (
        tr(locale, "modcap_album_notice", count=album_count, title=html.escape(str(source_title)))
        + route_line
        + tr(locale, "modcap_msg_id", mid=f"{album_messages[0].id}...")
    )
    kbd = moderation_keyboard(
        original_message_id=album_messages[0].id,
        original_chat_id=original_chat_id,
        locale=locale,
    )

    sorted_msgs = sorted(album_messages, key=lambda m: m.id)
    caption_text = next((msg.text or "" for msg in sorted_msgs if msg.text), "")
    visible_caption = caption_text[:200]
    mod_text = header_text
    if visible_caption:
        mod_text += "\n\n" + visible_caption
    cap = _truncate_caption(mod_text)

    input_media_list = []
    for idx, msg in enumerate(sorted_msgs):
        msg_caption = cap if idx == 0 else None
        dl_result = await _download_telethon_media(msg)
        if dl_result is None:
            buf = BytesIO(b"")
            buf.name = "file.bin"
            dl_result = (buf, "file.bin")

        buf, fname = dl_result
        input_file = BufferedInputFile(buf.read(), filename=fname)
        buf.close()

        if msg.photo:
            input_media_list.append(
                InputMediaPhoto(media=input_file, caption=msg_caption, parse_mode="HTML")
            )
        elif getattr(msg, "video", None):
            input_media_list.append(
                InputMediaVideo(media=input_file, caption=msg_caption)
            )
        else:
            input_media_list.append(
                InputMediaPhoto(media=input_file, caption=msg_caption)
            )

    try:
        await _retry_on_flood(
            bot.send_media_group,
            admin_chat_id,
            media=input_media_list,
        )
    except Exception as e:
        logger.warning("LISTENER: send_media_group failed, falling back: %s", e)
        await _retry_on_flood(
            bot.send_message,
            admin_chat_id,
            cap,
            reply_markup=kbd,
            parse_mode="HTML",
            disable_web_page_preview=True,
        )
        return f"{original_chat_id}:{album_messages[0].id}"

    try:
        await _retry_on_flood(
            bot.send_message,
            admin_chat_id,
            cap,
            reply_markup=kbd,
            parse_mode="HTML",
            disable_web_page_preview=True,
        )
    except Exception as e:
        logger.warning("LISTENER: keyboard message failed: %s", e)

    return f"{original_chat_id}:{album_messages[0].id}"


async def _send_album_to_target_2post(
    client: TelegramClient,
    album_messages: list[TelethonMessage],
    target_channel_id: int,
    caption: Optional[str] = None,
    kbd: Optional[InlineKeyboardMarkup] = None,
) -> None:
    if not album_messages:
        return

    sorted_msgs = sorted(album_messages, key=lambda m: m.id)
    media_items = [msg for msg in sorted_msgs if msg.media]
    if not media_items:
        text = caption or (sorted_msgs[0].text or "")
        await _retry_on_flood(client.send_message, target_channel_id, message=text)
        return

    if caption is None:
        caption = next((msg.text or "" for msg in sorted_msgs if msg.text), "")

    files = [msg.media for msg in media_items]

    if len(files) == 1:
        await _retry_on_flood(
            client.send_file,
            target_channel_id,
            file=files[0],
            caption=caption,
            force_document=False,
            buttons=kbd,
        )
    else:
        await _retry_on_flood(
            client.send_file,
            target_channel_id,
            file=files,
            caption=caption,
            force_document=False,
        )
        if kbd:
            try:
                await _retry_on_flood(
                    client.send_message,
                    target_channel_id,
                    " ",
                    buttons=kbd,
                )
            except Exception as e:
                logger.warning("LISTENER: target keyboard message failed: %s", e)


async def handle_new_message(
    event: events.NewMessage.Event,
    aiogram_bot: AiogramBot,
    telethon_client: TelegramClient,
):
    message: TelethonMessage = event.message
    raw_source_id = event.chat_id
    norm_source = config.normalize_channel_id(raw_source_id)

    target_channel_id = config.resolve_target_channel_id_for_source(norm_source)
    route_id = config.find_route_id_for_source(norm_source)
    route_name = (
        (config.get_routes().get(route_id, {}).get("name") or route_id or "")
        if route_id
        else ""
    )
    premoderation = config.current_settings.get("premoderation_enabled", True)
    moderation_chat_id = (
        config.current_settings.get("moderation_chat_id")
        or (config.ADMIN_IDS[0] if config.ADMIN_IDS else None)
    )
    mod_locale = get_locale(int(moderation_chat_id)) if moderation_chat_id else "ru"

    logger.info(
        "LISTENER: NewMessage msg=%s from=%s target=%s premod=%s",
        message.id, raw_source_id, target_channel_id, premoderation,
    )

    if premoderation:
        if not moderation_chat_id:
            logger.warning("LISTENER: premod ON but no moderation_chat_id — skipping")
            return

        try:
            sender_entity = await asyncio.wait_for(
                telethon_client.get_entity(raw_source_id),
                timeout=20.0,
            )
        except asyncio.TimeoutError:
            logger.error("LISTENER: get_entity timeout peer=%s", raw_source_id)
            sender_entity = None

        sender_title = (
            getattr(sender_entity, "title", None)
            or getattr(sender_entity, "username", None)
            or f"ID: {raw_source_id}"
        )
        sender_safe = html.escape(str(sender_title or ""))

        route_line = (
            tr(mod_locale, "modcap_route", name=html.escape(route_name))
            if route_name
            else ""
        )
        mod_text = (
            tr(mod_locale, "modcap_new_post", title=sender_safe)
            + route_line
            + tr(mod_locale, "modcap_msg_id", mid=message.id)
        )

        visible_len = max(0, TELEGRAM_MOD_CAPTION_MAX - len(mod_text) - 20)
        if message.text:
            mod_text += message.text[:visible_len] + (
                "..." if len(message.text) > visible_len else ""
            )

        kbd = moderation_keyboard(
            original_message_id=message.id,
            original_chat_id=raw_source_id,
            locale=mod_locale,
        )

        if message.media:
            await _send_single_media_to_admin(
                bot=aiogram_bot,
                message=message,
                admin_chat_id=moderation_chat_id,
                mod_text=mod_text,
                kbd=kbd,
                locale=mod_locale,
            )
        else:
            cap = _truncate_caption(mod_text)
            await _retry_on_flood(
                aiogram_bot.send_message,
                moderation_chat_id,
                cap,
                reply_markup=kbd,
                parse_mode="HTML",
                disable_web_page_preview=True,
            )

        config.add_to_moderation_queue(
            f"{raw_source_id}:{message.id}",
            raw_source_id,
            message.id,
            target_channel_id=target_channel_id,
            route_id=route_id,
        )
        logger.info(
            "LISTENER: queued for moderation msg=%s -> %s",
            message.id, moderation_chat_id,
        )
        return

    if not target_channel_id:
        logger.warning(
            "LISTENER: premod OFF, no target for source %s — skipping", raw_source_id
        )
        return

    try:
        if message.media:
            await _retry_on_flood(
                telethon_client.send_file,
                target_channel_id,
                file=message.media,
                caption=message.text or "",
                force_document=False,
            )
        else:
            await _retry_on_flood(
                telethon_client.send_message,
                target_channel_id,
                message=message,
            )

        logger.info(
            "LISTENER: copied single msg=%s from %s to %s",
            message.id, raw_source_id, target_channel_id,
        )
    except Exception as e:
        logger.error(
            "LISTENER: direct copy error %s -> %s: %s",
            raw_source_id, target_channel_id, e, exc_info=True,
        )
        if moderation_chat_id:
            try:
                await aiogram_bot.send_message(
                    moderation_chat_id,
                    f"⚠️ Ошибка копирования из {raw_source_id} в {target_channel_id}: {e}",
                )
            except Exception:
                pass


async def _send_single_media_to_admin(
    bot: AiogramBot,
    message: TelethonMessage,
    admin_chat_id: int,
    mod_text: str,
    kbd,
    locale: str,
):
    cap = _truncate_caption(mod_text)

    if message.photo:
        file_size = getattr(getattr(message, "file", None), "size", None)
        too_large = isinstance(file_size, int) and file_size > _PREVIEW_MAX_BYTES
        if too_large:
            await _retry_on_flood(
                bot.send_message,
                admin_chat_id,
                cap + tr(locale, "modcap_media_unsupported"),
                reply_markup=kbd,
                parse_mode="HTML",
                disable_web_page_preview=True,
            )
            return

        buf = BytesIO()
        try:
            await asyncio.wait_for(
                message.download_media(file=buf),
                timeout=_PREVIEW_DL_TIMEOUT_SEC,
            )
            buf.seek(0)
            input_file = BufferedInputFile(buf.read(), filename="photo.jpg")
            await _retry_on_flood(
                bot.send_photo,
                admin_chat_id,
                input_file,
                caption=cap,
                reply_markup=kbd,
                parse_mode="HTML",
            )
        finally:
            buf.close()
        return

    if getattr(message, "video", None):
        file_size = getattr(getattr(message, "file", None), "size", None)
        too_large = isinstance(file_size, int) and file_size > _PREVIEW_MAX_BYTES
        if too_large:
            await _retry_on_flood(
                bot.send_message,
                admin_chat_id,
                cap + tr(locale, "modcap_media_unsupported"),
                reply_markup=kbd,
                parse_mode="HTML",
                disable_web_page_preview=True,
            )
            return

        buf = BytesIO()
        try:
            await asyncio.wait_for(
                message.download_media(file=buf),
                timeout=_PREVIEW_DL_TIMEOUT_SEC,
            )
            buf.seek(0)
            f = getattr(message, "file", None)
            name = getattr(f, "name", None) if f else None
            fname = name if (name and isinstance(name, str)) else "video.mp4"
            input_file = BufferedInputFile(buf.read(), filename=fname)
            await _retry_on_flood(
                bot.send_video,
                admin_chat_id,
                input_file,
                caption=cap,
                reply_markup=kbd,
                parse_mode="HTML",
            )
        finally:
            buf.close()
        return

    buf = BytesIO()
    try:
        await asyncio.wait_for(
            message.download_media(file=buf),
            timeout=_PREVIEW_DL_TIMEOUT_SEC,
        )
        buf.seek(0)
        f = getattr(message, "file", None)
        name = getattr(f, "name", None) if f else None
        fname = name if (name and isinstance(name, str)) else "file.bin"
        input_file = BufferedInputFile(buf.read(), filename=fname)
        await _retry_on_flood(
            bot.send_document,
            admin_chat_id,
            input_file,
            caption=cap,
            reply_markup=kbd,
            parse_mode="HTML",
        )
    finally:
        buf.close()


async def handle_album(
    event: events.Album.Event,
    aiogram_bot: AiogramBot,
    telethon_client: TelegramClient,
):
    raw_source_id = event.chat_id

    album_messages: list[TelethonMessage] = sorted(event.messages, key=lambda m: m.id)

    if not album_messages:
        logger.warning("LISTENER: Album event with zero messages from %s", raw_source_id)
        return

    norm_source = config.normalize_channel_id(raw_source_id)

    first = album_messages[0]
    grouped_id = getattr(first, "grouped_id", None)
    logger.info(
        "LISTENER: Album (gid=%s) %s messages from %s, first msg_id=%s",
        grouped_id, len(album_messages), raw_source_id, first.id,
    )

    target_channel_id = config.resolve_target_channel_id_for_source(norm_source)
    route_id = config.find_route_id_for_source(norm_source)
    route_name = (
        (config.get_routes().get(route_id, {}).get("name") or route_id or "")
        if route_id
        else ""
    )
    premoderation = config.current_settings.get("premoderation_enabled", True)
    moderation_chat_id = (
        config.current_settings.get("moderation_chat_id")
        or (config.ADMIN_IDS[0] if config.ADMIN_IDS else None)
    )
    mod_locale = get_locale(int(moderation_chat_id)) if moderation_chat_id else "ru"

    if premoderation:
        if not moderation_chat_id:
            logger.warning("LISTENER: album premod ON but no moderation_chat_id — skipping")
            return

        try:
            sender_entity = await asyncio.wait_for(
                telethon_client.get_entity(raw_source_id),
                timeout=20.0,
            )
        except asyncio.TimeoutError:
            logger.error("LISTENER: album get_entity timeout peer=%s", raw_source_id)
            sender_entity = None

        sender_title = (
            getattr(sender_entity, "title", None)
            or getattr(sender_entity, "username", None)
            or f"ID: {raw_source_id}"
        )
        sender_safe = html.escape(str(sender_title or ""))

        msg_key = await _send_album_to_admin_2post(
            bot=aiogram_bot,
            album_messages=album_messages,
            admin_chat_id=moderation_chat_id,
            source_title=sender_safe,
            route_name=route_name,
            original_chat_id=raw_source_id,
            locale=mod_locale,
        )

        if msg_key:
            config.add_to_moderation_queue(
                msg_key,
                raw_source_id,
                first.id,
                target_channel_id=target_channel_id,
                route_id=route_id,
            )
            logger.info(
                "LISTENER: album queued for moderation gid=%s first_msg=%s -> %s",
                grouped_id, first.id, moderation_chat_id,
            )
        return

    if not target_channel_id:
        logger.warning(
            "LISTENER: album premod OFF, no target for source %s — skipping",
            raw_source_id,
        )
        return

    caption = next((msg.text or "" for msg in album_messages if msg.text), "")

    try:
        await send_album_via_telethon(
            telethon_client, target_channel_id, album_messages, caption=caption
        )
        logger.info(
            "LISTENER: album copied gid=%s (%s msgs) %s -> %s",
            grouped_id, len(album_messages), raw_source_id, target_channel_id,
        )
    except Exception as e:
        logger.error(
            "LISTENER: album copy error %s -> %s: %s",
            raw_source_id, target_channel_id, e, exc_info=True,
        )
        if moderation_chat_id:
            try:
                await aiogram_bot.send_message(
                    moderation_chat_id,
                    f"⚠️ Ошибка копирования альбома из {raw_source_id} в {target_channel_id}: {e}",
                )
            except Exception:
                pass


def _make_wrapper(name: str, handler_fn):
    async def wrapper(event):
        async with _HANDLE_SEM:
            try:
                await handler_fn(
                    event,
                    wrapper._bot,
                    wrapper._client,
                )
            except Exception as e:
                logger.error("LISTENER [%s]: unhandled exception: %s", name, e, exc_info=True)

    wrapper.__name__ = name
    wrapper._bot = None
    wrapper._client = None
    return wrapper


def _assign_refs(wrapped_fn, bot, client):
    wrapped_fn._bot = bot
    wrapped_fn._client = client


def _remove_handler_by_name(client: TelegramClient, target_name: str) -> None:
    removed = False
    for ev_builder, cb in client.list_event_handlers():
        if getattr(cb, "__name__", None) == target_name:
            try:
                client.remove_event_handler(cb, ev_builder)
                removed = True
                logger.debug("LISTENER: removed handler '%s'", target_name)
            except Exception as e:
                logger.warning("LISTENER: failed to remove handler '%s': %s", target_name, e)
            break
    if not removed:
        logger.debug("LISTENER: handler '%s' not found (may already be removed)", target_name)


_listener_task = None
aiogram_bot_instance: Optional[AiogramBot] = None
telethon_client_instance: Optional[TelegramClient] = None


async def stop_telethon_listener(client: TelegramClient):
    global _listener_task, _sync_task
    if _listener_task and not _listener_task.done():
        _listener_task.cancel()
        try:
            await _listener_task
        except asyncio.CancelledError:
            pass
        logger.info("LISTENER: listener task stopped.")
    _listener_task = None

    if _sync_task and not _sync_task.done():
        _sync_task.cancel()
        try:
            await _sync_task
        except asyncio.CancelledError:
            pass
        logger.info("LISTENER: sync task stopped.")
    _sync_task = None

    _remove_handler_by_name(client, "handle_new_message_wrapper")
    _remove_handler_by_name(client, "handle_album_wrapper")


async def start_telethon_listener(client: TelegramClient, aiogram_bot: AiogramBot):
    global _listener_task, aiogram_bot_instance, telethon_client_instance, _sync_task

    config.load_settings()
    aiogram_bot_instance = aiogram_bot
    telethon_client_instance = client
    source_ids = config.collect_telethon_source_chat_ids()

    if not source_ids:
        logger.info("LISTENER: no sources — clearing handlers")
        _remove_handler_by_name(client, "handle_new_message_wrapper")
        _remove_handler_by_name(client, "handle_album_wrapper")
        return

    _remove_handler_by_name(client, "handle_new_message_wrapper")
    _remove_handler_by_name(client, "handle_album_wrapper")

    await _ensure_subscribed(client)
    try:
        await client.get_dialogs(limit=120)
        logger.info("LISTENER: get_dialogs(120) done")
    except Exception as e:
        logger.warning("LISTENER: get_dialogs failed: %s", e)

    newmsg_wrapped = _make_wrapper("handle_new_message_wrapper", handle_new_message)
    _assign_refs(newmsg_wrapped, aiogram_bot, client)
    client.add_event_handler(
        newmsg_wrapped,
        events.NewMessage(chats=source_ids, func=_listener_filter_new_message),
    )

    album_wrapped = _make_wrapper("handle_album_wrapper", handle_album)
    _assign_refs(album_wrapped, aiogram_bot, client)
    client.add_event_handler(
        album_wrapped,
        events.Album(chats=source_ids, func=_listener_filter_album),
    )

    await _do_catch_up(client)

    if _sync_task is None or _sync_task.done():
        _sync_task = asyncio.create_task(_sync_loop(client))

    norm_keys = config.collect_tracked_source_ids_normalized()
    logger.info(
        "LISTENER: NewMessage (single) + Album (group) registered for %s chats. keys=%s",
        len(source_ids), norm_keys,
    )