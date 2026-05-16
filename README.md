<div align="center">

# easy-post

**Телеграм-бот для кросспостинга** собирает посты из каналов-источников и публикует их в ваши каналы с премодерацией, маршрутизацией и AI-редактированием текста.


[![Python 3.11+](https://img.shields.io/badge/python-3.11+-3776AB?style=flat&logo=python&logoColor=white)](https://www.python.org/)
[![Aiogram 3](https://img.shields.io/badge/aiogram-3-2962FF?style=flat)](https://docs.aiogram.dev/)
[![Telethon](https://img.shields.io/badge/Telethon-1.x-0088CC?style=flat)](https://docs.telethon.dev/)

</div>

---

## Зачем этот проект

**easy-post** связывает **Telethon** (чтение каналов от имени вашего аккаунта) и **Aiogram** (панель администратора и модерация в Telegram). Вы настраиваете **маршруты**: у каждого — свой канал назначения и набор источников. Посты можно отправлять **сразу** или через **премодерацию** с кнопками одобрения/отклонения.

Проект выложен как **open source**: вы разворачиваете его у себя, храните токены и данные локально.

---

## Возможности

| Область | Описание |
|--------|----------|
| **Маршруты** | Несколько тематик: для каждой — целевой канал и список источников. Один источник не может быть на двух маршрутах. |
| **Премодерация** | Новые посты уходят в чат модерации (фото/видео-превью, подпись с названием канала, маршрутом и ID сообщения). |
| **Копирование** | Текст, медиа, альбомы; при одобрении без AI — пересылка «как в оригинале». |
| **AI-текст** | Перефразирование через OpenAI-совместимый API (например **OpenRouter**). Черновик сохраняется до публикации; можно **одобрить с текстом AI** — в канал уходит **новый текст** как подпись/текст, **медиа и альбомы сохраняются**. |
| **Локализация** | Интерфейс: **русский**, **украинский**, **английский (US)**; выбор при первом `/start`. |
| **Промпты** | Свой системный промпт AI на маршрут + режим «своя инструкция» в модерации и команда `/ai` для админов. |

---

## Архитектура (кратко)

```text
Источники (каналы)  →  Telethon listener  →  [Премодерация?]
                                                      │
                                   ┌──────────────────┴──────────────────┐
                                   │                                     │
                                 нет                                    да
                                   │                                     │
                                   ▼                                     ▼
                 Telethon → канал назначения              Aiogram → админ
                                                                         │
                                                                         ▼
                                                                   одобрить
                                                                         │
                                                                         ▼
                                                        Telethon → канал назначения
                                              
```

- **Telethon** — подписка на новые сообщения в отслеживаемых чатах, загрузка медиа, публикация в целевой канал.
- **Aiogram** — команды `/start`, `/admin`, `/ai`, инлайн-кнопки, FSM для ввода данных.

---

## Требуемые API и ключи

Файл **`.env`** (см. пример ниже).

| Переменная | Обязательно | Назначение |
|------------|-------------|------------|
| `BOT_TOKEN` | да | Токен бота от [@BotFather](https://t.me/BotFather) |
| `API_ID`, `API_HASH` | да | С [my.telegram.org](https://my.telegram.org) для Telethon |
| `PHONE_NUMBER` | опционально | Номер для первичного логина Telethon (сессия сохраняется в `data/`) |
| `ADMIN_IDS` | да* | ID администраторов через запятую (доступ к панели и модерации) |
| `AI_API_KEY` | для AI | Ключ OpenAI-совместимого API (например OpenRouter `sk-or-v1-...`) |
| `AI_API_URL` | нет | По умолчанию `https://openrouter.ai/api/v1/chat/completions` |
| `AI_MODEL` | нет | По умолчанию `openai/gpt-4o-mini` |
| `AI_HTTP_REFERER`, `AI_APP_TITLE` | нет | Некоторые провайдеры просят заголовки для статистики |

\*Без `ADMIN_IDS` панель недоступна; для премодерации **обязательно** указать хотя бы одного админа.

---

## Quick Start

```bash
python3.11 -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env        # Fill in your real credentials
python run.py
```

Create your `.env` file based on `.env.example`:

```env
BOT_TOKEN=your_telegram_bot_token_here
API_ID=your_telegram_api_id_here
API_HASH=your_telegram_api_hash_here
ADMIN_IDS=123456789,987654321
AI_API_KEY=your_openai_or_openrouter_api_key_here
```

> **Note:** `ADMIN_IDS` should be your Telegram user ID(s). You can get it via [@userinfobot](https://t.me/userinfobot).

Session files, settings, and logs are stored in the **`data/`** directory.

---

## Зависимости

- **aiogram** — HTTP Bot API, handlers, FSM
- **Telethon** — MTProto, channel reading and sending from user account
- **httpx** — async HTTP client for AI API
- **python-dotenv**, **pydantic** — config and environment

---
