import json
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
    print("Данные получены!")  # Должно появиться в консоли сервера
    try:
        print("Raw data:", message.web_app_data.data)  # Логируем сырые данные
        data = json.loads(message.web_app_data.data)
        amount = data.get("amount")
        print("Сумма:", amount)  # Логируем сумму

        await message.answer(f"✅ Баланс пополнен на {amount} RUB!")

    except Exception as e:
        print("Ошибка:", e)  # Логируем ошибку
        await message.answer("❌ Ошибка при обработке запроса.")


async def main():
    await dp.start_polling(bot)

if __name__ == '__main__':
    asyncio.run(main())