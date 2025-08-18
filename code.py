from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
import asyncio
import json
from aiogram.types import (
    ReplyKeyboardMarkup,
    KeyboardButton,
    WebAppInfo,
    LabeledPrice
)

import config

bot = Bot(token=config.BOT_TOKEN)
dp = Dispatcher()

@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    markup = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="Купить Stars", web_app=WebAppInfo(
                url=f"{config.WEBAPP_URL}?user_id={message.from_user.id}"
            ))]
        ],
        resize_keyboard=True
    )
    await message.answer("Нажмите кнопку ниже:", reply_markup=markup)

@dp.message(Command("get_payment"))
async def get_payment(message: types.Message):
    try:
        amount = int(message.text.split()[1])
        invoice = await bot.create_invoice_link(
            title="Покупка Stars",
            description=f"Покупка {amount} Stars",
            currency="XTR",
            prices=[LabeledPrice(label="Stars", amount=amount)],
            payload=f"user_{message.from_user.id}"
        )
        await message.answer(invoice)
    except Exception as e:
        await message.answer(f"Error: {e}")

async def main():
    await dp.start_polling(bot)

if __name__ == '__main__':
    asyncio.run(main())