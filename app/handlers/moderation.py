import logging
from io import BytesIO
from typing import Optional

from aiogram import Bot, F, Router
from aiogram.types import CallbackQuery
from telethon import TelegramClient
from telethon.tl.custom.message import Message as TelethonMessage

import settings as config
from app.i18n import tr
from app.utils.helpers import is_admin
from app.utils.telethon_albums import fetch_album_messages
from app.keyboards.inline import moderation_keyboard

router = Router()
logger = logging.getLogger(__name__)

TG_CAPTION_MAX = 1024


def _loc(locale: Optional[str]) -> str:
    return locale or "ru"


def _caption_clip(text: str) -> str:
    t = (text or "").strip()
    if len(t) <= TG_CAPTION_MAX:
        return t
    return t[: TG_CAPTION_MAX - 3] + "..."


def _name_bytesio_for_send_file(buf: BytesIO, src: TelethonMessage) -> None:
    f = getattr(src, "file", None)
    name = getattr(f, "name", None) if f else None
    if name and isinstance(name, str) and "." in name:
        buf.name = name
        return
    if src.photo:
        buf.name = "photo.jpg"
    elif getattr(src, "video_note", None) and src.video_note:
        buf.name = "video_note.mp4"
    elif getattr(src, "gif", None) and src.gif:
        buf.name = "animation.mp4"
    elif src.video:
        buf.name = "video.mp4"
    elif src.voice:
        buf.name = "voice.ogg"
    elif src.audio:
        buf.name = "audio.mp3"
    else:
        buf.name = "file.bin"


async def _publish_with_ai_text_2post(
    telethon_client: TelegramClient,
    target_channel_id: int,
    src: TelethonMessage,
    text: str,
    locale: str,
) -> None:
    caption = _caption_clip(text)

    gid = getattr(src, "grouped_id", None)
    if gid:
        album = await fetch_album_messages(telethon_client, src.chat_id, src)
        sorted_msgs = sorted(album, key=lambda m: m.id)
        media_items = [msg for msg in sorted_msgs if msg.media]
        if not media_items:
            await telethon_client.send_message(target_channel_id, message=caption)
            return
        files = [msg.media for msg in media_items]
        if len(files) == 1:
            await telethon_client.send_file(
                target_channel_id,
                file=files[0],
                caption=caption,
                force_document=False,
            )
        else:
            await telethon_client.send_file(
                target_channel_id,
                file=files,
                caption=caption,
                force_document=False,
            )
        return

    if not src.media:
        await telethon_client.send_message(target_channel_id, message=caption)
        return

    buf = BytesIO()
    await src.download_media(file=buf)
    buf.seek(0)
    _name_bytesio_for_send_file(buf, src)

    if src.photo:
        await telethon_client.send_file(
            target_channel_id,
            file=buf,
            caption=caption,
            force_document=False,
        )
        return
    if getattr(src, "video_note", None) and src.video_note:
        await telethon_client.send_file(
            target_channel_id,
            file=buf,
            caption=caption or None,
            video_note=True,
        )
        return
    if getattr(src, "gif", None) and src.gif:
        await telethon_client.send_file(
            target_channel_id,
            file=buf,
            caption=caption or None,
            force_document=False,
            nosound_video=False,
        )
        return
    if src.video:
        await telethon_client.send_file(
            target_channel_id,
            file=buf,
            caption=caption,
            force_document=False,
            supports_streaming=True,
        )
        return
    if src.voice:
        await telethon_client.send_file(
            target_channel_id,
            file=buf,
            caption=caption or None,
            voice_note=True,
        )
        return
    if src.audio:
        await telethon_client.send_file(
            target_channel_id,
            file=buf,
            caption=caption or None,
            force_document=False,
        )
        return
    if src.document:
        await telethon_client.send_file(
            target_channel_id,
            file=buf,
            caption=caption or None,
            force_document=True,
        )
        return

    await telethon_client.send_message(target_channel_id, message=caption)


async def _send_album_2post(
    telethon_client: TelegramClient,
    album: list[TelethonMessage],
    target_channel_id: int,
    caption: str,
) -> None:
    sorted_msgs = sorted(album, key=lambda m: m.id)
    media_items = [msg for msg in sorted_msgs if msg.media]
    if not media_items:
        await telethon_client.send_message(target_channel_id, message=caption)
        return

    files = [msg.media for msg in media_items]
    if len(files) == 1:
        await telethon_client.send_file(
            target_channel_id,
            file=files[0],
            caption=caption,
            force_document=False,
        )
    else:
        await telethon_client.send_file(
            target_channel_id,
            file=files,
            caption=caption,
            force_document=False,
        )


async def _send_single_2post(
    telethon_client: TelegramClient,
    message: TelethonMessage,
    target_channel_id: int,
    caption: str,
) -> None:
    if message.media:
        buf = BytesIO()
        await message.download_media(file=buf)
        buf.seek(0)
        _name_bytesio_for_send_file(buf, message)

        if message.photo:
            await telethon_client.send_file(
                target_channel_id,
                file=buf,
                caption=caption,
                force_document=False,
            )
            return
        if getattr(message, "video_note", None) and message.video_note:
            await telethon_client.send_file(
                target_channel_id,
                file=buf,
                caption=caption or None,
                video_note=True,
            )
            return
        if getattr(message, "gif", None) and message.gif:
            await telethon_client.send_file(
                target_channel_id,
                file=buf,
                caption=caption or None,
                force_document=False,
            )
            return
        if message.video:
            await telethon_client.send_file(
                target_channel_id,
                file=buf,
                caption=caption,
                force_document=False,
                supports_streaming=True,
            )
            return
        if message.voice:
            await telethon_client.send_file(
                target_channel_id,
                file=buf,
                caption=caption or None,
                voice_note=True,
            )
            return
        if message.audio:
            await telethon_client.send_file(
                target_channel_id,
                file=buf,
                caption=caption or None,
                force_document=False,
            )
            return
        if message.document:
            await telethon_client.send_file(
                target_channel_id,
                file=buf,
                caption=caption or None,
                force_document=True,
            )
            return

    await telethon_client.send_message(target_channel_id, message=caption)


@router.callback_query(F.data.startswith("mod_approve:"))
async def cq_moderation_approve(callback: CallbackQuery, bot: Bot, locale: Optional[str]):
    lc = _loc(locale)
    if not is_admin(callback.from_user.id, config.ADMIN_IDS):
        await callback.answer(tr(lc, "mod_only_admins"), show_alert=True)
        return

    telethon_client: TelegramClient = bot.telethon_client
    current_text_for_fallback = (
        callback.message.text or callback.message.caption or tr(lc, "mod_moderation_no_text")
    )

    if not telethon_client or not telethon_client.is_connected():
        await callback.answer(tr(lc, "mod_telethon_inactive"), show_alert=True)
        try:
            extra = f"\n\n⚠️ {tr(lc, 'mod_telethon_inactive')}"
            if callback.message.caption is not None:
                await callback.message.edit_caption(caption=f"{current_text_for_fallback}{extra}", reply_markup=None)
            elif callback.message.text is not None:
                await callback.message.edit_text(f"{current_text_for_fallback}{extra}", reply_markup=None)
            else:
                await callback.message.edit_reply_markup(reply_markup=None)
        except Exception as e_edit:
            logger.error("MODERATION: edit fail (telethon inactive): %s", e_edit)
        return

    try:
        _, original_chat_id_str, original_message_id_str = callback.data.split(":")
        original_chat_id = int(original_chat_id_str)
        original_message_id = int(original_message_id_str)
    except ValueError:
        await callback.answer(tr(lc, "mod_bad_callback"), show_alert=True)
        try:
            extra = f"\n\n⚠️ {tr(lc, 'mod_invalid_moderation')}"
            if callback.message.caption is not None:
                await callback.message.edit_caption(caption=f"{current_text_for_fallback}{extra}", reply_markup=None)
            elif callback.message.text is not None:
                await callback.message.edit_text(f"{current_text_for_fallback}{extra}", reply_markup=None)
            else:
                await callback.message.edit_reply_markup(reply_markup=None)
        except Exception as e_edit:
            logger.error("MODERATION: edit fail (bad callback): %s", e_edit)
        return

    message_key = f"{original_chat_id}:{original_message_id}"
    target_channel_id = config.resolve_approval_target_channel_id(message_key, original_chat_id)

    if not target_channel_id:
        await callback.answer(tr(lc, "mod_no_target"), show_alert=True)
        try:
            extra = tr(lc, "mod_no_target_hint")
            if callback.message.caption is not None:
                await callback.message.edit_caption(caption=f"{current_text_for_fallback}{extra}", reply_markup=None)
            elif callback.message.text is not None:
                await callback.message.edit_text(f"{current_text_for_fallback}{extra}", reply_markup=None)
            else:
                await callback.message.edit_reply_markup(reply_markup=None)
        except Exception as e_edit:
            logger.error("MODERATION: edit fail (no target): %s", e_edit)
        return

    new_status_text = tr(lc, "mod_status_approved_sent")
    should_remove_from_queue = False

    try:
        message_to_copy: TelethonMessage = await telethon_client.get_messages(
            original_chat_id, ids=original_message_id
        )

        if not message_to_copy:
            new_status_text = "\n\n❌ " + tr(lc, "mod_original_missing")
            await callback.answer(tr(lc, "mod_original_missing"), show_alert=True)
            should_remove_from_queue = True
        else:
            entry = config.peek_moderation_queue(message_key) or {}
            override = (entry.get("pending_ai_text") or "").strip()

            gid = getattr(message_to_copy, "grouped_id", None)
            if override:
                try:
                    await _publish_with_ai_text_2post(
                        telethon_client, target_channel_id, message_to_copy, override, lc
                    )
                    await callback.answer(tr(lc, "mod_approved_ai"))
                    should_remove_from_queue = True
                except Exception as e:
                    logger.error(
                        "MODERATION: AI-override publish error msg %s: %s",
                        original_message_id,
                        e,
                        exc_info=True,
                    )
                    new_status_text = tr(lc, "mod_publish_ai_error", err=e)
                    await callback.answer(tr(lc, "mod_approve_error", err=e), show_alert=True)
            else:
                if gid:
                    album = await fetch_album_messages(
                        telethon_client, original_chat_id, message_to_copy
                    )
                    caption_for_album = next(
                        (msg.text or "" for msg in sorted(album, key=lambda m: m.id) if msg.text), ""
                    )
                    await _send_album_2post(
                        telethon_client, album, target_channel_id, caption_for_album
                    )
                else:
                    cap = message_to_copy.text or ""
                    await _send_single_2post(
                        telethon_client, message_to_copy, target_channel_id, cap
                    )
                await callback.answer(tr(lc, "mod_approved_sent"))
                should_remove_from_queue = True

    except Exception as e:
        logger.error(
            "MODERATION: approve error msg %s from %s: %s",
            original_message_id,
            original_chat_id,
            e,
            exc_info=True,
        )
        new_status_text = f"\n\n⚠️ {e}"
        await callback.answer(tr(lc, "mod_approve_error", err=e), show_alert=True)

    if should_remove_from_queue:
        config.remove_from_moderation_queue(message_key)

    try:
        original_caption = callback.message.caption
        original_text = callback.message.text

        if original_caption is not None:
            await callback.message.edit_caption(caption=f"{original_caption}{new_status_text}", reply_markup=None)
        elif original_text is not None:
            await callback.message.edit_text(text=f"{original_text}{new_status_text}", reply_markup=None)
        else:
            await callback.message.edit_reply_markup(reply_markup=None)
            await bot.send_message(callback.message.chat.id, text=new_status_text.strip())
    except Exception as edit_e:
        logger.error("MODERATION: edit after approve: %s", edit_e, exc_info=True)
        await bot.send_message(callback.message.chat.id, text=new_status_text.strip())


@router.callback_query(F.data.startswith("mod_reject:"))
async def cq_moderation_reject(callback: CallbackQuery, bot: Bot, locale: Optional[str]):
    lc = _loc(locale)
    if not is_admin(callback.from_user.id, config.ADMIN_IDS):
        await callback.answer(tr(lc, "mod_only_admins"), show_alert=True)
        return

    try:
        _, original_chat_id_str, original_message_id_str = callback.data.split(":")
        message_key = f"{original_chat_id_str}:{original_message_id_str}"
        config.remove_from_moderation_queue(message_key)
    except ValueError:
        pass

    new_status_text = tr(lc, "mod_status_rejected")
    try:
        original_caption = callback.message.caption
        original_text = callback.message.text

        if original_caption is not None:
            await callback.message.edit_caption(caption=f"{original_caption}{new_status_text}", reply_markup=None)
        elif original_text is not None:
            await callback.message.edit_text(text=f"{original_text}{new_status_text}", reply_markup=None)
        else:
            await callback.message.edit_reply_markup(reply_markup=None)
            await bot.send_message(callback.message.chat.id, text=new_status_text.strip())
        await callback.answer(tr(lc, "mod_reject_done"))
    except Exception as e:
        logger.error("MODERATION: reject edit: %s", e, exc_info=True)
        await callback.answer(tr(lc, "mod_reject_error", err=e), show_alert=True)
        await bot.send_message(callback.message.chat.id, text=new_status_text.strip())