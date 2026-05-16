from __future__ import annotations

LOCALES = frozenset({"ru", "uk", "en"})
FALLBACK = "en"

STRINGS: dict[str, dict[str, str]] = {
    "ru": {
        "choose_language": "Выберите язык интерфейса бота:",
        "language_saved": "Язык сохранён.",
        "cmd_language": "Сменить язык: /language",
        "start_guest": (
            "Привет! Этот бот для администрирования копирования постов между каналами. "
            "Если вы администратор, откройте /admin."
        ),
        "start_admin": (
            "Добро пожаловать в панель администратора.\n"

            "Раздел «Маршруты»: у каждого целевого канала свои источники.\n"
            "<i>{summary}</i>"
        ),
        "admin_access_denied": "Доступ запрещён. Команда только для администраторов.",
        "admin_panel_header": "Панель администратора:\n<i>{summary}</i>",
        "cq_access_denied": "Доступ запрещён.",
        "routes_summary": "{n} маршр., целей {wt}/{n}, источников: {ts}",
        "help_full": (
            "Бот копирует сообщения из каналов-источников в ваши каналы.\n\n"
            "Команды:\n"
            "/start — начало\n"
            "/admin — панель администратора\n"
            "/help — справка\n"
            "/ai — правка текста через AI (нужен ключ в .env)\n"
            "/language — сменить язык\n\n"
            "Маршруты: для каждой тематики задайте канал назначения и источники. "
            "Один источник нельзя привязать к двум маршрутам!\n"
            "Предмодерация — посты идут на модерацию администратору."
        ),
        "kb_routes": "Маршруты",
        "kb_create_route": "Создать маршрут",
        "kb_premod": "Предмодерация: {status}",
        "premod_on": "вкл.",
        "premod_off": "выкл.",
        "kb_ai_menu": "Правка текста (AI)",
        "kb_language": "Язык / Language",
        "ai_need_api_key": (
            "Для работы AI нужен ключ API.\n"
            "В <code>.env</code> задайте <code>AI_API_KEY</code>, при необходимости "
            "<code>AI_API_URL</code> и <code>AI_MODEL</code>, затем перезапустите бота."
        ),
        "ai_no_key_alert": "Нет AI_API_KEY в .env",
        "ai_intro": (
            "<b>Правка текста через AI</b>\n\n"
            "Выберите режим:\n"
            "• <b>Авто</b> — аккуратное улучшение и перефразирование.\n"
            "• <b>Своя инструкция</b> — вы описываете, как обработать текст."
        ),
        "kb_ai_auto": "Режим: авто",
        "kb_ai_custom": "Режим: своя инструкция",
        "kb_cancel": "Отмена",
        "ai_auto_prompt": (
            "Режим: <b>авто</b>.\n\n"
            "Пришлите текст одним или несколькими сообщениями. "
            "Для отмены: /cancel"
        ),
        "ai_custom_prompt": (
            "Режим: <b>своя инструкция</b>.\n\n"
            "Одним сообщением опишите, <b>как</b> обработать текст.\n"
            "/cancel — отмена."
        ),
        "ai_cancelled": "Отменено.",
        "ai_flow_cancelled": "Сценарий AI отменён.",
        "ai_expect_instruction": "Сейчас нужна инструкция текстом. Отмена: /cancel.",
        "ai_empty_instruction": "Инструкция не может быть пустой. Повторите попытку или /cancel.",
        "ai_instruction_ok": "Инструкция принята. Пришлите <b>текст для обработки</b>.\n/cancel — отмена.",
        "ai_expect_body": "Сейчас нужен текст для обработки. Отмена: /cancel.",
        "ai_processing": "Обрабатываю…",
        "ai_result": "<b>Результат:</b>",
        "ai_done": "Готово.",
        "ai_need_text_instruction": "Нужно текстовое сообщение с инструкцией. /cancel — отмена.",
        "ai_need_text_body": "Нужно текстовое сообщение с текстом. /cancel — отмена.",
        "cmd_admins_only": "Команда только для администраторов.",
        "kb_approve": "Одобрить",
        "kb_approve_with_ai": "С текстом AI",
        "kb_reject": "Отклонить",
        "kb_rewrite_ai": "Переписать (AI)",
        "kb_ai_route_prompt": "Промпт маршрута",
        "kb_ai_custom_prompt": "Своя инструкция",
        "kb_back_moderation": "К модерации",
        "kb_ai_again": "Переписать ещё раз",
        "kb_ai_reset_draft": "Сбросить черновик AI",
        "modai_no_text": "В этом посте нет текста для обработки.",
        "modai_wait": "Запрос к AI…",
        "modai_admins_only": "Только для администраторов.",
        "bad_button_data": "Неверные данные кнопки.",
        "post_not_in_queue": "Пост уже опубликован или отклонен!",
        "telethon_off": "Клиент Telethon не подключён.",
        "modai_draft_cleared": "Черновик AI сброшен.",
        "modai_unknown": "Неизвестное действие.",
        "modai_prompt_cancelled": "Ввод инструкции для AI отменён.",
        "modai_need_instruction": "Нужна инструкция текстом. Повторите или /cancel.",
        "modai_session_stale": "Сессия устарела. Откройте модерацию снова.",
        "modai_custom_intro": (
            "<b>Своя инструкция</b>\n\n"
            "В <b>следующем сообщении</b> опишите, как переработать текст поста.\n"
            "/cancel — отменить."
        ),
        "modai_no_post_text": "В посте нет текста для обработки.",
        "modai_result_head": "<b>Вариант AI (черновик к «Одобрить»):</b>\n\n",
        "modai_result_hint": "Кнопка «С текстом AI» или «Одобрить» на карточке — публикация с черновиком AI и медиа.",
        "modai_truncated": "\n\n<i>Ответ обрезан из‑за лимита Telegram; при «Одобрить» уйдёт полный сохранённый текст.</i>",
        "modai_expect_text": "Нужно текстовое сообщение с инструкцией. /cancel — отмена.",
        "mod_only_admins": "Только для администраторов.",
        "mod_telethon_inactive": "Клиент Telethon не активен.",
        "mod_bad_callback": "Ошибка в данных кнопки.",
        "mod_no_target": "Для этого источника не задан канал назначения.",
        "mod_no_target_hint": "\n\nЗадайте канал назначения: /admin → Маршруты.",
        "mod_original_missing": "Оригинальное сообщение не найдено.",
        "mod_approved_ai": "Одобрено и отправлено (текст AI).",
        "mod_approved_sent": "Одобрено и отправлено.",
        "mod_reject_done": "Отклонено.",
        "mod_status_approved_sent": "\n\nОдобрено и отправлено.",
        "mod_status_rejected": "\n\nОтклонено.",
        "mod_publish_ai_error": "\n\nОшибка публикации с текстом AI: {err}",
        "mod_approve_error": "Ошибка: {err}",
        "mod_reject_error": "Ошибка при отклонении: {err}",
        "modcap_new_post": "Новый пост из: <b>{title}</b>\n",
        "modcap_album_notice": "📸 Альбом ({count} фото/видео) из: <b>{title}</b>\n",
        "modcap_route": "Маршрут: <b>{name}</b>\n",
        "modcap_msg_id": "ID сообщения: <code>{mid}</code>\n\n",
        "modcap_no_preview_media": "\n\n[Медиа без предпросмотра]",
        "modcap_media_unsupported": "\n\n[Медиа без предпросмотра этого типа]",
        "modcap_preview_fail": "\n\nНе удалось загрузить предпросмотр медиа.",
        "adm_routes_intro": "Выберите маршрут. У каждого — свой канал назначения и источники.",
        "adm_route_name_prompt": "Введите название нового маршрута:",
        "adm_access_denied": "Доступ запрещён.",
        "adm_route_not_found": "Маршрут не найден.",
        "adm_empty_name": "Название не может быть пустым.",
        "adm_route_created": "Маршрут «{name}» создан. Задайте канал назначения и источники.",
        "adm_route_target": "Канал назначения: <code>{tid}</code>",
        "adm_route_target_missing": "Канал назначения: <b>не задан</b>",
        "adm_ai_prompt_line": "Промпт AI: {hint}",
        "adm_ai_prompt_builtin": "<i>встроенный по умолчанию</i>",
        "adm_route_header": "Маршрут: <b>{name}</b> <code>({rid})</code>\n{tgt}\n{ai}\nИсточников: {n_src}",
        "adm_ai_prompt_editor": (
            "<b>Промпт AI для маршрута</b>\n\n"
            "Этот текст — <b>системная инструкция</b> для AI, когда в модерации выбран «Промпт маршрута».\n\n"
            "<b>Сейчас:</b>\n{cur}\n\n"
            "Отправьте новый промпт одним сообщением.\n"
            "Пустое сообщение или «<code>-</code>» — сброс на встроенный.\n"
            "/cancel — без изменений."
        ),
        "adm_cancelled": "Отменено.",
        "adm_session_stale": "Сессия устарела. Откройте маршрут снова.",
        "adm_ai_saved": "Промпт AI для маршрута сохранён.",
        "adm_ai_reset": "Промпт AI сброшен на встроенный.",
        "adm_target_prompt": "Введите ссылку, @username или ID канала/чата назначения:",
        "adm_source_prompt": "Введите ссылку, @username или ID канала-источника:",
        "adm_checking_channel": "Проверяю канал…",
        "adm_checking_target": "Проверяю канал/чат…",
        "adm_telethon_inactive": "Клиент Telethon не активен. Попробуйте позже или перезапустите бота.",
        "adm_not_channel": "Сущность «{title}» не является каналом или чатом.",
        "adm_source_already": "Этот источник уже в этом маршруте.",
        "adm_source_other_route": "Этот канал уже в другом маршруте. Один источник — один маршрут.",
        "adm_source_added": "Источник «{title}» добавлен в маршрут «{rname}».{extra}",
        "adm_sub_auto": "\nАвтоматически подписались на канал.",
        "adm_sub_already": "\nУже подписаны на канал.",
        "adm_sub_private": "\nПриватный канал — подпишитесь вручную.",
        "adm_sub_invite_expired": "\nСсылка-приглашение устарела.",
        "adm_sub_fail": "\nНе удалось подписаться: {err}",
        "adm_chat_member": "\nЧат/группа — убедитесь, что аккаунт Telethon участник.",
        "adm_channel_error": "Не удалось получить доступ: {err}",
        "adm_unrecognized": "Не удалось распознать «{val}».",
        "adm_sources_title": "Источники маршрута «{name}» (нажмите для удаления):",
        "adm_sources_empty": "Источников пока нет. Добавьте через «Добавить источник».",
        "adm_sources_list": "Источники (нажмите для удаления):",
        "adm_sources_none": "Источников нет.",
        "adm_confirm_remove": "Удалить источник «{title}»?",
        "adm_removed": "Удалено.",
        "adm_bad_data": "Неверные данные.",
        "adm_source_not_found": "Источник не найден.",
        "adm_cannot_delete_last": "Нельзя удалить единственный маршрут.",
        "adm_delete_sources_first": "Сначала удалите все источники.",
        "adm_route_deleted": "Маршрут удалён.",
        "adm_target_not_suitable": "«{title}» не подходит как канал назначения.",
        "adm_target_set": "Для маршрута «{rname}» канал назначения: «{title}» (ID: {tid}).",
        "adm_target_error": "Ошибка проверки канала: {err}",
        "adm_premod_toggled": "Предмодерация: {status}.",
        "adm_premod_warn_no_admins": "Предмодерация включена, но ADMIN_IDS не заданы!",
        "adm_premod_first_admin": "Посты на модерацию будут отправляться администратору {aid}.",
        "kb_back_admin": "В админ-меню",
        "kb_back_routes": "К списку маршрутов",
        "kb_back_route": "К маршруту",
        "kb_route_target": "Канал назначения",
        "kb_route_add_source": "Добавить источник",
        "kb_route_ai_prompt": "Промпт AI",
        "kb_route_sources": "Источники",
        "kb_route_delete": "Удалить маршрут",
        "kb_confirm_yes": "Да, удалить",
        "kb_confirm_no": "Отмена",
        "kb_prev": "Назад",
        "kb_next": "Вперёд",
        "mod_moderation_no_text": "[Сообщение модерации без текста]",
        "mod_invalid_moderation": "Неверные данные модерации.",
    },
    "uk": {
        "choose_language": "Оберіть мову інтерфейсу бота:",
        "language_saved": "Мову збережено.",
        "cmd_language": "Змінити мову: /language",
        "start_guest": (
            "Вітаю! Цей бот для адміністрування копіювання постів між каналами. "
            "Якщо ви адміністратор, відкрийте /admin."
        ),
        "start_admin": (
            "Ласкаво просимо до панелі адміністратора.\n"
            "Розділ «Маршрути»: у кожного маршруту свій канал призначення та джерела.\n"
            "<i>{summary}</i>"
        ),
        "admin_access_denied": "Доступ заборонено. Команда лише для адміністраторів.",
        "admin_panel_header": "Панель адміністратора:\n<i>{summary}</i>",
        "cq_access_denied": "Доступ заборонено.",
        "routes_summary": "{n} маршр., цілей {wt}/{n}, джерел: {ts}",
        "help_full": (
            "Бот копіює повідомлення з каналів-джерел до ваших каналів призначення.\n\n"
            "Команди:\n"
            "/start — початок\n"
            "/admin — панель адміністратора\n"
            "/help — довідка\n"
            "/ai — правка тексту через AI (потрібен ключ у .env)\n"
            "/language — змінити мову\n\n"
            "Маршрути: для кожної тематики задайте канал призначення та джерела. "
            "Одне джерело не можна прив'язати до двох маршрутів.\n"
            "Премодерація — спочатку пости на погодження адміністратору."
        ),
        "kb_routes": "Маршрути",
        "kb_create_route": "Створити маршрут",
        "kb_premod": "Премодерація: {status}",
        "premod_on": "увімк.",
        "premod_off": "вимк.",
        "kb_ai_menu": "Правка тексту (AI)",
        "kb_language": "Мова / Language",
        "ai_need_api_key": (
            "Для роботи AI потрібен API-ключ.\n"
            "У <code>.env</code> вкажіть <code>AI_API_KEY</code>, за потреби "
            "<code>AI_API_URL</code> та <code>AI_MODEL</code>, потім перезапустіть бота."
        ),
        "ai_no_key_alert": "Немає AI_API_KEY у .env",
        "ai_intro": (
            "<b>Правка тексту через AI</b>\n\n"
            "Оберіть режим:\n"
            "• <b>Авто</b> — акуратне покращення та перефразування.\n"
            "• <b>Своя інструкція</b> — ви описуєте, як обробити текст."
        ),
        "kb_ai_auto": "Режим: авто",
        "kb_ai_custom": "Режим: своя інструкція",
        "kb_cancel": "Скасувати",
        "ai_auto_prompt": (
            "Режим: <b>авто</b>.\n\n"
            "Надішліть текст одним або кількома повідомленнями. "
            "Скасування: /cancel"
        ),
        "ai_custom_prompt": (
            "Режим: <b>своя інструкція</b>.\n\n"
            "Одним повідомленням опишіть, <b>як</b> обробити текст.\n"
            "/cancel — скасувати."
        ),
        "ai_cancelled": "Скасовано.",
        "ai_flow_cancelled": "Сценарій AI скасовано.",
        "ai_expect_instruction": "Зараз потрібна інструкція текстом. Скасування: /cancel.",
        "ai_empty_instruction": "Інструкція не може бути порожньою. Повторіть або /cancel.",
        "ai_instruction_ok": "Інструкцію прийнято. Надішліть <b>текст для обробки</b>.\n/cancel — скасувати.",
        "ai_expect_body": "Зараз потрібен текст для обробки. Скасування: /cancel.",
        "ai_processing": "Обробляю…",
        "ai_result": "<b>Результат:</b>",
        "ai_done": "Готово.",
        "ai_need_text_instruction": "Потрібне текстове повідомлення з інструкцією. /cancel — скасувати.",
        "ai_need_text_body": "Потрібне текстове повідомлення з текстом. /cancel — скасувати.",
        "cmd_admins_only": "Команда лише для адміністраторів.",
        "kb_approve": "Схвалити",
        "kb_approve_with_ai": "З текстом AI",
        "kb_reject": "Відхилити",
        "kb_rewrite_ai": "Переписати (AI)",
        "kb_ai_route_prompt": "Промпт маршруту",
        "kb_ai_custom_prompt": "Своя інструкція",
        "kb_back_moderation": "До модерації",
        "kb_ai_again": "Переписати ще",
        "kb_ai_reset_draft": "Скинути чернетку AI",
        "modai_no_text": "У цьому пості немає тексту для обробки.",
        "modai_wait": "Запит до AI…",
        "modai_admins_only": "Лише для адміністраторів.",
        "bad_button_data": "Некоректні дані кнопки.",
        "post_not_in_queue": "Поста вже немає в черзі модерації.",
        "telethon_off": "Клієнт Telethon не підключено.",
        "modai_draft_cleared": "Чернетку AI скинуто.",
        "modai_unknown": "Невідома дія.",
        "modai_prompt_cancelled": "Введення інструкції для AI скасовано.",
        "modai_need_instruction": "Потрібна непорожня інструкція текстом (не команда). Повторіть або /cancel.",
        "modai_session_stale": "Сесія застаріла. Відкрийте модерацію знову.",
        "modai_custom_intro": (
            "<b>Своя інструкція</b>\n\n"
            "У <b>наступному повідомленні</b> опишіть, як переробити текст поста.\n"
            "/cancel — скасувати введення."
        ),
        "modai_no_post_text": "У пості немає тексту для обробки.",
        "modai_result_head": "<b>Варіант AI (чернетка до «Схвалити»):</b>\n\n",
        "modai_result_hint": "Кнопка «З текстом AI» або «Схвалити» на картці — публікація з чернеткою AI та медіа.",
        "modai_truncated": "\n\n<i>Відповідь обрізано через ліміт Telegram; під «Схвалити» піде повний збережений текст.</i>",
        "modai_expect_text": "Потрібне текстове повідомлення з інструкцією. /cancel — скасувати.",
        "mod_only_admins": "Лише для адміністраторів.",
        "mod_telethon_inactive": "Клієнт Telethon неактивний.",
        "mod_bad_callback": "Помилка в даних кнопки.",
        "mod_no_target": "Для цього джерела не задано канал призначення.",
        "mod_no_target_hint": "\n\nЗадайте канал призначення: /admin → Маршрути.",
        "mod_original_missing": "Оригінальне повідомлення не знайдено.",
        "mod_approved_ai": "Схвалено та надіслано (текст AI).",
        "mod_approved_sent": "Схвалено та надіслано.",
        "mod_reject_done": "Відхилено.",
        "mod_status_approved_sent": "\n\nСхвалено та надіслано.",
        "mod_status_rejected": "\n\nВідхилено.",
        "mod_publish_ai_error": "\n\nПомилка публікації з текстом AI: {err}",
        "mod_approve_error": "Помилка: {err}",
        "mod_reject_error": "Помилка при відхиленні: {err}",
        "modcap_new_post": "Новий пост з: <b>{title}</b>\n",
        "modcap_album_notice": "📸 Альбом ({count} фото/відео) з: <b>{title}</b>\n",
        "modcap_route": "Маршрут: <b>{name}</b>\n",
        "modcap_msg_id": "ID повідомлення: <code>{mid}</code>\n\n",
        "modcap_no_preview_media": "\n\n[Медіа без попереднього перегляду]",
        "modcap_media_unsupported": "\n\n[Медіа без попереднього перегляду цього типу]",
        "modcap_preview_fail": "\n\nНе вдалося завантажити попередній перегляд медіа.",
        "adm_routes_intro": "Оберіть маршрут. У кожного — свій канал призначення та джерела.",
        "adm_route_name_prompt": "Введіть назву нового маршруту:",
        "adm_access_denied": "Доступ заборонено.",
        "adm_route_not_found": "Маршрут не знайдено.",
        "adm_empty_name": "Назва не може бути порожньою.",
        "adm_route_created": "Маршрут «{name}» створено. Задайте канал призначення та джерела.",
        "adm_route_target": "Канал призначення: <code>{tid}</code>",
        "adm_route_target_missing": "Канал призначення: <b>не задано</b>",
        "adm_ai_prompt_line": "Промпт AI: {hint}",
        "adm_ai_prompt_builtin": "<i>вбудований за замовчуванням</i>",
        "adm_route_header": "Маршрут: <b>{name}</b> <code>({rid})</code>\n{tgt}\n{ai}\nДжерел: {n_src}",
        "adm_ai_prompt_editor": (
            "<b>Промпт AI для маршруту</b>\n\n"
            "Цей текст — <b>системна інструкція</b> для AI, коли в модерації обрано «Промпт маршруту».\n\n"
            "<b>Зараз:</b>\n{cur}\n\n"
            "Надішліть новий промпт одним повідомленням.\n"
            "Порожнє повідомлення або «<code>-</code>» — скидання на вбудований.\n"
            "/cancel — без змін."
        ),
        "adm_cancelled": "Скасовано.",
        "adm_session_stale": "Сесія застаріла. Відкрийте маршрут знову.",
        "adm_ai_saved": "Промпт AI для маршруту збережено.",
        "adm_ai_reset": "Промпт AI скинуто на вбудований.",
        "adm_target_prompt": "Введіть посилання, @username або ID каналу/чату призначення:",
        "adm_source_prompt": "Введіть посилання, @username або ID каналу-джерела:",
        "adm_checking_channel": "Перевіряю канал…",
        "adm_checking_target": "Перевіряю канал/чат…",
        "adm_telethon_inactive": "Клієнт Telethon неактивний. Спробуйте пізніше або перезапустіть бота.",
        "adm_not_channel": "Сутність «{title}» не є каналом або чатом.",
        "adm_source_already": "Це джерело вже в цьому маршруті.",
        "adm_source_other_route": "Цей канал уже в іншому маршруті. Одне джерело — один маршрут.",
        "adm_source_added": "Джерело «{title}» додано до маршруту «{rname}».{extra}",
        "adm_sub_auto": "\nАвтоматично підписалися на канал.",
        "adm_sub_already": "\nУже підписані на канал.",
        "adm_sub_private": "\nПриватний канал — підпишіться вручну.",
        "adm_sub_invite_expired": "\nПосилання-запрошення застаріло.",
        "adm_sub_fail": "\nНе вдалося підписатися: {err}",
        "adm_chat_member": "\nЧат/група — переконайтеся, що акаунт Telethon є учасником.",
        "adm_channel_error": "Не вдалося отримати доступ: {err}",
        "adm_unrecognized": "Не вдалося розпізнати «{val}».",
        "adm_sources_title": "Джерела маршруту «{name}» (натисніть для видалення):",
        "adm_sources_empty": "Джерел ще немає. Додайте через «Додати джерело».",
        "adm_sources_list": "Джерела (натисніть для видалення):",
        "adm_sources_none": "Джерел немає.",
        "adm_confirm_remove": "Видалити джерело «{title}»?",
        "adm_removed": "Видалено.",
        "adm_bad_data": "Некоректні дані.",
        "adm_source_not_found": "Джерело не знайдено.",
        "adm_cannot_delete_last": "Неможливо видалити єдиний маршрут.",
        "adm_delete_sources_first": "Спочатку видаліть усі джерела.",
        "adm_route_deleted": "Маршрут видалено.",
        "adm_target_not_suitable": "«{title}» не підходить як канал призначення.",
        "adm_target_set": "Для маршруту «{rname}» канал призначення: «{title}» (ID: {tid}).",
        "adm_target_error": "Помилка перевірки каналу: {err}",
        "adm_premod_toggled": "Премодерація: {status}.",
        "adm_premod_warn_no_admins": "Премодерація увімкнена, але ADMIN_IDS не задані!",
        "adm_premod_first_admin": "Пости на модерацію надсилатимуться адміністратору {aid}.",
        "kb_back_admin": "До адмін-меню",
        "kb_back_routes": "До списку маршрутів",
        "kb_back_route": "До маршруту",
        "kb_route_target": "Канал призначення",
        "kb_route_add_source": "Додати джерело",
        "kb_route_ai_prompt": "Промпт AI",
        "kb_route_sources": "Джерела",
        "kb_route_delete": "Видалити маршрут",
        "kb_confirm_yes": "Так, видалити",
        "kb_confirm_no": "Скасувати",
        "kb_prev": "Назад",
        "kb_next": "Далі",
        "mod_moderation_no_text": "[Повідомлення модерації без тексту]",
        "mod_invalid_moderation": "Некоректні дані модерації.",
    },
    "en": {
        "choose_language": "Choose the bot interface language:",
        "language_saved": "Language saved.",
        "cmd_language": "Change language: /language",
        "start_guest": (
            "Hi! This bot helps admins copy posts between Telegram channels. "
            "If you are an admin, open /admin."
        ),
        "start_admin": (
            "Welcome to the admin panel.\n"
            "Routes: each route has its own destination channel and sources.\n"
            "<i>{summary}</i>"
        ),
        "admin_access_denied": "Access denied. Admins only.",
        "admin_panel_header": "Admin panel:\n<i>{summary}</i>",
        "cq_access_denied": "Access denied.",
        "routes_summary": "{n} routes, targets {wt}/{n}, sources: {ts}",
        "help_full": (
            "The bot copies messages from source channels to your destination channels.\n\n"
            "Commands:\n"
            "/start — home\n"
            "/admin — admin panel\n"
            "/help — this help\n"
            "/ai — edit text with AI (needs API key in .env)\n"
            "/language — change language\n\n"
            "Routes: set a destination and sources per topic. "
            "One source cannot belong to two routes.\n"
            "Premoderation sends posts for admin approval first."
        ),
        "kb_routes": "Routes",
        "kb_create_route": "Create route",
        "kb_premod": "Premoderation: {status}",
        "premod_on": "on",
        "premod_off": "off",
        "kb_ai_menu": "Edit text (AI)",
        "kb_language": "Language",
        "ai_need_api_key": (
            "AI needs an API key.\n"
            "Set <code>AI_API_KEY</code> in <code>.env</code>, and optionally "
            "<code>AI_API_URL</code> and <code>AI_MODEL</code>, then restart the bot."
        ),
        "ai_no_key_alert": "Missing AI_API_KEY in .env",
        "ai_intro": (
            "<b>Edit text with AI</b>\n\n"
            "Pick a mode:\n"
            "• <b>Auto</b> — light rewrite and cleanup.\n"
            "• <b>Custom instruction</b> — you describe how to edit the text."
        ),
        "kb_ai_auto": "Mode: auto",
        "kb_ai_custom": "Mode: custom",
        "kb_cancel": "Cancel",
        "ai_auto_prompt": (
            "Mode: <b>auto</b>.\n\n"
            "Send the text in one or more messages. "
            "Cancel: /cancel"
        ),
        "ai_custom_prompt": (
            "Mode: <b>custom instruction</b>.\n\n"
            "In one message, describe <b>how</b> to process the text.\n"
            "/cancel — abort."
        ),
        "ai_cancelled": "Cancelled.",
        "ai_flow_cancelled": "AI flow cancelled.",
        "ai_expect_instruction": "Please send the instruction as text. Cancel: /cancel.",
        "ai_empty_instruction": "Instruction cannot be empty. Try again or /cancel.",
        "ai_instruction_ok": "Instruction saved. Send the <b>text to process</b>.\n/cancel — abort.",
        "ai_expect_body": "Please send the text to process. Cancel: /cancel.",
        "ai_processing": "Working…",
        "ai_result": "<b>Result:</b>",
        "ai_done": "Done.",
        "ai_need_text_instruction": "Send a text instruction. /cancel — abort.",
        "ai_need_text_body": "Send text to process. /cancel — abort.",
        "cmd_admins_only": "Admins only.",
        "kb_approve": "Approve",
        "kb_approve_with_ai": "With AI text",
        "kb_reject": "Reject",
        "kb_rewrite_ai": "Rewrite (AI)",
        "kb_ai_route_prompt": "Route prompt",
        "kb_ai_custom_prompt": "Custom instruction",
        "kb_back_moderation": "Back to moderation",
        "kb_ai_again": "Rewrite again",
        "kb_ai_reset_draft": "Clear AI draft",
        "modai_no_text": "This post has no text to process.",
        "modai_wait": "Calling AI…",
        "modai_admins_only": "Admins only.",
        "bad_button_data": "Invalid button data.",
        "post_not_in_queue": "This post is no longer in the moderation queue.",
        "telethon_off": "Telethon client is not connected.",
        "modai_draft_cleared": "AI draft cleared.",
        "modai_unknown": "Unknown action.",
        "modai_prompt_cancelled": "Custom AI instruction cancelled.",
        "modai_need_instruction": "Send a non-empty text instruction (not a command). Or /cancel.",
        "modai_session_stale": "Session expired. Open moderation again.",
        "modai_custom_intro": (
            "<b>Custom instruction</b>\n\n"
            "In your <b>next message</b>, describe how to rewrite the post.\n"
            "/cancel — abort."
        ),
        "modai_no_post_text": "The post has no text to process.",
        "modai_result_head": "<b>AI version (draft for Approve):</b>\n\n",
        "modai_result_hint": "Use «With AI text» or «Approve» on the card to publish the AI draft with media.",
        "modai_truncated": "\n\n<i>Reply truncated for Telegram; Approve still sends the full saved draft.</i>",
        "modai_expect_text": "Send a text instruction. /cancel — abort.",
        "mod_only_admins": "Admins only.",
        "mod_telethon_inactive": "Telethon client is inactive.",
        "mod_bad_callback": "Invalid callback data.",
        "mod_no_target": "No destination channel is set for this source.",
        "mod_no_target_hint": "\n\nSet a destination: /admin → Routes.",
        "mod_original_missing": "Original message not found.",
        "mod_approved_ai": "Approved and published (AI text).",
        "mod_approved_sent": "Approved and published.",
        "mod_reject_done": "Rejected.",
        "mod_status_approved_sent": "\n\nApproved and published.",
        "mod_status_rejected": "\n\nRejected.",
        "mod_publish_ai_error": "\n\nPublish error with AI text: {err}",
        "mod_approve_error": "Error: {err}",
        "mod_reject_error": "Reject error: {err}",
        "modcap_new_post": "New post from: <b>{title}</b>\n",
        "modcap_album_notice": "📸 Album ({count} photos/videos) from: <b>{title}</b>\n",
        "modcap_route": "Route: <b>{name}</b>\n",
        "modcap_msg_id": "Message ID: <code>{mid}</code>\n\n",
        "modcap_no_preview_media": "\n\n[Media without preview]",
        "modcap_media_unsupported": "\n\n[Media type without preview]",
        "modcap_preview_fail": "\n\nCould not load media preview.",
        "adm_routes_intro": "Pick a route. Each has its own destination and sources.",
        "adm_route_name_prompt": "Enter a name for the new route:",
        "adm_access_denied": "Access denied.",
        "adm_route_not_found": "Route not found.",
        "adm_empty_name": "Name cannot be empty.",
        "adm_route_created": "Route “{name}” created. Set destination and sources.",
        "adm_route_target": "Destination channel: <code>{tid}</code>",
        "adm_route_target_missing": "Destination channel: <b>not set</b>",
        "adm_ai_prompt_line": "AI prompt: {hint}",
        "adm_ai_prompt_builtin": "<i>default built-in</i>",
        "adm_route_header": "Route: <b>{name}</b> <code>({rid})</code>\n{tgt}\n{ai}\nSources: {n_src}",
        "adm_ai_prompt_editor": (
            "<b>AI prompt for this route</b>\n\n"
            "This text is the <b>system instruction</b> for AI when you pick “Route prompt” in moderation.\n\n"
            "<b>Current:</b>\n{cur}\n\n"
            "Send a new prompt in one message.\n"
            "Empty message or “<code>-</code>” resets to the built-in default.\n"
            "/cancel — leave unchanged."
        ),
        "adm_cancelled": "Cancelled.",
        "adm_session_stale": "Session expired. Open the route again.",
        "adm_ai_saved": "Route AI prompt saved.",
        "adm_ai_reset": "Route AI prompt reset to built-in default.",
        "adm_target_prompt": "Send link, @username, or ID of the destination channel/chat:",
        "adm_source_prompt": "Send link, @username, or ID of the source channel:",
        "adm_checking_channel": "Checking channel…",
        "adm_checking_target": "Checking channel/chat…",
        "adm_telethon_inactive": "Telethon client inactive. Retry later or restart the bot.",
        "adm_not_channel": "“{title}” is not a channel or chat.",
        "adm_source_already": "This source is already in this route.",
        "adm_source_other_route": "This channel is already used in another route. One source — one route.",
        "adm_source_added": "Source “{title}” added to route “{rname}”.{extra}",
        "adm_sub_auto": "\nSubscribed to the channel automatically.",
        "adm_sub_already": "\nAlready subscribed to the channel.",
        "adm_sub_private": "\nPrivate channel — subscribe manually.",
        "adm_sub_invite_expired": "\nInvite link expired.",
        "adm_sub_fail": "\nCould not subscribe: {err}",
        "adm_chat_member": "\nFor chats/groups, ensure the Telethon account is a member.",
        "adm_channel_error": "Could not access channel/chat: {err}",
        "adm_unrecognized": "Could not parse “{val}”.",
        "adm_sources_title": "Sources for route “{name}” (tap to remove):",
        "adm_sources_empty": "No sources yet. Add via “Add source”.",
        "adm_sources_list": "Sources (tap to remove):",
        "adm_sources_none": "No sources.",
        "adm_confirm_remove": "Remove source “{title}”?",
        "adm_removed": "Removed.",
        "adm_bad_data": "Invalid data.",
        "adm_source_not_found": "Source not found.",
        "adm_cannot_delete_last": "Cannot delete the only route.",
        "adm_delete_sources_first": "Remove all sources first.",
        "adm_route_deleted": "Route deleted.",
        "adm_target_not_suitable": "“{title}” is not suitable as a destination channel.",
        "adm_target_set": "Route “{rname}” destination: “{title}” (ID: {tid}).",
        "adm_target_error": "Channel check error: {err}",
        "adm_premod_toggled": "Premoderation: {status}.",
        "adm_premod_warn_no_admins": "Premoderation is on but ADMIN_IDS is empty!",
        "adm_premod_first_admin": "Moderation posts will go to admin {aid}.",
        "kb_back_admin": "Admin menu",
        "kb_back_routes": "Back to routes",
        "kb_back_route": "Back to route",
        "kb_route_target": "Destination channel",
        "kb_route_add_source": "Add source",
        "kb_route_ai_prompt": "AI prompt",
        "kb_route_sources": "Sources",
        "kb_route_delete": "Delete route",
        "kb_confirm_yes": "Yes, remove",
        "kb_confirm_no": "Cancel",
        "kb_prev": "Prev",
        "kb_next": "Next",
        "mod_moderation_no_text": "[Moderation message has no text]",
        "mod_invalid_moderation": "Invalid moderation data.",
    },
}