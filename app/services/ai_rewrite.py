"""
Telegram bot for cross-posting posts between channels with premoderation, routing, and AI text editing.
"""
from __future__ import annotations

import json
import logging
from typing import Any, Optional

import httpx

import settings as config

logger = logging.getLogger(__name__)

DEFAULT_EDIT_SYSTEM_INSTRUCTION = (
    "You are an editor for Telegram channel posts. Paraphrase and improve the user's text "
    "without changing facts or intent; do not invent content. "
    "IMPORTANT: Preserve the original language of the input (Russian, Ukrainian, English, etc.). "
    "Do not translate the post into another language unless the user explicitly asks. "
    "Improve clarity and structure (paragraphs, lists when appropriate). "
    "Adjust emojis only when it fits the meaning; do not overload with emojis. "
    "Reply with only the final post text — no comments, no quotes, no markdown code fences."
)


def system_instruction_for_route(route_id: Optional[str]) -> str:
    """Route-specific prompt or the built-in default."""
    if not route_id:
        return DEFAULT_EDIT_SYSTEM_INSTRUCTION
    route = config.get_routes().get(route_id) or {}
    custom = (route.get("ai_paraphrase_prompt") or "").strip()
    return custom if custom else DEFAULT_EDIT_SYSTEM_INSTRUCTION


def _strip_model_text(raw: str) -> str:
    return (raw or "").strip()


def _api_error_detail(status: int, body: str) -> str:
    try:
        data = json.loads(body) if body else {}
    except json.JSONDecodeError:
        return f"HTTP {status}: {body[:500]}"
    err = data.get("error")
    if isinstance(err, dict):
        msg = err.get("message") or err.get("code") or str(err)
        return f"HTTP {status}: {msg}"
    if isinstance(err, str):
        return f"HTTP {status}: {err}"
    return f"HTTP {status}: {body[:500]}"


async def _chat_completion(messages: list[dict[str, str]]) -> str:
    api_key = (config.AI_API_KEY or "").strip()
    if not api_key:
        raise RuntimeError(
            "AI_API_KEY is missing. Add it to .env and restart the bot."
        )
    url = (config.AI_API_URL or "").strip()
    model = (config.AI_MODEL or "").strip()
    if not url or not model:
        raise RuntimeError("Check AI_API_URL and AI_MODEL in .env.")

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    if config.AI_HTTP_REFERER:
        headers["HTTP-Referer"] = config.AI_HTTP_REFERER.strip()
    if config.AI_APP_TITLE:
        headers["X-Title"] = config.AI_APP_TITLE.strip()

    payload: dict[str, Any] = {
        "model": model,
        "messages": messages,
        "temperature": 0.5,
    }

    timeout = httpx.Timeout(120.0, connect=30.0)
    async with httpx.AsyncClient(timeout=timeout) as client:
        try:
            r = await client.post(url, headers=headers, json=payload)
        except httpx.RequestError as e:
            raise RuntimeError(f"Network error calling AI: {e}") from e

    body = r.text
    if r.status_code >= 400:
        detail = _api_error_detail(r.status_code, body)
        logger.warning("AI API error: %s", detail)
        raise RuntimeError(f"AI API error: {detail}")

    try:
        data = r.json()
    except json.JSONDecodeError as e:
        raise RuntimeError("AI returned a non-JSON body.") from e

    choices = data.get("choices") or []
    if not choices:
        raise RuntimeError("AI returned no choices.")

    msg = (choices[0] or {}).get("message") or {}
    content = msg.get("content")
    if content is None:
        raise RuntimeError("AI returned empty message content.")

    if isinstance(content, list):
        parts = []
        for block in content:
            if isinstance(block, dict) and block.get("type") == "text":
                parts.append(block.get("text") or "")
        text = "".join(parts)
    else:
        text = str(content)

    text = _strip_model_text(text)
    if not text:
        raise RuntimeError("AI returned empty text.")
    return text


async def rewrite_with_system_instruction(user_text: str, system_instruction: str) -> str:
    """Rewrite with an explicit system prompt (route or one-time instruction)."""
    user_text = (user_text or "").strip()
    if not user_text:
        raise ValueError("Empty text to process.")
    system_instruction = (system_instruction or "").strip()
    if not system_instruction:
        raise ValueError("Empty system prompt.")

    sys_with_lang = (
        system_instruction
        + "\n\nIf the instruction does not mention translation, keep the same language as the user's text."
    )
    messages = [
        {"role": "system", "content": sys_with_lang},
        {"role": "user", "content": user_text},
    ]
    return await _chat_completion(messages)


async def rewrite_text(
    user_text: str,
    *,
    mode: str,
    custom_instruction: Optional[str] = None,
) -> str:
    """Modes for /ai command: 'auto' | 'custom'"""
    if mode == "custom":
        instr = (custom_instruction or "").strip()
        if not instr:
            raise ValueError("Empty custom instruction.")
        system_instruction = (
            "Apply the moderator's instruction to the text below. Output only the processed text, "
            "no explanations. Preserve the original language of the text unless the instruction explicitly "
            "requires translation or another language.\n\n"
            f"Instruction:\n{instr}"
        )
    elif mode == "auto":
        system_instruction = DEFAULT_EDIT_SYSTEM_INSTRUCTION
    else:
        raise ValueError(f"Unknown mode: {mode!r}")
    return await rewrite_with_system_instruction(user_text, system_instruction)