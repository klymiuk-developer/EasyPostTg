import asyncio
import logging
import sys
import os
import fcntl
from logging.handlers import RotatingFileHandler

from aiogram import Bot, Dispatcher
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.client.default import DefaultBotProperties
from aiogram.exceptions import TelegramConflictError
from aiogram.methods import GetUpdates
from aiogram.utils.backoff import Backoff, BackoffConfig
from aiogram.dispatcher.dispatcher import DEFAULT_BACKOFF_CONFIG
from aiogram import loggers as aiogram_loggers
from telethon import TelegramClient, errors as telethon_errors

import settings as config
from app.handlers import admin, ai_text, common, moderation, moderation_ai
from app.middleware.locale_middleware import LocaleMiddleware
from app.telegram_client.listener import (
    start_telethon_listener,
    stop_telethon_listener,
    _sync_loop,
    _do_catch_up,
    _ensure_subscribed,
)

os.makedirs(config.DATA_DIR, exist_ok=True)
log_file = os.path.join(config.DATA_DIR, 'bot.log')

formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')

file_handler = RotatingFileHandler(log_file, maxBytes=5*1024*1024, backupCount=5, encoding='utf-8')
file_handler.setLevel(logging.INFO)
file_handler.setFormatter(formatter)

console_handler = logging.StreamHandler(sys.stdout)
console_handler.setLevel(logging.INFO)
console_handler.setFormatter(formatter)

logging.basicConfig(level=logging.INFO, handlers=[file_handler, console_handler])
logger = logging.getLogger(__name__)

telethon_client = TelegramClient(
    os.path.join(config.DATA_DIR, 'easy_post_user_session'),
    int(config.API_ID),
    config.API_HASH,
    catch_up=True,
)
telethon_run_task = None
_instance_lock_fh = None


class SafeDispatcher(Dispatcher):
    @classmethod
    async def _listen_updates(
        cls,
        bot: Bot,
        polling_timeout: int = 30,
        backoff_config: BackoffConfig = DEFAULT_BACKOFF_CONFIG,
        allowed_updates=None,
    ):
        backoff = Backoff(config=backoff_config)
        get_updates = GetUpdates(timeout=polling_timeout, allowed_updates=allowed_updates)
        kwargs = {}
        if bot.session.timeout:
            kwargs["request_timeout"] = int(bot.session.timeout + polling_timeout)
        failed = False
        while True:
            try:
                updates = await bot(get_updates, **kwargs)
            except TelegramConflictError:
                aiogram_loggers.dispatcher.critical(
                    "TelegramConflictError: terminated by other getUpdates request"
                )
                raise
            except Exception as e:
                failed = True
                aiogram_loggers.dispatcher.error("Failed to fetch updates - %s: %s", type(e).__name__, e)
                aiogram_loggers.dispatcher.warning(
                    "Sleep for %f seconds and try again... (tryings = %d, bot id = %d)",
                    backoff.next_delay,
                    backoff.counter,
                    bot.id,
                )
                await backoff.asleep()
                continue

            if failed:
                aiogram_loggers.dispatcher.info(
                    "Connection established (tryings = %d, bot id = %d)",
                    backoff.counter,
                    bot.id,
                )
                backoff.reset()
                failed = False

            for update in updates:
                yield update
                get_updates.offset = update.update_id + 1


def _acquire_instance_lock() -> None:
    global _instance_lock_fh
    os.makedirs(config.DATA_DIR, exist_ok=True)
    lock_path = os.path.join(config.DATA_DIR, "easy_post.lock")
    fh = open(lock_path, "w", encoding="utf-8")
    try:
        fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        fh.close()
        raise RuntimeError("Another instance is already running")
    fh.write(str(os.getpid()))
    fh.flush()
    _instance_lock_fh = fh


async def initialize_telethon_client(aiogram_bot_instance: Bot):
    global telethon_run_task
    try:
        logger.info("Попытка подключения Telethon клиента...")
        os.makedirs(config.DATA_DIR, exist_ok=True)

        session_file = os.path.join(config.DATA_DIR, 'easy_post_user_session.session')

        if not telethon_client.is_connected():
            if config.PHONE_NUMBER:
                await telethon_client.start(phone=config.PHONE_NUMBER)
            else:
                await telethon_client.start()

        is_authorized = await telethon_client.is_user_authorized()

        if not is_authorized:
            logger.warning("Сессия Telethon невалидна или была удалена.")
            await telethon_client.disconnect()

            if os.path.exists(session_file):
                os.remove(session_file)

            if config.PHONE_NUMBER:
                await telethon_client.start(phone=config.PHONE_NUMBER)
            else:
                await telethon_client.start()

        logger.info("Telethon клиент успешно подключен и авторизован.")
        await restart_telethon_handlers(aiogram_bot_instance)

    except telethon_errors.PhoneNumberInvalidError:
        logger.error("Ошибка Telethon: Неверный формат номера телефона.")
        sys.exit(1)
    except telethon_errors.SessionPasswordNeededError:
        logger.error("Ошибка Telethon: Требуется пароль двухфакторной аутентификации (2FA).")
    except Exception as e:
        logger.error(f"Не удалось инициализировать Telethon клиент: {e}")


async def shutdown_telethon_client():
    global telethon_run_task
    if telethon_client.is_connected():
        logger.info("Отключение Telethon клиента...")
        await stop_telethon_listener(telethon_client)

        if telethon_run_task and not telethon_run_task.done():
            telethon_run_task.cancel()
            try:
                await telethon_run_task
            except asyncio.CancelledError:
                logger.info("Задача run_until_disconnected Telethon клиента отменена.")

        await telethon_client.disconnect()
        logger.info("Telethon клиент отключен.")


async def restart_telethon_handlers(bot_instance: Bot):
    if not telethon_client.is_connected():
        logger.warning("Попытка перезапуска слушателя Telethon, но клиент не подключен.")
        await initialize_telethon_client(bot_instance)
        if not telethon_client.is_connected():
            logger.error("Не удалось подключить Telethon клиент для перезапуска слушателя.")
            return

    logger.info("Перезапуск/настройка обработчиков Telethon...")
    config.load_settings()
    await start_telethon_listener(telethon_client, bot_instance)


async def monitor_telethon_connection(bot_instance: Bot):
    global telethon_run_task

    while True:
        try:
            await asyncio.sleep(120)

            if not telethon_client.is_connected():
                logger.warning("Telethon клиент отключен. Попытка переподключения...")
                try:
                    await initialize_telethon_client(bot_instance)
                    if telethon_client.is_connected() and (not telethon_run_task or telethon_run_task.done()):
                        telethon_run_task = asyncio.create_task(telethon_client.run_until_disconnected())
                        logger.info("Telethon клиент успешно переподключен.")
                except Exception as e:
                    logger.error(f"Ошибка при переподключении Telethon: {e}", exc_info=True)

            elif telethon_run_task and telethon_run_task.done():
                logger.warning("Задача run_until_disconnected завершилась. Перезапуск...")
                try:
                    telethon_run_task = asyncio.create_task(telethon_client.run_until_disconnected())
                    logger.info("Задача run_until_disconnected перезапущена.")
                except Exception as e:
                    logger.error(f"Ошибка при перезапуске run_until_disconnected: {e}", exc_info=True)

            else:
                if telethon_client.is_connected():
                    config.load_settings()
                    await _ensure_subscribed(telethon_client)
                    await _do_catch_up(telethon_client)

        except asyncio.CancelledError:
            logger.info("Мониторинг Telethon остановлен.")
            break
        except Exception as e:
            logger.error(f"Ошибка в мониторинге Telethon: {e}", exc_info=True)


async def main():
    global telethon_run_task

    config.load_settings()
    try:
        _acquire_instance_lock()
    except Exception as e:
        logger.critical(f"Нельзя запустить второй экземпляр: {e}")
        return

    if not config.BOT_TOKEN:
        logger.error("BOT_TOKEN не найден. Пожалуйста, установите его в .env файле.")
        return
    if not config.API_ID or not config.API_HASH:
        logger.error("API_ID или API_HASH не найден. Пожалуйста, установите их в .env файле.")
        return
    if not config.ADMIN_IDS:
        logger.warning("ADMIN_IDS не установлены в .env. Функции администрирования могут быть ограничены.")

    default_bot_properties = DefaultBotProperties(parse_mode=ParseMode.HTML)
    bot = Bot(token=config.BOT_TOKEN, default=default_bot_properties)
    await bot.delete_webhook(drop_pending_updates=False)

    setattr(bot, 'telethon_client', telethon_client)
    setattr(bot, 'restart_telethon_listener', lambda: restart_telethon_handlers(bot))

    storage = MemoryStorage()
    dp = SafeDispatcher(storage=storage)

    dp.update.middleware(LocaleMiddleware())

    dp.include_router(common.router)
    dp.include_router(admin.router)
    dp.include_router(moderation_ai.router)
    dp.include_router(moderation.router)
    dp.include_router(ai_text.router)

    async def on_startup(bot: Bot):
        global telethon_run_task
        logger.info("Бот Aiogram запускается...")
        await initialize_telethon_client(bot)

        if telethon_client.is_connected() and (not telethon_run_task or telethon_run_task.done()):
            telethon_run_task = asyncio.create_task(telethon_client.run_until_disconnected())
            logger.info("Telethon run_until_disconnected запущен в фоновой задаче.")
        elif not telethon_client.is_connected():
            logger.warning("Telethon клиент не был подключен на этапе startup.")

        asyncio.create_task(monitor_telethon_connection(bot))
        logger.info("Мониторинг Telethon соединения запущен.")

    async def on_shutdown(bot: Bot):
        logger.info("Бот Aiogram останавливается...")
        await shutdown_telethon_client()
        await dp.storage.close()

    dp.startup.register(on_startup)
    dp.shutdown.register(on_shutdown)

    logger.info("Запуск опроса Aiogram...")
    try:
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    except Exception as e:
        logger.critical(f"Ошибка при запуске Aiogram polling: {e}", exc_info=True)
    finally:
        if telethon_client.is_connected():
            await shutdown_telethon_client()
        logger.info("Бот Aiogram полностью остановлен.")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logger.info("Программа прервана пользователем.")
    except Exception as e:
        logger.critical(f"Критическая ошибка в asyncio.run: {e}", exc_info=True)