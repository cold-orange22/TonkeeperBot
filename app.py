from flask import Flask, request, jsonify, send_from_directory
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.types import WebAppInfo, ReplyKeyboardMarkup, KeyboardButton, LabeledPrice
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application
import asyncio
from threading import Thread

import config

app = Flask(__name__)
bot = Bot(token=config.BOT_TOKEN)
dp = Dispatcher()

# Обработчик команды /start
@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    webapp_url = f"https://tonkeeper-bot.vercel.app?user_id={message.from_user.id}"

    await message.answer(
        "💰 Купить Telegram Stars",
        reply_markup=ReplyKeyboardMarkup(
            keyboard=[
                [KeyboardButton(text="Открыть форму оплаты", web_app=WebAppInfo(url=webapp_url))]
            ],
            resize_keyboard=True
        )
    )

# Создание инвойса
@app.route("/create_invoice", methods=["POST"])
def create_invoice():
    try:
        data = request.get_json()
        invoice = asyncio.run(
            bot.create_invoice_link(
                title="Покупка Stars",
                description=f"{data['amount']} Telegram Stars",
                currency="XTR",
                prices=[LabeledPrice(label="Stars", amount=int(data['amount']))],
                payload=f"user_{data['user_id']}"
            )
        )
        return jsonify({"invoice_link": invoice})

    except Exception as e:
        return jsonify({"error": str(e)}), 400

# Отдача статики (index.html)
@app.route("/")
def serve_webapp():
    return send_from_directory(".", "index.html")

# Запуск бота через вебхуки (если нужно)
async def on_startup(bot: Bot):
    await bot.set_webhook("https://your-vercel-app.vercel.app/webhook")

if __name__ == "__main__":
    # Если используем вебхуки:
    # handler = SimpleRequestHandler(dispatcher=dp, bot=bot)
    # app.add_url_rule("/webhook", view_func=handler.handle_request, methods=["POST"])

    # Либо просто поллинг (если хостинг поддерживает фоновые задачи)
    Thread(target=lambda: asyncio.run(dp.start_polling(bot))).start()
    app.run(host="0.0.0.0", port=8000)