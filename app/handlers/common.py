from typing import Optional

from aiogram import Bot, F, Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

import settings as config
from app.i18n import get_locale, routes_summary_tr, set_locale, tr
from app.keyboards.inline import language_pick_keyboard, main_admin_keyboard
from app.utils.helpers import is_admin

router = Router()


def _admin_markup(locale: str):
    return main_admin_keyboard(config.current_settings["premoderation_enabled"], locale)


async def _send_need_language(message: Message) -> None:
    await message.answer(
        "Выберите язык / Оберіть мову / Choose language:",
        reply_markup=language_pick_keyboard(),
    )


@router.callback_query(F.data.startswith("set_lang:"))
async def cq_set_language(callback: CallbackQuery, locale: Optional[str], user_id: Optional[int]):
    uid = user_id if user_id is not None else (callback.from_user.id if callback.from_user else None)
    if not callback.from_user or uid is None:
        await callback.answer()
        return
    code = (callback.data or "").split(":", 1)[-1].strip()
    if code not in ("ru", "uk", "en"):
        await callback.answer("Invalid", show_alert=True)
        return
    set_locale(uid, code)
    await callback.answer(tr(code, "language_saved"))
    summary = routes_summary_tr(code)
    try:
        await callback.message.edit_text(tr(code, "language_saved"), reply_markup=None)
    except Exception:
        pass
    if is_admin(callback.from_user.id, config.ADMIN_IDS):
        await callback.message.answer(
            tr(code, "start_admin", summary=summary),
            reply_markup=_admin_markup(code),
            parse_mode="HTML",
        )
    else:
        await callback.message.answer(tr(code, "start_guest"))
    extra = tr(code, "cmd_language")
    await callback.message.answer(extra)


@router.callback_query(F.data == "change_language")
async def cq_change_language(callback: CallbackQuery, locale: Optional[str], user_id: Optional[int]):
    if not is_admin(callback.from_user.id, config.ADMIN_IDS):
        if locale:
            await callback.answer(tr(locale, "cq_access_denied"), show_alert=True)
        else:
            await callback.answer("Access denied", show_alert=True)
        return
    await callback.message.answer(
        "Русский / Українська / English (US):",
        reply_markup=language_pick_keyboard(),
    )
    await callback.answer()


@router.message(Command("language"))
async def cmd_language(message: Message, locale: Optional[str], user_id: Optional[int]):
    await message.answer(
        "Русский / Українська / English (US):",
        reply_markup=language_pick_keyboard(),
    )


@router.message(CommandStart())
async def cmd_start(
    message: Message,
    state: FSMContext,
    bot: Bot,
    locale: Optional[str],
    user_id: Optional[int],
):
    await state.clear()
    uid = user_id if user_id is not None else (message.from_user.id if message.from_user else None)
    if uid is None:
        return
    loc = locale if locale is not None else get_locale(uid)
    if loc is None:
        await message.answer(
            "Выберите язык / Оберіть мову / Choose language:",
            reply_markup=language_pick_keyboard(),
        )
        return
    if not is_admin(message, config.ADMIN_IDS):
        await message.answer(tr(loc, "start_guest"))
        return
    summary = routes_summary_tr(loc)
    await message.answer(
        tr(loc, "start_admin", summary=summary),
        reply_markup=_admin_markup(loc),
        parse_mode="HTML",
    )


@router.message(Command("admin"))
async def cmd_admin_panel(
    message: Message,
    state: FSMContext,
    bot: Bot,
    locale: Optional[str],
    user_id: Optional[int],
):
    await state.clear()
    uid = user_id if user_id is not None else (message.from_user.id if message.from_user else None)
    if uid is None:
        return
    loc = locale if locale is not None else get_locale(uid)
    if loc is None:
        await _send_need_language(message)
        return
    if not is_admin(message, config.ADMIN_IDS):
        await message.answer(tr(loc, "admin_access_denied"))
        return
    summary = routes_summary_tr(loc)
    await message.answer(
        tr(loc, "admin_panel_header", summary=summary),
        reply_markup=_admin_markup(loc),
        parse_mode="HTML",
    )


@router.callback_query(F.data == "admin_panel")
async def cq_admin_panel(
    callback: CallbackQuery,
    state: FSMContext,
    bot: Bot,
    locale: Optional[str],
    user_id: Optional[int],
):
    await state.clear()
    if not is_admin(callback.from_user.id, config.ADMIN_IDS):
        loc_hint = locale if locale is not None else (
            get_locale(callback.from_user.id) if callback.from_user else None
        )
        if loc_hint:
            await callback.answer(tr(loc_hint, "cq_access_denied"), show_alert=True)
        else:
            await callback.answer("Access denied", show_alert=True)
        return
    uid = user_id if user_id is not None else (callback.from_user.id if callback.from_user else None)
    loc = locale if locale is not None else (get_locale(uid) if uid is not None else None)
    if loc is None:
        await callback.message.answer(
            "Выберите язык / Оберіть мову / Choose language:",
            reply_markup=language_pick_keyboard(),
        )
        await callback.answer()
        return
    summary = routes_summary_tr(loc)
    try:
        await callback.message.edit_text(
            tr(loc, "admin_panel_header", summary=summary),
            reply_markup=_admin_markup(loc),
            parse_mode="HTML",
        )
    except Exception as e:
        logger.warning("Error editing message for admin_panel: %s", e)
        await callback.message.answer(
            tr(loc, "admin_panel_header", summary=summary),
            reply_markup=_admin_markup(loc),
            parse_mode="HTML",
        )
    await callback.answer()


@router.message(Command("help"))
async def cmd_help(message: Message, locale: Optional[str], user_id: Optional[int]):
    uid = user_id if user_id is not None else (message.from_user.id if message.from_user else None)
    loc = locale if locale is not None else (get_locale(uid) if uid is not None else None)
    if loc is None:
        await _send_need_language(message)
        return
    await message.answer(tr(loc, "help_full"))