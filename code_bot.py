from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
import asyncio
import config
from database_sync import db
from logger import logger


bot = Bot(token=config.BOT_TOKEN)
dp = Dispatcher()


@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    try:
        db.add_user(message.from_user.id)

        logger.info(f"User started bot: {message.from_user.id}")

        await message.answer(
            "Открыть приложение",
            reply_markup=types.InlineKeyboardMarkup(inline_keyboard=[
                [types.InlineKeyboardButton(
                    text="Открыть WebApp",
                    web_app=types.WebAppInfo(url=config.WEB_SERVER)
                )]
            ])
        )
    except Exception as e:
        logger.error(f"Error in start command: {e}")


async def main():
    try:
        logger.info("Starting bot polling...")
        await dp.start_polling(bot)
    except Exception as e:
        logger.error(f"Error in bot polling: {e}")
    finally:
        db.close()
        logger.info("Bot stopped")


if __name__ == "__main__":
    asyncio.run(main())