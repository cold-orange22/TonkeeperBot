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
import config  # Ваш конфиг с BOT_TOKEN

bot = Bot(token=config.BOT_TOKEN)
dp = Dispatcher()


@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    keyboard = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="Пополнить баланс", web_app=WebAppInfo(
                url=f"{config.WEBAPP_URL}?user_id={message.from_user.id}"
            ))]
        ],
        resize_keyboard=True
    )
    await message.answer(
        "💰 **Пополнение баланса**\n\n"
        "Нажмите кнопку ниже, чтобы пополнить баланс.",
        reply_markup=keyboard
    )


@dp.message(Command("get_invoice"))
async def get_invoice(message: types.Message):
    try:
        amount = int(message.get_args())

        if amount <= 0:
            return await message.answer("error:Сумма должна быть больше 0")

        invoice_link = await bot.create_invoice_link(
            title="Покупка Telegram Stars",
            description=f"Покупка {amount} Telegram Stars",
            provider_token="",
            currency="XTR",
            prices=[LabeledPrice(label="Stars", amount=amount)],
            payload=f"stars_purchase_{message.from_user.id}",
            max_tip_amount=0
        )

        await message.answer(f"invoice:{invoice_link}")

    except Exception as e:
        await message.answer(f"error:{str(e)}")


async def main():
    await dp.start_polling(bot)


if __name__ == '__main__':
    asyncio.run(main())