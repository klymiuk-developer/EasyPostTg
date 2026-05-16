"""
AI-перефразирование постов в карточке модерации.
"""
from __future__ import annotations

import html
import logging
from typing import Optional, Tuple

from aiogram import Bot, F, Router
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from telethon import TelegramClient

import settings as config
from app.i18n import tr
from app.keyboards.inline import (
    moderation_ai_result_keyboard,
    moderation_ai_submenu_keyboard,
    moderation_keyboard,
)
from app.services import ai_rewrite
from app.states.moderation_ai_states import ModerationAiStates
from app.utils.helpers import is_admin
from app.utils.telethon_albums import fetch_album_messages

router = Router()
logger = logging.getLogger(__name__)

TG_CHUNK = 3900


def _parse_mai_callback(data: str) -> Optional[Tuple[str, int, int]]:
    parts = (data or "").split(":", 2)
    if len(parts) != 3:
        return None
    kind, chat_s, mid_s = parts
    if not kind.startswith("mai_"):
        return None
    try:
        return kind, int(chat_s), int(mid_s)
    except ValueError:
        return None


async def _restore_moderation_buttons(
    callback: CallbackQuery, original_chat_id: int, original_message_id: int, locale: str
) -> None:
    try:
        await callback.message.edit_reply_markup(
            reply_markup=moderation_keyboard(original_message_id, original_chat_id, locale)
        )
    except Exception as e:
        logger.debug("edit_reply_markup restore: %s", e)


async def _load_post_plain_text(telethon_client: TelegramClient, chat_id: int, msg_id: int) -> Optional[str]:
    msg = await telethon_client.get_messages(chat_id, ids=msg_id)
    if not msg:
        return None
    if getattr(msg, "grouped_id", None):
        album = await fetch_album_messages(telethon_client, chat_id, msg)
        parts = []
        for m in album:
            t = (m.text or "").strip()
            if t:
                parts.append(t)
        if parts:
            return "\n\n".join(parts)
        return None
    t = (msg.text or "").strip()
    return t or None


async def _send_ai_result_reply(
    callback: CallbackQuery,
    original_chat_id: int,
    original_message_id: int,
    result_text: str,
    locale: str,
) -> None:
    kb = moderation_ai_result_keyboard(original_chat_id, original_message_id, locale)
    head = tr(locale, "modai_result_head")
    body = html.escape(result_text)
    full = head + body
    max_one = 4090
    if len(full) <= max_one:
        await callback.message.reply(full, parse_mode="HTML", reply_markup=kb)
        return
    split = max(500, max_one - len(head) - 120)
    await callback.message.reply(
        head
        + body[:split]
        + tr(locale, "modai_truncated"),
        parse_mode="HTML",
    )
    await callback.message.reply(body[split:], parse_mode="HTML", reply_markup=kb)


async def _run_ai_and_store(
    callback: CallbackQuery,
    message_key: str,
    original_chat_id: int,
    original_message_id: int,
    system_instruction: str,
    telethon_client: TelegramClient,
    locale: str,
) -> None:
    post_text = await _load_post_plain_text(telethon_client, original_chat_id, original_message_id)
    if not post_text:
        await callback.answer(tr(locale, "modai_no_text"), show_alert=True)
        return
    try:
        await callback.answer(tr(locale, "modai_wait"))
    except Exception:
        pass
    try:
        result = await ai_rewrite.rewrite_with_system_instruction(post_text, system_instruction)
    except (RuntimeError, ValueError) as e:
        await callback.message.reply(f"⚠️ {html.escape(str(e))}", parse_mode="HTML")
        logger.warning("moderation AI: %s", e)
        return
    except Exception as e:
        logger.exception("moderation AI: %s", e)
        await callback.message.reply(f"⚠️ {html.escape(str(e))}", parse_mode="HTML")
        return

    config.patch_moderation_queue_entry(message_key, pending_ai_text=result)
    await _restore_moderation_buttons(callback, original_chat_id, original_message_id, locale)
    await _send_ai_result_reply(callback, original_chat_id, original_message_id, result, locale)


@router.callback_query(F.data.startswith("mai_"))
async def cq_moderation_ai(
    callback: CallbackQuery,
    state: FSMContext,
    bot: Bot,
    locale: Optional[str],
    user_id: Optional[int],
):
    if locale is None:
        from app.handlers.common import _send_need_language

        await _send_need_language(callback.message)
        await callback.answer()
        return
    if not is_admin(callback.from_user.id, config.ADMIN_IDS):
        await callback.answer(tr(locale, "modai_admins_only"), show_alert=True)
        return

    parsed = _parse_mai_callback(callback.data or "")
    if not parsed:
        await callback.answer(tr(locale, "bad_button_data"), show_alert=True)
        return

    kind, original_chat_id, original_message_id = parsed
    message_key = f"{original_chat_id}:{original_message_id}"
    entry = config.peek_moderation_queue(message_key)
    if not entry:
        await callback.answer(tr(locale, "post_not_in_queue"), show_alert=True)
        return

    telethon_client: TelegramClient = bot.telethon_client
    if not telethon_client or not telethon_client.is_connected():
        await callback.answer(tr(locale, "telethon_off"), show_alert=True)
        return

    if kind == "mai_s":
        await callback.message.edit_reply_markup(
            reply_markup=moderation_ai_submenu_keyboard(original_chat_id, original_message_id, locale)
        )
        await callback.answer()
        return

    if kind == "mai_b":
        await _restore_moderation_buttons(callback, original_chat_id, original_message_id, locale)
        await callback.answer()
        return

    if kind == "mai_z":
        config.patch_moderation_queue_entry(message_key, pending_ai_text=None)
        await _restore_moderation_buttons(callback, original_chat_id, original_message_id, locale)
        await callback.answer(tr(locale, "modai_draft_cleared"))
        return

    if kind == "mai_r":
        route_id = entry.get("route_id") or config.find_route_id_for_source(
            config.normalize_channel_id(original_chat_id)
        )
        system_instruction = ai_rewrite.system_instruction_for_route(route_id)
        await _run_ai_and_store(
            callback,
            message_key,
            original_chat_id,
            original_message_id,
            system_instruction,
            telethon_client,
            locale,
        )
        return

    if kind == "mai_u":
        if not config.AI_API_KEY or not str(config.AI_API_KEY).strip():
            await callback.answer(tr(locale, "ai_no_key_alert"), show_alert=True)
            return
        await state.set_state(ModerationAiStates.waiting_paraphrase_custom_instruction)
        await state.update_data(
            mod_ai_chat_id=original_chat_id,
            mod_ai_message_id=original_message_id,
            mod_ai_message_key=message_key,
        )
        await _restore_moderation_buttons(callback, original_chat_id, original_message_id, locale)
        await callback.message.reply(tr(locale, "modai_custom_intro"), parse_mode="HTML")
        await callback.answer()
        return

    await callback.answer(tr(locale, "modai_unknown"), show_alert=True)


@router.message(Command("cancel"), StateFilter(ModerationAiStates.waiting_paraphrase_custom_instruction))
async def cmd_cancel_mod_ai(message: Message, state: FSMContext, locale: Optional[str]):
    if locale is None or not is_admin(message, config.ADMIN_IDS):
        return
    await state.clear()
    await message.answer(tr(locale, "modai_prompt_cancelled"))


@router.message(StateFilter(ModerationAiStates.waiting_paraphrase_custom_instruction), F.text)
async def process_mod_ai_custom_instruction(
    message: Message, state: FSMContext, bot: Bot, locale: Optional[str]
):
    if locale is None or not is_admin(message, config.ADMIN_IDS):
        await state.clear()
        return
    instr = (message.text or "").strip()
    if not instr or instr.startswith("/"):
        await message.answer(tr(locale, "modai_need_instruction"))
        return

    data = await state.get_data()
    original_chat_id = data.get("mod_ai_chat_id")
    original_message_id = data.get("mod_ai_message_id")
    message_key = data.get("mod_ai_message_key")
    await state.clear()

    if not isinstance(original_chat_id, int) or not isinstance(original_message_id, int) or not message_key:
        await message.answer(tr(locale, "modai_session_stale"))
        return

    telethon_client: TelegramClient = bot.telethon_client
    if not telethon_client or not telethon_client.is_connected():
        await message.answer(tr(locale, "telethon_off"))
        return

    system_instruction = (
        "You prepare a Telegram channel post. Follow the moderator's instruction strictly. "
        "Keep facts and meaning unless the instruction says otherwise. "
        "Preserve the language of the original post unless the instruction asks for translation. "
        "Reply with only the final post text, no commentary.\n\n"
        f"Moderator instruction:\n{instr}"
    )

    await message.answer(tr(locale, "modai_wait"))
    post_text = await _load_post_plain_text(telethon_client, original_chat_id, original_message_id)
    if not post_text:
        await message.answer(tr(locale, "modai_no_post_text"))
        return
    try:
        result = await ai_rewrite.rewrite_with_system_instruction(post_text, system_instruction)
    except (RuntimeError, ValueError) as e:
        await message.answer(f"⚠️ {html.escape(str(e))}", parse_mode="HTML")
        return
    except Exception as e:
        logger.exception("mod AI custom: %s", e)
        await message.answer(f"⚠️ {html.escape(str(e))}", parse_mode="HTML")
        return

    config.patch_moderation_queue_entry(message_key, pending_ai_text=result)
    await message.answer(
        tr(locale, "modai_result_head") + html.escape(result),
        parse_mode="HTML",
    )
    await message.answer(
        tr(locale, "modai_result_hint"),
        reply_markup=moderation_ai_result_keyboard(original_chat_id, original_message_id, locale),
    )


@router.message(StateFilter(ModerationAiStates.waiting_paraphrase_custom_instruction), ~F.text)
async def process_mod_ai_custom_non_text(message: Message, locale: Optional[str]):
    if locale is None or not is_admin(message, config.ADMIN_IDS):
        return
    await message.answer(tr(locale, "modai_expect_text"))