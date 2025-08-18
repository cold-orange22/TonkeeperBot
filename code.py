import os
import logging
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.types import WebAppInfo, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.enums import ParseMode

import config

# Настройка логгирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


BOT_TOKEN = config.BOT_TOKEN
WEBAPP_URL = config.WEBAPP_URL

# Инициализация бота и диспетчера
try:
    bot = Bot(token=BOT_TOKEN, parse_mode=ParseMode.HTML)
    dp = Dispatcher()
except Exception as e:
    logger.error(f"Ошибка инициализации бота: {e}")
    raise


@dp.message(Command("start"))
async def start_command(message: types.Message):
    """Обработчик команды /start"""
    try:
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(
                text="Открыть Web App",
                web_app=WebAppInfo(url=WEBAPP_URL))
            ]
        ])

        await message.answer(
            "✨ Привет! Нажми кнопку ниже, чтобы открыть Web App и оплатить Stars.",
            reply_markup=keyboard
        )
    except Exception as e:
        logger.error(f"Ошибка в обработчике start_command: {e}")
        await message.answer("⚠️ Произошла ошибка. Пожалуйста, попробуйте позже.")


async def process_payment(user_id: int, amount: int):
    """Обработка платежа и отправка подтверждения"""
    try:
        if not isinstance(amount, int) or amount <= 0:
            raise ValueError("Некорректное количество Stars")

        # Здесь можно добавить интеграцию с платежной системой
        payment_message = (
            f"✅ Спасибо за оплату {amount} Stars!\n\n"
            f"ID пользователя: <code>{user_id}</code>\n"
            f"Сумма: <b>{amount} Stars</b>\n\n"
            "Платеж успешно обработан."
        )

        await bot.send_message(
            chat_id=user_id,
            text=payment_message
        )
    except Exception as e:
        logger.error(f"Ошибка обработки платежа для user_id {user_id}: {e}")
        await bot.send_message(
            chat_id=user_id,
            text=f"⚠️ При обработке платежа произошла ошибка: {e}"
        )


async def main():
    """Основная функция запуска бота"""
    try:
        logger.info("Запуск бота...")
        await dp.start_polling(bot)
    except Exception as e:
        logger.critical(f"Критическая ошибка: {e}")
    finally:
        await bot.session.close()


if __name__ == "__main__":
    import asyncio

    asyncio.run(main())