import logging

from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
import asyncio

from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, WebAppInfo

import config

bot = Bot(token=config.BOT_TOKEN)
dp = Dispatcher()


@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    keyboard = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="Пополнить баланс", web_app=WebAppInfo(url=config.WEBAPP_URL))]
        ],
        resize_keyboard=True
    )
    await message.answer(
        "💰 **Пополнение баланса**\n\n"
        "Нажмите кнопку ниже, чтобы пополнить баланс.",
        reply_markup=keyboard
    )


# Обработка данных из WebApp
@dp.message(lambda message: message.web_app_data is not None)
async def handle_webapp_data(message: types.Message):
    try:
        data = message.web_app_data.data  # Данные в формате JSON
        amount = data.get("amount")  # Получаем сумму

        await message.answer(f"✅ **Успешно!**\nВаш баланс пополнен на **{amount} RUB**.")

        # Здесь можно добавить логику сохранения в БД
        # Например: database.update_balance(user_id=message.from_user.id, amount=amount)

    except Exception as e:
        logging.error(f"Ошибка: {e}")
        await message.answer("❌ **Ошибка!**\nПопробуйте позже.")



async def main():
    await dp.start_polling(bot)

if __name__ == '__main__':
    asyncio.run(main())