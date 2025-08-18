from fastapi import FastAPI, Request
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
import asyncio
from fastapi.responses import JSONResponse

import config

app = FastAPI()
bot = Bot(token=config.BOT_TOKEN)  # ← Замените на реальный токен
dp = Dispatcher()

@app.post("/create_invoice")
async def create_invoice(request: Request):
    data = await request.json()
    try:
        invoice = await bot.create_invoice_link(
            title="Покупка Stars",
            description=f"{data['amount']} Stars",
            currency="XTR",
            prices=[types.LabeledPrice("Stars", int(data['amount']))],
            payload=f"user_{data['user_id']}"
        )
        return JSONResponse({"invoice_link": invoice})
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=400)

@app.get("/")
async def health_check():
    return {"status": "ok"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)