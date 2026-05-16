from typing import Any, Awaitable, Callable, Dict, Optional

from aiogram import BaseMiddleware
from aiogram.types import CallbackQuery, Message, TelegramObject, Update


def _extract_user_id(event: TelegramObject) -> Optional[int]:
    """
    В outer-middleware уровня `update` в handler приходит именно Update, не Message.
    """
    if isinstance(event, Update):
        if event.message and event.message.from_user:
            return event.message.from_user.id
        if event.edited_message and event.edited_message.from_user:
            return event.edited_message.from_user.id
        if event.callback_query and event.callback_query.from_user:
            return event.callback_query.from_user.id
        if event.inline_query and event.inline_query.from_user:
            return event.inline_query.from_user.id
        if event.chosen_inline_result and event.chosen_inline_result.from_user:
            return event.chosen_inline_result.from_user.id
        if event.shipping_query and event.shipping_query.from_user:
            return event.shipping_query.from_user.id
        if event.pre_checkout_query and event.pre_checkout_query.from_user:
            return event.pre_checkout_query.from_user.id
        if event.my_chat_member and event.my_chat_member.from_user:
            return event.my_chat_member.from_user.id
        if event.chat_member and event.chat_member.from_user:
            return event.chat_member.from_user.id
        if event.chat_join_request and event.chat_join_request.from_user:
            return event.chat_join_request.from_user.id
        if event.poll_answer and event.poll_answer.user:
            return event.poll_answer.user.id
        return None
    if isinstance(event, Message) and event.from_user:
        return event.from_user.id
    if isinstance(event, CallbackQuery) and event.from_user:
        return event.from_user.id
    return None


class LocaleMiddleware(BaseMiddleware):
    """Кладёт в data ключи user_id и locale (None, пока пользователь не выбрал язык)."""

    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any],
    ) -> Any:
        uid = _extract_user_id(event)
        data["user_id"] = uid
        if uid is not None:
            from app.i18n import get_locale

            data["locale"] = get_locale(uid)
        else:
            data["locale"] = None
        return await handler(event, data)