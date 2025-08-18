from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
import asyncio
from aiogram.types import (
    ReplyKeyboardMarkup,
    KeyboardButton,
    WebAppInfo,
    LabeledPrice
)

# В config.py должен быть BOT_TOKEN и WEBAPP_URL
import config

bot = Bot(token=config.BOT_TOKEN)
dp = Dispatcher()

@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    webapp_url = f"{config.WEBAPP_URL}?user_id={message.from_user.id}"
    await message.answer(
        "💰 Пополнение баланса",
        reply_markup=ReplyKeyboardMarkup(
            keyboard=[
                [KeyboardButton(text="Открыть платежную форму", web_app=WebAppInfo(url=webapp_url))]
            ],
            resize_keyboard=True
        )
    )

@dp.message(Command("invoice"))
async def create_invoice(message: types.Message):
    try:
        amount = int(message.text.split()[1])
        return await message.answer(
            (await bot.create_invoice_link(
                title="Покупка Stars",
                description=f"Покупка {amount} Stars",
                currency="XTR",
                prices=[LabeledPrice(label="Stars", amount=amount)],
                payload=f"user_{message.from_user.id}",
                max_tip_amount=0
            )))
    except Exception as e:
        return await message.answer(f"Error: {e}")

async def main():
    await dp.start_polling(bot)

if __name__ == '__main__':
    asyncio.run(main())