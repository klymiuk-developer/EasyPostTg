from typing import Any, Callable, Dict

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from app.i18n import tr


def _t(locale: str) -> Callable[..., str]:
    return lambda key, **kw: tr(locale, key, **kw)


def language_pick_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="Русский", callback_data="set_lang:ru")
    builder.button(text="🇺🇦 Українська", callback_data="set_lang:uk")
    builder.button(text="🇺🇸 English (US)", callback_data="set_lang:en")
    builder.adjust(1)
    return builder.as_markup()


def main_admin_keyboard(premoderation_enabled: bool, locale: str) -> InlineKeyboardMarkup:
    t = _t(locale)
    builder = InlineKeyboardBuilder()
    builder.button(text=f"🗺️ {t('kb_routes')}", callback_data="routes_menu")
    builder.button(text=f"➕ {t('kb_create_route')}", callback_data="create_route_start")
    status = t("premod_on") if premoderation_enabled else t("premod_off")
    builder.button(
        text=f"📝 {t('kb_premod', status=status)}",
        callback_data="toggle_premoderation",
    )
    builder.button(text=f"✨ {t('kb_ai_menu')}", callback_data="ai_text_start")
    builder.button(text=f"🌐 {t('kb_language')}", callback_data="change_language")
    builder.adjust(1, 1)
    return builder.as_markup()


def ai_text_mode_keyboard(locale: str) -> InlineKeyboardMarkup:
    t = _t(locale)
    builder = InlineKeyboardBuilder()
    builder.button(text=f"🤖 {t('kb_ai_auto')}", callback_data="ai_mode_auto")
    builder.button(text=f"✏️ {t('kb_ai_custom')}", callback_data="ai_mode_custom")
    builder.row(InlineKeyboardButton(text=f"❌ {t('kb_cancel')}", callback_data="ai_text_cancel"))
    builder.adjust(1)
    return builder.as_markup()


def routes_list_keyboard(routes: Dict[str, Dict[str, Any]], locale: str) -> InlineKeyboardMarkup:
    t = _t(locale)
    builder = InlineKeyboardBuilder()
    for rid, data in routes.items():
        name = data.get("name", rid)
        n_src = len(data.get("source_channels", {}))
        mark = "✅" if data.get("target_channel_id") else "❌"
        builder.button(text=f"{name} ({n_src}) {mark}", callback_data=f"rtopen_{rid}")
    builder.row(InlineKeyboardButton(text=f"⬅️ {t('kb_back_admin')}", callback_data="admin_panel"))
    builder.adjust(1)
    return builder.as_markup()


def route_detail_keyboard(route_id: str, route: Dict[str, Any], can_delete_route: bool, locale: str) -> InlineKeyboardMarkup:
    t = _t(locale)
    builder = InlineKeyboardBuilder()
    builder.button(text=f"🎯 {t('kb_route_target')}", callback_data=f"rtsettgt_{route_id}")
    builder.button(text=f"➕ {t('kb_route_add_source')}", callback_data=f"rtaddsrc_{route_id}")
    builder.button(text=f"🤖 {t('kb_route_ai_prompt')}", callback_data=f"rt_ai_prompt_{route_id}")
    builder.button(text=f"📋 {t('kb_route_sources')}", callback_data=f"srcpg_{route_id}_0")
    if can_delete_route:
        builder.button(text=f"🗑️ {t('kb_route_delete')}", callback_data=f"rtdel_{route_id}")
    builder.row(InlineKeyboardButton(text=f"⬅️ {t('kb_back_routes')}", callback_data="routes_menu"))
    builder.adjust(1)
    return builder.as_markup()


def confirm_remove_source_keyboard(route_id: str, channel_key: str, locale: str) -> InlineKeyboardMarkup:
    t = _t(locale)
    builder = InlineKeyboardBuilder()
    builder.button(text=f"✅ {t('kb_confirm_yes')}", callback_data=f"srcok_{route_id}_{channel_key}")
    builder.button(text=f"❌ {t('kb_confirm_no')}", callback_data=f"srcpg_{route_id}_0")
    return builder.as_markup()


def moderation_keyboard(original_message_id: int, original_chat_id: int, locale: str) -> InlineKeyboardMarkup:
    t = _t(locale)
    builder = InlineKeyboardBuilder()
    builder.button(text=f"✅ {t('kb_approve')}", callback_data=f"mod_approve:{original_chat_id}:{original_message_id}")
    builder.button(text=f"❌ {t('kb_reject')}", callback_data=f"mod_reject:{original_chat_id}:{original_message_id}")
    builder.button(text=f"🤖 {t('kb_rewrite_ai')}", callback_data=f"mai_s:{original_chat_id}:{original_message_id}")
    builder.adjust(2, 1)
    return builder.as_markup()


def moderation_ai_submenu_keyboard(original_chat_id: int, original_message_id: int, locale: str) -> InlineKeyboardMarkup:
    t = _t(locale)
    builder = InlineKeyboardBuilder()
    builder.button(text=f"📋 {t('kb_ai_route_prompt')}", callback_data=f"mai_r:{original_chat_id}:{original_message_id}")
    builder.button(text=f"✏️ {t('kb_ai_custom_prompt')}", callback_data=f"mai_u:{original_chat_id}:{original_message_id}")
    builder.button(text=f"⬅️ {t('kb_back_moderation')}", callback_data=f"mai_b:{original_chat_id}:{original_message_id}")
    builder.adjust(1)
    return builder.as_markup()


def moderation_ai_result_keyboard(original_chat_id: int, original_message_id: int, locale: str) -> InlineKeyboardMarkup:
    t = _t(locale)
    builder = InlineKeyboardBuilder()
    builder.button(
        text=f"✅ {t('kb_approve_with_ai')}",
        callback_data=f"mod_approve:{original_chat_id}:{original_message_id}",
    )
    builder.button(text=f"🔄 {t('kb_ai_again')}", callback_data=f"mai_s:{original_chat_id}:{original_message_id}")
    builder.button(text=f"❌ {t('kb_ai_reset_draft')}", callback_data=f"mai_z:{original_chat_id}:{original_message_id}")
    builder.adjust(1)
    return builder.as_markup()


def back_to_admin_menu_keyboard(locale: str) -> InlineKeyboardMarkup:
    t = _t(locale)
    builder = InlineKeyboardBuilder()
    builder.button(text=f"⬅️ {t('kb_back_admin')}", callback_data="admin_panel")
    return builder.as_markup()


def back_to_route_keyboard(route_id: str, locale: str) -> InlineKeyboardMarkup:
    t = _t(locale)
    builder = InlineKeyboardBuilder()
    builder.button(text=f"⬅️ {t('kb_back_route')}", callback_data=f"rtopen_{route_id}")
    builder.button(text=t("kb_back_admin"), callback_data="admin_panel")
    builder.adjust(1)
    return builder.as_markup()


def list_sources_keyboard(
    route_id: str,
    source_channels_data: Dict[str, Dict[str, str]],
    page: int = 0,
    page_size: int = 5,
    locale: str = "en",
) -> InlineKeyboardMarkup:
    t = _t(locale)
    builder = InlineKeyboardBuilder()

    channel_items = list(source_channels_data.items())
    start_index = page * page_size
    end_index = start_index + page_size

    for channel_id_str, data in channel_items[start_index:end_index]:
        display_name = data.get("title", data.get("input_value", f"ID: {channel_id_str}"))
        input_val = data.get("input_value", f"ID: {channel_id_str}")

        text = f"🗑️ {display_name}"
        if display_name != input_val and input_val != f"ID: {channel_id_str}":
            text += f" ({input_val})"

        builder.button(text=text, callback_data=f"srcrm_{route_id}_{channel_id_str}")

    total_pages = (len(channel_items) + page_size - 1) // page_size if channel_items else 1

    nav_buttons = []
    if page > 0:
        nav_buttons.append(
            InlineKeyboardButton(text=f"⬅️ {t('kb_prev')}", callback_data=f"srcpg_{route_id}_{page - 1}")
        )
    if page < total_pages - 1:
        nav_buttons.append(
            InlineKeyboardButton(text=f"➡️ {t('kb_next')}", callback_data=f"srcpg_{route_id}_{page + 1}")
        )

    if nav_buttons:
        builder.row(*nav_buttons)

    builder.row(InlineKeyboardButton(text=f"⬅️ {t('kb_back_route')}", callback_data=f"rtopen_{route_id}"))
    builder.adjust(1)
    return builder.as_markup()