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
from aiogram.utils.keyboard import InlineKeyboardBuilder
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

@dp.message(lambda message: message.web_app_data is not None)
async def handle_webapp_data(message: types.Message):
    try:
        data = json.loads(message.web_app_data.data)
        stars_amount = int(data.get("amount"))

        if stars_amount <= 0:
            await message.answer("❌ Количество Stars должно быть больше 0.")
            return

        # Генерируем invoice_link
        invoice_link = await bot.create_invoice_link(
            title="Покупка Telegram Stars",
            description=f"Покупка {stars_amount} Telegram Stars",
            provider_token="",  # Для Stars оставляем пустым
            currency="XTR",
            prices=[LabeledPrice(label="Stars", amount=stars_amount)],
            payload=f"stars_purchase_{message.from_user.id}",
            max_tip_amount=0
        )

        # Возвращаем invoice_link в WebApp
        await message.answer(
            json.dumps({"invoice_link": invoice_link}),
            reply_markup=types.ReplyKeyboardRemove()
        )

    except Exception as e:
        print("Ошибка:", e)
        await message.answer(json.dumps({"error": str(e)}))

async def main():
    await dp.start_polling(bot)

if __name__ == '__main__':
    asyncio.run(main())