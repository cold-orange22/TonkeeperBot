import json
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
import asyncio
from aiogram.types import (
    ReplyKeyboardMarkup,
    KeyboardButton,
    WebAppInfo,
    Message,
    LabeledPrice,
    PreCheckoutQuery,
    SuccessfulPayment
)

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

        # Отправляем инвойс
        await bot.send_invoice(
            chat_id=message.chat.id,
            title="Покупка Telegram Stars",
            description=f"Покупка {stars_amount} Telegram Stars",
            provider_token="",  # Для Stars оставляем пустым
            currency="XTR",
            prices=[types.LabeledPrice(label="Stars", amount=stars_amount)],
            payload=f"stars_purchase_{message.from_user.id}",
            need_name=False,
            need_phone_number=False,
            need_email=False,
            need_shipping_address=False,
            is_flexible=False,
            max_tip_amount=0
        )

    except Exception as e:
        print("Ошибка:", e)
        await message.answer("❌ Ошибка при обработке запроса.")
@dp.pre_checkout_query()
async def process_pre_checkout_query(pre_checkout_query: PreCheckoutQuery):
    await bot.answer_pre_checkout_query(pre_checkout_query.id, ok=True)

# Исправленный обработчик для успешного платежа (aiogram 3.x)
@dp.message(SuccessfulPayment)
async def process_successful_payment(message: Message):
    stars_amount = message.successful_payment.total_amount
    await message.answer(f"✅ Успешно куплено {stars_amount} Telegram Stars!")

async def main():
    await dp.start_polling(bot)

if __name__ == '__main__':
    asyncio.run(main())