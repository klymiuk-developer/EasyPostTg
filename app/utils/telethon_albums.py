# telethon_albums.py

from __future__ import annotations

import logging
from typing import List, Optional

from telethon import TelegramClient
from telethon.tl.custom.message import Message as TelethonMessage

logger = logging.getLogger(__name__)


async def fetch_album_messages(
    client: TelegramClient,
    peer,
    anchor: TelethonMessage,
    *,
    window: int = 120,
    limit: int = 300,
) -> List[TelethonMessage]:
    gid: Optional[int] = getattr(anchor, "grouped_id", None)

    if not gid:
        return [anchor]

    mid = anchor.id
    lo = max(1, mid - window)
    hi = mid + window

    messages: List[TelethonMessage] = []

    try:
        async for msg in client.iter_messages(
            peer,
            min_id=lo,
            max_id=hi,
            limit=limit,
        ):
            messages.append(msg)

    except Exception as e:
        logger.warning(
            "fetch_album_messages: iter_messages failed: %s",
            e,
        )
        return [anchor]

    if not messages:
        return [anchor]

    album = [
        m for m in messages
        if getattr(m, "grouped_id", None) == gid
    ]

    if not album:
        return [anchor]

    return sorted(album, key=lambda m: m.id)