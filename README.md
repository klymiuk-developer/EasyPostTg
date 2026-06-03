<div align="center">

# easy-post

**Телеграм-бот для кроспостингу** збирає пости з каналів-джерел і публікує їх у ваші канали з премодерацією, маршрутизацією та AI-редагуванням тексту.

[![Python 3.11+](https://img.shields.io/badge/python-3.11+-3776AB?style=flat\&logo=python\&logoColor=white)](https://www.python.org/)
[![Aiogram 3](https://img.shields.io/badge/aiogram-3-2962FF?style=flat)](https://docs.aiogram.dev/)
[![Telethon](https://img.shields.io/badge/Telethon-1.x-0088CC?style=flat)](https://docs.telethon.dev/)

</div>

---

## Навіщо цей проєкт

**easy-post** поєднує **Telethon** (читання каналів від імені вашого акаунта) та **Aiogram** (панель адміністратора і модерація в Telegram). Ви налаштовуєте **маршрути**: кожен має свій канал призначення та набір джерел. Пости можна надсилати **одразу** або через **премодерацію** з кнопками схвалення/відхилення.

Проєкт опублікований як **open source**: ви розгортаєте його у себе та зберігаєте токени й дані локально.

---

## Можливості

| Область          | Опис                                                                                                                                                                                                                                 |
| ---------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| **Маршрути**     | Кілька тематик: для кожної — цільовий канал і список джерел. Одне джерело не може бути на двох маршрутах.                                                                                                                            |
| **Премодерація** | Нові пости надходять до чату модерації (фото/відео-прев'ю, підпис із назвою каналу, маршрутом та ID повідомлення).                                                                                                                   |
| **Копіювання**   | Текст, медіа, альбоми; після схвалення без AI — пересилання «як в оригіналі».                                                                                                                                                        |
| **AI-текст**     | Перефразування через OpenAI-сумісний API (наприклад **OpenRouter**). Чернетка зберігається до публікації; можна **схвалити з AI-текстом** — у канал надсилається **новий текст** як підпис/текст, **медіа та альбоми зберігаються**. |
| **Локалізація**  | Інтерфейс: **російська**, **українська**, **англійська (US)**; вибір під час першого `/start`.                                                                                                                                       |
| **Промпти**      | Власний системний AI-промпт для маршруту + режим «власна інструкція» в модерації та команда `/ai` для адміністраторів.                                                                                                               |

---

## Архітектура (коротко)

```text
Джерела (канали)  →  Telethon listener  →  [Премодерація?]
                                                      │
                                   ┌──────────────────┴──────────────────┐
                                   │                                     │
                                  ні                                    так
                                   │                                     │
                                   ▼                                     ▼
                 Telethon → канал призначення           Aiogram → адміністратор
                                                                         │
                                                                         ▼
                                                                     схвалити
                                                                         │
                                                                         ▼
                                                       Telethon → канал призначення
```

* **Telethon** — підписка на нові повідомлення у відстежуваних чатах, завантаження медіа, публікація в цільовий канал.
* **Aiogram** — команди `/start`, `/admin`, `/ai`, інлайн-кнопки, FSM для введення даних.

---

## Необхідні API та ключі

Файл **`.env`** (див. приклад нижче).

| Змінна                            | Обов'язково | Призначення                                                        |
| --------------------------------- | ----------- | ------------------------------------------------------------------ |
| `BOT_TOKEN`                       | так         | Токен бота від [@BotFather](https://t.me/BotFather)                |
| `API_ID`, `API_HASH`              | так         | З [my.telegram.org](https://my.telegram.org) для Telethon          |
| `PHONE_NUMBER`                    | опціонально | Номер для первинного входу Telethon (сесія зберігається в `data/`) |
| `ADMIN_IDS`                       | так*        | ID адміністраторів через кому (доступ до панелі та модерації)      |
| `AI_API_KEY`                      | для AI      | Ключ OpenAI-сумісного API (наприклад OpenRouter `sk-or-v1-...`)    |
| `AI_API_URL`                      | ні          | За замовчуванням `https://openrouter.ai/api/v1/chat/completions`   |
| `AI_MODEL`                        | ні          | За замовчуванням `openai/gpt-4o-mini`                              |
| `AI_HTTP_REFERER`, `AI_APP_TITLE` | ні          | Деякі провайдери запитують заголовки для статистики                |

*Без `ADMIN_IDS` панель недоступна; для премодерації **обов'язково** потрібно вказати хоча б одного адміністратора.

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

## Залежності

* **aiogram** — HTTP Bot API, handlers, FSM
* **Telethon** — MTProto, channel reading and sending from user account
* **httpx** — async HTTP client for AI API
* **python-dotenv**, **pydantic** — config and environment

---
