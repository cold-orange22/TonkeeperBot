from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
import asyncio
from fastapi import FastAPI
import uvicorn
from aiogram.types import WebAppInfo, ReplyKeyboardMarkup, KeyboardButton, LabeledPrice

import config

bot = Bot(token=config.BOT_TOKEN)  # Замените на реальный токен
dp = Dispatcher()
app = FastAPI()

@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    webapp_url = f"https://5ac9bb26f97d.ngrok-free.app?user_id={message.from_user.id}"
    await message.answer(
        "💰 Купить Stars",
        reply_markup=ReplyKeyboardMarkup(
            keyboard=[
                [KeyboardButton(text="Открыть форму оплаты", web_app=WebAppInfo(url=webapp_url))]
            ],
            resize_keyboard=True
        )
    )

@app.post("/create_invoice")
async def create_invoice(data: dict):
    invoice = await bot.create_invoice_link(
        title="Покупка Stars",
        description=f"{data['amount']} Stars",
        currency="XTR",
        prices=[LabeledPrice("Stars", int(data['amount']))],
        payload=f"user_{data['user_id']}"
    )
    return {"invoice_link": invoice}

async def run_bot():
    await dp.start_polling(bot)

if __name__ == "__main__":
    from threading import Thread
    Thread(target=lambda: uvicorn.run(app, host="0.0.0.0", port=8000)).start()
    asyncio.run(run_bot())