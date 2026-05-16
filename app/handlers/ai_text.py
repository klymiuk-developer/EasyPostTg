import html
import logging
from typing import Optional

from aiogram import Bot, F, Router
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

import settings as config
from app.i18n import tr
from app.keyboards.inline import ai_text_mode_keyboard, main_admin_keyboard
from app.services import ai_rewrite
from app.states.ai_text_states import AiTextStates
from app.utils.helpers import is_admin

logger = logging.getLogger(__name__)

router = Router()

TG_TEXT_CHUNK = 4000


def _admin_markup(locale: str):
    return main_admin_keyboard(config.current_settings["premoderation_enabled"], locale)


async def _send_long_text(message: Message, text: str) -> None:
    safe = html.escape(text)
    if len(safe) <= TG_TEXT_CHUNK:
        await message.answer(safe, parse_mode="HTML")
        return
    for i in range(0, len(safe), TG_TEXT_CHUNK):
        await message.answer(safe[i : i + TG_TEXT_CHUNK], parse_mode="HTML")


@router.message(Command("ai"), StateFilter(None))
@router.message(Command("ai_edit"), StateFilter(None))
async def cmd_ai_start(
    message: Message,
    state: FSMContext,
    bot: Bot,
    locale: Optional[str],
    user_id: Optional[int],
):
    if locale is None:
        from app.handlers.common import _send_need_language

        await _send_need_language(message)
        return
    if not is_admin(message, config.ADMIN_IDS):
        await message.answer(tr(locale, "cmd_admins_only"))
        return
    if not config.AI_API_KEY or not config.AI_API_KEY.strip():
        await message.answer(tr(locale, "ai_need_api_key"), parse_mode="HTML")
        return
    await state.clear()
    await message.answer(
        tr(locale, "ai_intro"),
        reply_markup=ai_text_mode_keyboard(locale),
        parse_mode="HTML",
    )


@router.callback_query(F.data == "ai_text_start")
async def cq_ai_text_start(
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
        await callback.answer(tr(locale, "cq_access_denied"), show_alert=True)
        return
    if not config.AI_API_KEY or not config.AI_API_KEY.strip():
        await callback.answer(tr(locale, "ai_no_key_alert"), show_alert=True)
        return
    await state.clear()
    try:
        await callback.message.edit_text(
            tr(locale, "ai_intro"),
            reply_markup=ai_text_mode_keyboard(locale),
            parse_mode="HTML",
        )
    except Exception:
        await callback.message.answer(
            tr(locale, "ai_intro"),
            reply_markup=ai_text_mode_keyboard(locale),
            parse_mode="HTML",
        )
    await callback.answer()


@router.callback_query(F.data == "ai_mode_auto")
async def cq_ai_mode_auto(callback: CallbackQuery, state: FSMContext, locale: Optional[str]):
    if locale is None:
        await callback.answer()
        return
    if not is_admin(callback.from_user.id, config.ADMIN_IDS):
        await callback.answer(tr(locale, "cq_access_denied"), show_alert=True)
        return
    await state.set_state(AiTextStates.waiting_for_text)
    await state.update_data(mode="auto", custom_instruction=None)
    try:
        await callback.message.edit_text(tr(locale, "ai_auto_prompt"), parse_mode="HTML")
    except Exception:
        await callback.message.answer(tr(locale, "ai_auto_prompt"), parse_mode="HTML")
    await callback.answer()


@router.callback_query(F.data == "ai_mode_custom")
async def cq_ai_mode_custom(callback: CallbackQuery, state: FSMContext, locale: Optional[str]):
    if locale is None:
        await callback.answer()
        return
    if not is_admin(callback.from_user.id, config.ADMIN_IDS):
        await callback.answer(tr(locale, "cq_access_denied"), show_alert=True)
        return
    await state.set_state(AiTextStates.waiting_custom_instruction)
    await state.update_data(mode="custom")
    try:
        await callback.message.edit_text(tr(locale, "ai_custom_prompt"), parse_mode="HTML")
    except Exception:
        await callback.message.answer(tr(locale, "ai_custom_prompt"), parse_mode="HTML")
    await callback.answer()


@router.callback_query(F.data == "ai_text_cancel")
async def cq_ai_text_cancel(callback: CallbackQuery, state: FSMContext, bot: Bot, locale: Optional[str]):
    if locale is None:
        await callback.answer()
        return
    if not is_admin(callback.from_user.id, config.ADMIN_IDS):
        await callback.answer(tr(locale, "cq_access_denied"), show_alert=True)
        return
    await state.clear()
    try:
        await callback.message.edit_text(tr(locale, "ai_cancelled"), reply_markup=_admin_markup(locale))
    except Exception:
        await callback.message.answer(tr(locale, "ai_cancelled"), reply_markup=_admin_markup(locale))
    await callback.answer()


@router.message(Command("cancel"), StateFilter(AiTextStates))
async def cmd_cancel_ai(message: Message, state: FSMContext, bot: Bot, locale: Optional[str]):
    if locale is None or not is_admin(message, config.ADMIN_IDS):
        return
    await state.clear()
    await message.answer(tr(locale, "ai_flow_cancelled"), reply_markup=_admin_markup(locale))


@router.message(StateFilter(AiTextStates.waiting_custom_instruction), F.text)
async def process_custom_instruction(message: Message, state: FSMContext, locale: Optional[str]):
    if locale is None or not is_admin(message, config.ADMIN_IDS):
        await state.clear()
        return
    raw = message.text or ""
    if raw.strip().startswith("/"):
        await message.answer(tr(locale, "ai_expect_instruction"))
        return
    instr = raw.strip()
    if not instr:
        await message.answer(tr(locale, "ai_empty_instruction"))
        return
    await state.update_data(custom_instruction=instr)
    await state.set_state(AiTextStates.waiting_for_text)
    await message.answer(tr(locale, "ai_instruction_ok"), parse_mode="HTML")


@router.message(StateFilter(AiTextStates.waiting_for_text), F.text)
async def process_text_for_ai(message: Message, state: FSMContext, bot: Bot, locale: Optional[str]):
    if locale is None or not is_admin(message, config.ADMIN_IDS):
        await state.clear()
        return
    raw = message.text or ""
    if raw.strip().startswith("/"):
        await message.answer(tr(locale, "ai_expect_body"))
        return
    data = await state.get_data()
    mode = data.get("mode") or "auto"
    custom_instruction = data.get("custom_instruction")

    await message.answer(tr(locale, "ai_processing"))
    try:
        result = await ai_rewrite.rewrite_text(
            raw,
            mode=mode,
            custom_instruction=custom_instruction,
        )
    except ValueError as e:
        await message.answer(f"⚠️ {html.escape(str(e))}", parse_mode="HTML")
        return
    except RuntimeError as e:
        await message.answer(f"⚠️ {html.escape(str(e))}", parse_mode="HTML")
        logger.warning("AI RuntimeError: %s", e)
        return
    except Exception as e:
        logger.exception("AI unexpected error: %s", e)
        await message.answer(f"⚠️ {html.escape(str(e))}", parse_mode="HTML")
        return
    finally:
        await state.clear()

    await message.answer(tr(locale, "ai_result"), parse_mode="HTML")
    await _send_long_text(message, result)
    await message.answer(tr(locale, "ai_done"), reply_markup=_admin_markup(locale))


@router.message(StateFilter(AiTextStates.waiting_custom_instruction), ~F.text)
async def waiting_instruction_non_text(message: Message, locale: Optional[str]):
    if locale is None or not is_admin(message, config.ADMIN_IDS):
        return
    await message.answer(tr(locale, "ai_need_text_instruction"))


@router.message(StateFilter(AiTextStates.waiting_for_text), ~F.text)
async def waiting_text_non_text(message: Message, locale: Optional[str]):
    if locale is None or not is_admin(message, config.ADMIN_IDS):
        return
    await message.answer(tr(locale, "ai_need_text_body"))