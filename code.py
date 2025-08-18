import json
import logging
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import (
    ReplyKeyboardMarkup,
    KeyboardButton,
    WebAppInfo,
    LabeledPrice,
    Message,
    PreCheckoutQuery,
    SuccessfulPayment
)
from aiogram.utils.keyboard import ReplyKeyboardBuilder

import asyncio

import config

# Настройки
BOT_TOKEN = config.BOT_TOKEN  # Замените на реальный токен
WEBAPP_URL = config.WEBAPP_URL  # URL вашего WebApp

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()


# ==================== КОМАНДА /start ====================
@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    builder = ReplyKeyboardBuilder()
    builder.add(KeyboardButton(
        text="Купить Stars",
        web_app=WebAppInfo(url=WEBAPP_URL)
    ))

    await message.answer(
        "💰 <b>Покупка Telegram Stars</b>\n\n"
        "Нажмите кнопку ниже, чтобы купить Stars:",
        reply_markup=builder.as_markup(resize_keyboard=True)
    )


# ==================== ОБРАБОТКА ДАННЫХ ИЗ WEBAPP ====================
@dp.message(F.web_app_data)
async def handle_webapp_data(message: types.Message):
    try:
        data = json.loads(message.web_app_data.data)
        amount = int(data["amount"])
        user_id = message.from_user.id

        # Создаем инвойс для Stars (валюта XTR)
        await bot.send_invoice(
            chat_id=message.chat.id,
            title="Покупка Telegram Stars",
            description=f"Покупка {amount} Stars",
            payload=f"stars_{user_id}_{amount}",
            provider_token="",  # Для Stars оставляем пустым
            currency="XTR",
            prices=[LabeledPrice(label="Stars", amount=amount)],
            need_name=False,
            need_phone_number=False,
            need_email=False,
            need_shipping_address=False,
            max_tip_amount=0
        )

    except ValueError:
        await message.answer("❌ Введите корректное число!")
    except Exception as e:
        logging.error(f"WebApp error: {e}")
        await message.answer("❌ Ошибка при создании платежа")


# ==================== ПРЕДВАРИТЕЛЬНАЯ ПРОВЕРКА ПЛАТЕЖА ====================
@dp.pre_checkout_query()
async def process_pre_checkout(pre_checkout: PreCheckoutQuery):
    await bot.answer_pre_checkout_query(pre_checkout.id, ok=True)


# ==================== УСПЕШНЫЙ ПЛАТЕЖ ====================
@dp.message(SuccessfulPayment)
async def process_payment(message: Message):
    amount = message.successful_payment.total_amount // 1  # Stars всегда целые
    await message.answer(
        f"✅ <b>Покупка завершена!</b>\n"
        f"Вы приобрели <code>{amount}</code> Telegram Stars"
    )


# ==================== ЗАПУСК БОТА ====================
async def main():
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(main())