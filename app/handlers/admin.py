import html
from typing import Optional

from aiogram import Bot, F, Router
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from telethon import TelegramClient
from telethon.errors import ChannelPrivateError, InviteHashExpiredError, UserAlreadyParticipantError
from telethon.tl.functions.channels import JoinChannelRequest
from telethon.tl.types import Channel

import settings as config
from app.handlers.common import _send_need_language
from app.i18n import tr
from app.keyboards.inline import (
    back_to_admin_menu_keyboard,
    back_to_route_keyboard,
    confirm_remove_source_keyboard,
    list_sources_keyboard,
    main_admin_keyboard,
    route_detail_keyboard,
    routes_list_keyboard,
)
from app.states.admin_states import AdminStates
from app.utils.helpers import is_admin, resolve_entity_details

router = Router()


def _lc(locale: Optional[str]) -> str:
    return locale or "ru"


async def get_admin_panel_markup(bot_instance: Bot, locale: str):
    return main_admin_keyboard(config.current_settings["premoderation_enabled"], locale)


def _route_open_caption(route_id: str, route: dict, locale: str) -> str:
    name = html.escape(str(route.get("name", route_id)))
    tid = route.get("target_channel_id")
    n_src = len(route.get("source_channels", {}))
    tgt_line = (
        tr(locale, "adm_route_target", tid=tid)
        if tid
        else tr(locale, "adm_route_target_missing")
    )
    ai_raw = (route.get("ai_paraphrase_prompt") or "").strip()
    if ai_raw:
        ai_line = tr(
            locale,
            "adm_ai_prompt_line",
            hint=html.escape(ai_raw[:220] + ("…" if len(ai_raw) > 220 else "")),
        )
    else:
        ai_line = tr(locale, "adm_ai_prompt_line", hint=tr(locale, "adm_ai_prompt_builtin"))
    return tr(
        locale,
        "adm_route_header",
        name=name,
        rid=route_id,
        tgt=tgt_line,
        ai=ai_line,
        n_src=n_src,
    )


@router.callback_query(F.data == "routes_menu")
async def cq_routes_menu(callback: CallbackQuery, state: FSMContext, bot: Bot, locale: Optional[str]):
    lc = _lc(locale)
    if locale is None:
        await _send_need_language(callback.message)
        await callback.answer()
        return
    if not is_admin(callback.from_user.id, config.ADMIN_IDS):
        await callback.answer(tr(lc, "adm_access_denied"), show_alert=True)
        return
    await state.clear()
    routes = config.get_routes()
    await callback.message.edit_text(
        tr(lc, "adm_routes_intro"),
        reply_markup=routes_list_keyboard(routes, lc),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(F.data == "create_route_start")
async def cq_create_route_start(callback: CallbackQuery, state: FSMContext, locale: Optional[str]):
    lc = _lc(locale)
    if locale is None:
        await _send_need_language(callback.message)
        await callback.answer()
        return
    if not is_admin(callback.from_user.id, config.ADMIN_IDS):
        await callback.answer(tr(lc, "adm_access_denied"), show_alert=True)
        return
    await callback.message.edit_text(
        tr(lc, "adm_route_name_prompt"),
        reply_markup=back_to_admin_menu_keyboard(lc),
    )
    await state.set_state(AdminStates.waiting_for_route_name)
    await callback.answer()


@router.message(AdminStates.waiting_for_route_name)
async def process_route_name(message: Message, state: FSMContext, bot: Bot, locale: Optional[str]):
    lc = _lc(locale)
    if locale is None:
        await _send_need_language(message)
        await state.clear()
        return
    if not is_admin(message.from_user.id, config.ADMIN_IDS):
        await message.answer(tr(lc, "adm_access_denied"))
        await state.clear()
        return

    name = (message.text or "").strip()
    admin_mk = await get_admin_panel_markup(bot, lc)
    if not name:
        await message.answer(tr(lc, "adm_empty_name"), reply_markup=admin_mk)
        await state.clear()
        return

    rid = config.new_route_id()
    while rid in config.get_routes():
        rid = config.new_route_id()

    config.get_routes()[rid] = {
        "name": name,
        "target_channel_id": None,
        "source_channels": {},
        "ai_paraphrase_prompt": "",
    }
    config.save_settings()

    if hasattr(bot, "restart_telethon_listener"):
        await bot.restart_telethon_listener()

    await state.clear()
    await message.answer(tr(lc, "adm_route_created", name=name), reply_markup=admin_mk)


@router.callback_query(F.data.startswith("rtopen_"))
async def cq_route_open(callback: CallbackQuery, state: FSMContext, bot: Bot, locale: Optional[str]):
    lc = _lc(locale)
    if locale is None:
        await _send_need_language(callback.message)
        await callback.answer()
        return
    if not is_admin(callback.from_user.id, config.ADMIN_IDS):
        await callback.answer(tr(lc, "adm_access_denied"), show_alert=True)
        return
    await state.clear()
    route_id = callback.data[len("rtopen_") :]
    route = config.get_routes().get(route_id)
    if not route:
        await callback.answer(tr(lc, "adm_route_not_found"), show_alert=True)
        return
    can_del = len(config.get_routes()) > 1
    await callback.message.edit_text(
        _route_open_caption(route_id, route, lc),
        reply_markup=route_detail_keyboard(route_id, route, can_del, lc),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(F.data.startswith("rt_ai_prompt_"))
async def cq_route_ai_prompt_start(callback: CallbackQuery, state: FSMContext, locale: Optional[str]):
    lc = _lc(locale)
    if locale is None:
        await _send_need_language(callback.message)
        await callback.answer()
        return
    if not is_admin(callback.from_user.id, config.ADMIN_IDS):
        await callback.answer(tr(lc, "adm_access_denied"), show_alert=True)
        return
    route_id = callback.data[len("rt_ai_prompt_") :]
    route = config.get_routes().get(route_id)
    if not route:
        await callback.answer(tr(lc, "adm_route_not_found"), show_alert=True)
        return
    await state.update_data(active_route_id=route_id)
    cur = (route.get("ai_paraphrase_prompt") or "").strip()
    if cur:
        cur_hint = f"<pre>{html.escape(cur[:900])}</pre>" + ("…" if len(cur) > 900 else "")
    else:
        cur_hint = tr(lc, "adm_ai_prompt_builtin")
    await callback.message.edit_text(
        tr(lc, "adm_ai_prompt_editor", cur=cur_hint),
        reply_markup=back_to_route_keyboard(route_id, lc),
        parse_mode="HTML",
    )
    await state.set_state(AdminStates.waiting_for_route_ai_prompt)
    await callback.answer()


@router.message(Command("cancel"), StateFilter(AdminStates.waiting_for_route_ai_prompt))
async def cmd_cancel_route_ai_prompt(message: Message, state: FSMContext, bot: Bot, locale: Optional[str]):
    lc = _lc(locale)
    if not is_admin(message.from_user.id, config.ADMIN_IDS):
        return
    data = await state.get_data()
    route_id = data.get("active_route_id")
    await state.clear()
    if route_id and route_id in config.get_routes():
        await message.answer(tr(lc, "adm_cancelled"), reply_markup=back_to_route_keyboard(route_id, lc))
    else:
        await message.answer(tr(lc, "adm_cancelled"), reply_markup=await get_admin_panel_markup(bot, lc))


@router.message(AdminStates.waiting_for_route_ai_prompt)
async def process_route_ai_prompt_input(message: Message, state: FSMContext, bot: Bot, locale: Optional[str]):
    lc = _lc(locale)
    if locale is None:
        await _send_need_language(message)
        await state.clear()
        return
    if not is_admin(message.from_user.id, config.ADMIN_IDS):
        await message.answer(tr(lc, "adm_access_denied"))
        await state.clear()
        return
    data = await state.get_data()
    route_id = data.get("active_route_id")
    admin_panel_markup = await get_admin_panel_markup(bot, lc)
    if not route_id or route_id not in config.get_routes():
        await message.answer(tr(lc, "adm_session_stale"), reply_markup=admin_panel_markup)
        await state.clear()
        return

    raw = (message.text or "").strip()
    route = config.get_routes()[route_id]
    if raw in ("", "-"):
        route["ai_paraphrase_prompt"] = ""
        note = tr(lc, "adm_ai_reset")
    else:
        route["ai_paraphrase_prompt"] = raw
        note = tr(lc, "adm_ai_saved")
    config.save_settings()
    await state.clear()
    await message.answer(f"✅ {note}", reply_markup=back_to_route_keyboard(route_id, lc))


@router.callback_query(F.data.startswith("rtsettgt_"))
async def cq_route_set_target(callback: CallbackQuery, state: FSMContext, locale: Optional[str]):
    lc = _lc(locale)
    if locale is None:
        await _send_need_language(callback.message)
        await callback.answer()
        return
    if not is_admin(callback.from_user.id, config.ADMIN_IDS):
        await callback.answer(tr(lc, "adm_access_denied"), show_alert=True)
        return
    route_id = callback.data[len("rtsettgt_") :]
    if route_id not in config.get_routes():
        await callback.answer(tr(lc, "adm_route_not_found"), show_alert=True)
        return
    await state.update_data(active_route_id=route_id)
    await callback.message.edit_text(
        tr(lc, "adm_target_prompt"),
        reply_markup=back_to_route_keyboard(route_id, lc),
    )
    await state.set_state(AdminStates.waiting_for_target_channel)
    await callback.answer()


@router.callback_query(F.data.startswith("rtaddsrc_"))
async def cq_route_add_source(callback: CallbackQuery, state: FSMContext, locale: Optional[str]):
    lc = _lc(locale)
    if locale is None:
        await _send_need_language(callback.message)
        await callback.answer()
        return
    if not is_admin(callback.from_user.id, config.ADMIN_IDS):
        await callback.answer(tr(lc, "adm_access_denied"), show_alert=True)
        return
    route_id = callback.data[len("rtaddsrc_") :]
    if route_id not in config.get_routes():
        await callback.answer(tr(lc, "adm_route_not_found"), show_alert=True)
        return
    await state.update_data(active_route_id=route_id)
    await callback.message.edit_text(
        tr(lc, "adm_source_prompt"),
        reply_markup=back_to_route_keyboard(route_id, lc),
    )
    await state.set_state(AdminStates.waiting_for_source_channel)
    await callback.answer()


@router.message(AdminStates.waiting_for_source_channel)
async def process_source_channel_input(message: Message, state: FSMContext, bot: Bot, locale: Optional[str]):
    lc = _lc(locale)
    if locale is None:
        await _send_need_language(message)
        await state.clear()
        return
    if not is_admin(message.from_user.id, config.ADMIN_IDS):
        await message.answer(tr(lc, "adm_access_denied"))
        await state.clear()
        return

    data = await state.get_data()
    route_id = data.get("active_route_id")
    admin_panel_markup = await get_admin_panel_markup(bot, lc)

    if not route_id or route_id not in config.get_routes():
        await message.answer(tr(lc, "adm_session_stale"), reply_markup=admin_panel_markup)
        await state.clear()
        return

    channel_input = message.text.strip()
    telethon_client: TelegramClient = bot.telethon_client
    route = config.get_routes()[route_id]

    if not telethon_client or not telethon_client.is_connected():
        await message.answer(tr(lc, "adm_telethon_inactive"), reply_markup=admin_panel_markup)
        await state.clear()
        return

    await message.answer(tr(lc, "adm_checking_channel"))
    entity_details = await resolve_entity_details(telethon_client, channel_input)

    if entity_details:
        resolved_id, title, entity_type = entity_details
        if entity_type not in ["channel", "chat"]:
            await message.answer(
                tr(lc, "adm_not_channel", title=title),
                reply_markup=back_to_route_keyboard(route_id, lc),
            )
            await state.clear()
            return

        resolved_id_str = config.normalize_channel_id(resolved_id)

        if resolved_id_str in route.get("source_channels", {}):
            await message.answer(
                tr(lc, "adm_source_already"),
                reply_markup=back_to_route_keyboard(route_id, lc),
            )
            await state.clear()
            return

        if config.source_exists_in_any_route(resolved_id_str, exclude_route_id=None):
            await message.answer(
                tr(lc, "adm_source_other_route"),
                reply_markup=back_to_route_keyboard(route_id, lc),
            )
            await state.clear()
            return

        subscription_status = ""
        try:
            try:
                participant = await telethon_client.get_permissions(resolved_id, "me")
                is_subscribed = participant is not None
            except Exception:
                is_subscribed = False

            if not is_subscribed and entity_type == "channel":
                try:
                    entity = await telethon_client.get_entity(resolved_id)
                    await telethon_client(JoinChannelRequest(entity))
                    subscription_status = tr(lc, "adm_sub_auto")
                except UserAlreadyParticipantError:
                    subscription_status = tr(lc, "adm_sub_already")
                except ChannelPrivateError:
                    subscription_status = tr(lc, "adm_sub_private")
                except InviteHashExpiredError:
                    subscription_status = tr(lc, "adm_sub_invite_expired")
                except Exception as sub_error:
                    subscription_status = tr(lc, "adm_sub_fail", err=sub_error)
            elif is_subscribed:
                subscription_status = tr(lc, "adm_sub_already")
            elif entity_type == "chat":
                subscription_status = tr(lc, "adm_chat_member")

            await telethon_client.get_entity(resolved_id)

            route.setdefault("source_channels", {})[resolved_id_str] = {
                "input_value": channel_input,
                "title": title,
            }
            config.save_settings()
            await message.answer(
                tr(
                    lc,
                    "adm_source_added",
                    title=title,
                    rname=route.get("name", route_id),
                    extra=subscription_status,
                ),
                reply_markup=back_to_route_keyboard(route_id, lc),
            )
            if hasattr(bot, "restart_telethon_listener"):
                await bot.restart_telethon_listener()
        except Exception as e:
            await message.answer(
                tr(lc, "adm_channel_error", err=e),
                reply_markup=back_to_route_keyboard(route_id, lc),
            )
    else:
        await message.answer(
            tr(lc, "adm_unrecognized", val=channel_input),
            reply_markup=back_to_route_keyboard(route_id, lc),
        )

    await state.clear()


@router.callback_query(F.data.startswith("srcpg_"))
async def cq_list_sources_page(callback: CallbackQuery, state: FSMContext, bot: Bot, locale: Optional[str]):
    lc = _lc(locale)
    if locale is None:
        await _send_need_language(callback.message)
        await callback.answer()
        return
    if not is_admin(callback.from_user.id, config.ADMIN_IDS):
        await callback.answer(tr(lc, "adm_access_denied"), show_alert=True)
        return
    await state.clear()
    rest = callback.data[len("srcpg_") :]
    try:
        route_id, page_str = rest.rsplit("_", 1)
        page = int(page_str)
    except ValueError:
        await callback.answer(tr(lc, "adm_bad_data"), show_alert=True)
        return

    route = config.get_routes().get(route_id)
    if not route:
        await callback.answer(tr(lc, "adm_route_not_found"), show_alert=True)
        return

    sources = route.get("source_channels", {})
    title = tr(lc, "adm_sources_title", name=route.get("name", route_id))
    if not sources:
        await callback.message.edit_text(
            tr(lc, "adm_sources_empty"),
            reply_markup=list_sources_keyboard(route_id, {}, page=0, locale=lc),
        )
    else:
        await callback.message.edit_text(
            title,
            reply_markup=list_sources_keyboard(route_id, sources, page=page, locale=lc),
        )
    await callback.answer()


@router.callback_query(F.data.startswith("srcrm_"))
async def cq_request_remove_source(callback: CallbackQuery, state: FSMContext, locale: Optional[str]):
    lc = _lc(locale)
    if locale is None:
        await _send_need_language(callback.message)
        await callback.answer()
        return
    if not is_admin(callback.from_user.id, config.ADMIN_IDS):
        await callback.answer(tr(lc, "adm_access_denied"), show_alert=True)
        return
    rest = callback.data[len("srcrm_") :]
    try:
        route_id, channel_key = rest.rsplit("_", 1)
    except ValueError:
        await callback.answer(tr(lc, "adm_bad_data"), show_alert=True)
        return

    route = config.get_routes().get(route_id)
    if not route:
        await callback.answer(tr(lc, "adm_route_not_found"), show_alert=True)
        return
    ch_data = route.get("source_channels", {}).get(channel_key)
    if not ch_data:
        await callback.answer(tr(lc, "adm_source_not_found"), show_alert=True)
        return

    display = ch_data.get("title", ch_data.get("input_value", channel_key))
    await callback.message.edit_text(
        tr(lc, "adm_confirm_remove", title=display),
        reply_markup=confirm_remove_source_keyboard(route_id, channel_key, lc),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("srcok_"))
async def cq_confirm_remove_source(callback: CallbackQuery, state: FSMContext, bot: Bot, locale: Optional[str]):
    lc = _lc(locale)
    if locale is None:
        await _send_need_language(callback.message)
        await callback.answer()
        return
    if not is_admin(callback.from_user.id, config.ADMIN_IDS):
        await callback.answer(tr(lc, "adm_access_denied"), show_alert=True)
        return
    rest = callback.data[len("srcok_") :]
    try:
        route_id, channel_key = rest.rsplit("_", 1)
    except ValueError:
        await callback.answer(tr(lc, "adm_bad_data"), show_alert=True)
        return

    route = config.get_routes().get(route_id)
    if not route:
        await callback.answer(tr(lc, "adm_route_not_found"), show_alert=True)
        return

    sources = route.setdefault("source_channels", {})
    if channel_key in sources:
        sources.pop(channel_key)
        config.save_settings()
        if hasattr(bot, "restart_telethon_listener"):
            await bot.restart_telethon_listener()

    sources = route.get("source_channels", {})
    body = tr(lc, "adm_sources_list") if sources else tr(lc, "adm_sources_none")
    await callback.message.edit_text(
        body,
        reply_markup=list_sources_keyboard(route_id, sources, page=0, locale=lc),
    )
    await callback.answer(tr(lc, "adm_removed"))


@router.callback_query(F.data.startswith("rtdel_"))
async def cq_delete_route(callback: CallbackQuery, state: FSMContext, bot: Bot, locale: Optional[str]):
    lc = _lc(locale)
    if locale is None:
        await _send_need_language(callback.message)
        await callback.answer()
        return
    if not is_admin(callback.from_user.id, config.ADMIN_IDS):
        await callback.answer(tr(lc, "adm_access_denied"), show_alert=True)
        return
    route_id = callback.data[len("rtdel_") :]
    routes = config.get_routes()
    if route_id not in routes:
        await callback.answer(tr(lc, "adm_route_not_found"), show_alert=True)
        return
    if len(routes) <= 1:
        await callback.answer(tr(lc, "adm_cannot_delete_last"), show_alert=True)
        return
    if routes[route_id].get("source_channels"):
        await callback.answer(tr(lc, "adm_delete_sources_first"), show_alert=True)
        return

    routes.pop(route_id)
    config.save_settings()
    if hasattr(bot, "restart_telethon_listener"):
        await bot.restart_telethon_listener()

    await state.clear()
    await callback.message.edit_text(
        tr(lc, "adm_routes_intro"),
        reply_markup=routes_list_keyboard(routes, lc),
        parse_mode="HTML",
    )
    await callback.answer(tr(lc, "adm_route_deleted"))


@router.message(AdminStates.waiting_for_target_channel)
async def process_target_channel_input(message: Message, state: FSMContext, bot: Bot, locale: Optional[str]):
    lc = _lc(locale)
    if locale is None:
        await _send_need_language(message)
        await state.clear()
        return
    if not is_admin(message.from_user.id, config.ADMIN_IDS):
        await message.answer(tr(lc, "adm_access_denied"))
        await state.clear()
        return

    data = await state.get_data()
    route_id = data.get("active_route_id")
    admin_panel_markup = await get_admin_panel_markup(bot, lc)

    if not route_id or route_id not in config.get_routes():
        await message.answer(tr(lc, "adm_session_stale"), reply_markup=admin_panel_markup)
        await state.clear()
        return

    channel_input = message.text.strip()
    telethon_client: TelegramClient = bot.telethon_client
    route = config.get_routes()[route_id]

    if not telethon_client or not telethon_client.is_connected():
        await message.answer(tr(lc, "adm_telethon_inactive"), reply_markup=back_to_route_keyboard(route_id, lc))
        await state.clear()
        return

    await message.answer(tr(lc, "adm_checking_target"))
    entity_details = await resolve_entity_details(telethon_client, channel_input)

    if entity_details:
        resolved_id, title, entity_type = entity_details
        if entity_type not in ["channel", "chat"]:
            await message.answer(
                tr(lc, "adm_not_channel", title=title),
                reply_markup=back_to_route_keyboard(route_id, lc),
            )
            await state.clear()
            return

        try:
            entity = await telethon_client.get_entity(resolved_id)
            if not (isinstance(entity, Channel) or (hasattr(entity, "megagroup") and entity.megagroup)):
                if not (hasattr(entity, "broadcast") and entity.broadcast):
                    await message.answer(
                        tr(lc, "adm_target_not_suitable", title=title),
                        reply_markup=back_to_route_keyboard(route_id, lc),
                    )
                    await state.clear()
                    return

            route["target_channel_id"] = resolved_id
            config.save_settings()
            await message.answer(
                tr(lc, "adm_target_set", rname=route.get("name", route_id), title=title, tid=resolved_id),
                reply_markup=back_to_route_keyboard(route_id, lc),
            )
        except Exception as e:
            await message.answer(
                tr(lc, "adm_target_error", err=e),
                reply_markup=back_to_route_keyboard(route_id, lc),
            )
    else:
        await message.answer(
            tr(lc, "adm_unrecognized", val=channel_input),
            reply_markup=back_to_route_keyboard(route_id, lc),
        )

    await state.clear()


@router.callback_query(F.data == "toggle_premoderation")
async def cq_toggle_premoderation(callback: CallbackQuery, state: FSMContext, bot: Bot, locale: Optional[str]):
    lc = _lc(locale)
    if locale is None:
        await _send_need_language(callback.message)
        await callback.answer()
        return
    if not is_admin(callback.from_user.id, config.ADMIN_IDS):
        await callback.answer(tr(lc, "adm_access_denied"), show_alert=True)
        return

    config.current_settings["premoderation_enabled"] = not config.current_settings["premoderation_enabled"]
    config.save_settings()

    admin_panel_markup = await get_admin_panel_markup(bot, lc)
    on = config.current_settings["premoderation_enabled"]
    status_word = tr(lc, "premod_on") if on else tr(lc, "premod_off")
    await callback.message.edit_text(
        tr(lc, "adm_premod_toggled", status=status_word),
        reply_markup=admin_panel_markup,
    )

    alert_message = None
    if on:
        if not config.ADMIN_IDS:
            alert_message = tr(lc, "adm_premod_warn_no_admins")
        elif not config.current_settings.get("moderation_chat_id"):
            first_admin_id = config.ADMIN_IDS[0]
            config.current_settings["moderation_chat_id"] = first_admin_id
            config.save_settings()
            alert_message = tr(lc, "adm_premod_first_admin", aid=first_admin_id)

    if alert_message:
        await callback.answer(alert_message, show_alert=True)
    else:
        await callback.answer(tr(lc, "adm_premod_toggled", status=status_word))