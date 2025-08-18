import json
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
import asyncio
from aiogram.types import (
    ReplyKeyboardMarkup,
    KeyboardButton,
    WebAppInfo,
    LabeledPrice
)

# Убедитесь что config.py существует и содержит BOT_TOKEN
import config

bot = Bot(token=config.BOT_TOKEN)
dp = Dispatcher()

@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    webapp_url = f"{config.WEBAPP_URL}?user_id={message.from_user.id}"
    keyboard = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="Пополнить баланс", web_app=WebAppInfo(url=webapp_url))]
        ],
        resize_keyboard=True
    )
    await message.answer(
        "💰 Пополнение баланса\n\nНажмите кнопку ниже:",
        reply_markup=keyboard
    )

@dp.message(Command("create_invoice"))
async def create_invoice(message: types.Message):
    try:
        amount = int(message.text.split()[1])
        invoice_link = await bot.create_invoice_link(
            title="Покупка Stars",
            description=f"Покупка {amount} Stars",
            provider_token="",
            currency="XTR",
            prices=[LabeledPrice(label="Stars", amount=amount)],
            payload=f"user_{message.from_user.id}",
            max_tip_amount=0
        )
        await message.answer(invoice_link)
    except Exception as e:
        await message.answer(f"Ошибка: {str(e)}")

async def main():
    await dp.start_polling(bot)

if __name__ == '__main__':
    asyncio.run(main())