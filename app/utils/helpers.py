from telethon import TelegramClient, utils as tg_utils
from telethon.tl.types import PeerChannel, PeerChat, PeerUser, Channel, Chat, User
from telethon.errors import (
    UserNotParticipantError, ChannelPrivateError, ChatAdminRequiredError,
    UsernameNotOccupiedError, UsernameInvalidError,
    FloodWaitError
)

from aiogram.types import Message
from typing import Optional, Tuple
import logging

logger = logging.getLogger(__name__)


async def resolve_entity_details(client: TelegramClient, entity_input: str) -> Optional[Tuple[int, str, str]]:
    resolved_id: Optional[int] = None
    title: str = entity_input
    entity_type_str: str = "unknown"

    try:
        if entity_input.isdigit() or (entity_input.startswith('-') and entity_input[1:].isdigit()):
            try:
                entity_id_int = int(entity_input)
                entity = await client.get_entity(entity_id_int)
                resolved_id = entity.id
                title = getattr(entity, 'title', getattr(entity, 'username', str(resolved_id)))
            except (ValueError, TypeError, AttributeError):
                pass
            except FloodWaitError as e:
                logger.warning("Flood wait when resolving entity by ID '%s': %s", entity_input, e)
                return None
            except Exception as e:
                logger.warning("Error resolving entity by ID '%s': %s", entity_input, e)
                pass

        if resolved_id is None:
            entity = await client.get_entity(entity_input)
            resolved_id = entity.id
            if hasattr(entity, 'title'):
                title = entity.title
            elif hasattr(entity, 'username') and entity.username:
                title = f"@{entity.username}"
            elif hasattr(entity, 'first_name'):
                title = entity.first_name
                if hasattr(entity, 'last_name') and entity.last_name:
                    title += f" {entity.last_name}"
            else:
                title = str(resolved_id)

        if isinstance(entity, Channel):
            entity_type_str = "channel"
        elif isinstance(entity, Chat):
            entity_type_str = "chat"
        elif isinstance(entity, User):
            entity_type_str = "user"

        if isinstance(entity, Channel):
            peer_for_ops = tg_utils.get_peer_id(PeerChannel(entity.id))
        elif isinstance(entity, Chat):
            peer_for_ops = tg_utils.get_peer_id(PeerChat(entity.id))
        else:
            peer_for_ops = int(resolved_id)

        return peer_for_ops, title, entity_type_str


    except (ValueError, UsernameNotOccupiedError, UsernameInvalidError) as e:
        logger.warning("Could not resolve entity '%s': %s", entity_input, e)
        return None
    except FloodWaitError as e:
        logger.warning("Flood wait when resolving entity '%s': %s", entity_input, e)
        return None
    except Exception as e:
        logger.warning("Unexpected error resolving entity '%s': %s", entity_input, e)
        return None


def is_admin(message_or_user_id, admin_ids: list[int]) -> bool:
    user_id = message_or_user_id.from_user.id if isinstance(message_or_user_id, Message) else message_or_user_id
    return user_id in admin_ids