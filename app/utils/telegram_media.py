# telegram_media.py

from __future__ import annotations

import asyncio
import logging
import os
import tempfile

from typing import List, Optional

from aiogram import Bot as AiogramBot
from aiogram.types import (
    FSInputFile,
    InputMediaPhoto,
    InputMediaVideo,
)

from telethon import TelegramClient
from telethon.tl.custom.message import Message as TelethonMessage

logger = logging.getLogger(__name__)

TG_CAPTION_MAX = 1024
_MAX_RETRIES = 3
_MEDIA_GROUP_LIMIT = 10


async def _retry_on_flood(func, *args, max_retries: int = _MAX_RETRIES, **kwargs):
    for attempt in range(max_retries):
        try:
            return await func(*args, **kwargs)

        except Exception as e:
            if "FLOOD_WAIT_" in type(e).__name__ or (
                hasattr(e, "seconds") and e.seconds is not None
            ):
                if attempt < max_retries - 1:
                    wait_time = getattr(e, "seconds", 60)

                    logger.warning(
                        "FloodWait: sleeping %ss (attempt %s/%s)",
                        wait_time,
                        attempt + 1,
                        max_retries,
                    )

                    await asyncio.sleep(wait_time)

                else:
                    logger.error("FloodWait: exhausted retries")
                    raise
            else:
                raise


def _safe_caption(text: Optional[str]) -> str:
    return (text or "")[:TG_CAPTION_MAX]


def _is_photo(msg: TelethonMessage) -> bool:
    return bool(msg.photo)


def _is_video(msg: TelethonMessage) -> bool:
    if getattr(msg, "video", None):
        return True

    file = getattr(msg, "file", None)

    if not file:
        return False

    mime = getattr(file, "mime_type", "") or ""

    if mime.startswith("video/"):
        return True

    if mime == "application/octet-stream":
        name = getattr(file, "name", "") or ""

        if name.lower().endswith(
            (
                ".mp4",
                ".mov",
                ".mkv",
                ".webm",
            )
        ):
            return True

    return False


def _supported_media(msg: TelethonMessage) -> bool:
    return _is_photo(msg) or _is_video(msg)


def _chunked(items, size):
    for i in range(0, len(items), size):
        yield items[i:i + size]


async def _download_media_file(
    msg: TelethonMessage,
) -> Optional[str]:
    try:
        temp_dir = tempfile.gettempdir()

        path = await msg.download_media(
            file=temp_dir,
        )

        if not path:
            logger.warning(
                "download_media returned empty path for message %s",
                msg.id,
            )

        return path

    except Exception as e:
        logger.error(
            "download_media failed for message %s: %s",
            msg.id,
            e,
        )
        return None


async def _cleanup_files(paths: List[str]):
    for path in paths:
        try:
            if path and os.path.exists(path):
                os.remove(path)

        except Exception as e:
            logger.warning(
                "cleanup failed for %s: %s",
                path,
                e,
            )


def _telethon_to_input_media(
    file_path: str,
    msg: TelethonMessage,
    caption: Optional[str],
):
    media = FSInputFile(file_path)

    if _is_photo(msg):
        return InputMediaPhoto(
            media=media,
            caption=caption,
        )

    if _is_video(msg):
        return InputMediaVideo(
            media=media,
            caption=caption,
            supports_streaming=True,
        )

    raise ValueError(
        f"Unsupported media type for message {msg.id}"
    )


async def send_album_via_telethon(
    client: TelegramClient,
    chat_id: int,
    album_messages: List[TelethonMessage],
    caption: Optional[str] = None,
) -> None:
    if not album_messages:
        return

    sorted_messages = sorted(
        album_messages,
        key=lambda m: m.id,
    )

    media_items = [
        msg for msg in sorted_messages
        if msg.media and _supported_media(msg)
    ]

    if not media_items:
        text = _safe_caption(
            caption or (sorted_messages[0].text or "")
        )

        await _retry_on_flood(
            client.send_message,
            chat_id,
            message=text,
        )

        return

    if caption is None:
        caption = next(
            (
                msg.text or ""
                for msg in sorted_messages
                if msg.text
            ),
            "",
        )

    caption = _safe_caption(caption)

    files = [msg.media for msg in media_items]

    if len(files) == 1:
        await _retry_on_flood(
            client.send_file,
            chat_id,
            file=files[0],
            caption=caption,
            force_document=False,
            supports_streaming=True,
        )

        return

    for idx, chunk in enumerate(
        _chunked(files, _MEDIA_GROUP_LIMIT)
    ):
        chunk_caption = caption if idx == 0 else ""

        await _retry_on_flood(
            client.send_file,
            chat_id,
            file=chunk,
            caption=chunk_caption,
            force_document=False,
            supports_streaming=True,
        )


async def send_album_via_aiogram(
    bot: AiogramBot,
    chat_id: int,
    album_messages: List[TelethonMessage],
    caption: Optional[str] = None,
) -> None:
    if not album_messages:
        return

    sorted_messages = sorted(
        album_messages,
        key=lambda m: m.id,
    )

    media_items = [
        msg for msg in sorted_messages
        if msg.media and _supported_media(msg)
    ]

    if not media_items:
        text = _safe_caption(
            caption or (sorted_messages[0].text or "")
        )

        await _retry_on_flood(
            bot.send_message,
            chat_id,
            text=text,
        )

        return

    if caption is None:
        caption = next(
            (
                msg.text or ""
                for msg in sorted_messages
                if msg.text
            ),
            "",
        )

    caption = _safe_caption(caption)

    if len(media_items) == 1:
        msg = media_items[0]

        path = await _download_media_file(msg)

        if not path:
            return

        try:
            media = FSInputFile(path)

            if _is_photo(msg):
                await _retry_on_flood(
                    bot.send_photo,
                    chat_id,
                    photo=media,
                    caption=caption,
                )

            elif _is_video(msg):
                await _retry_on_flood(
                    bot.send_video,
                    chat_id,
                    video=media,
                    caption=caption,
                    supports_streaming=True,
                )

        finally:
            await _cleanup_files([path])

        return

    for chunk_index, chunk in enumerate(
        _chunked(media_items, _MEDIA_GROUP_LIMIT)
    ):
        temp_paths = []

        try:
            media_group = []

            for media_index, msg in enumerate(chunk):
                path = await _download_media_file(msg)

                if not path:
                    continue

                temp_paths.append(path)

                current_caption = None

                if chunk_index == 0 and media_index == 0:
                    current_caption = caption

                media_group.append(
                    _telethon_to_input_media(
                        path,
                        msg,
                        current_caption,
                    )
                )

            if not media_group:
                continue

            await _retry_on_flood(
                bot.send_media_group,
                chat_id,
                media=media_group,
            )

        finally:
            await _cleanup_files(temp_paths)


async def send_single_via_telethon(
    client: TelegramClient,
    chat_id: int,
    message: TelethonMessage,
    caption: Optional[str] = None,
) -> None:
    cap = _safe_caption(
        caption if caption is not None else (message.text or "")
    )

    if message.media and _supported_media(message):
        await _retry_on_flood(
            client.send_file,
            chat_id,
            file=message.media,
            caption=cap,
            force_document=False,
            supports_streaming=True,
        )

    else:
        await _retry_on_flood(
            client.send_message,
            chat_id,
            message=cap,
        )


from app.utils.telethon_albums import fetch_album_messages


async def send_album_from_message_id(
    client: TelegramClient,
    source_chat_id: int,
    message_id: int,
    target_chat_id: int,
    caption: Optional[str] = None,
) -> None:
    try:
        msg = await client.get_messages(
            source_chat_id,
            ids=message_id,
        )

    except Exception as e:
        logger.error(
            "send_album_from_message_id: get_messages failed %s:%s — %s",
            source_chat_id,
            message_id,
            e,
        )
        return

    if not msg:
        logger.warning(
            "send_album_from_message_id: message %s not found in %s",
            message_id,
            source_chat_id,
        )
        return

    gid = getattr(msg, "grouped_id", None)

    if gid:
        album = await fetch_album_messages(
            client,
            source_chat_id,
            msg,
        )

        await send_album_via_telethon(
            client,
            target_chat_id,
            album,
            caption=caption,
        )

    else:
        await send_single_via_telethon(
            client,
            target_chat_id,
            msg,
            caption=caption,
        )