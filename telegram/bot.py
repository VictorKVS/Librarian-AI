"""
telegram/bot.py 

🤖 Librarian-AI Telegram Bot — загрузи документ и получи сводку
"""

import os
import logging
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from dotenv import load_dotenv
import httpx

load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), "..", ".env"))

BOT_TOKEN = os.getenv("BOT_TOKEN")
print(BOT_TOKEN)
API_URL = os.getenv("API_URL", "http://web:8000")

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

@dp.message(Command("start"))
async def start_handler(message: types.Message):
    await message.answer("👋 Добро пожаловать в Librarian-AI!\nОтправьте файл или используйте /upload.")

@dp.message(F.document)
async def handle_file(message: types.Message):
    document = message.document
    file = await bot.get_file(document.file_id)
    file_bytes = await bot.download_file(file.file_path)

    async with httpx.AsyncClient() as client:
        files = {"file": (document.file_name, file_bytes)}
        response = await client.post(f"{API_URL}/api/files/upload", files=files)

    if response.status_code == 200:
        await message.answer(f"✅ Файл <b>{document.file_name}</b> успешно загружен!", parse_mode="HTML")
    else:
        await message.answer("❌ Ошибка при загрузке файла.")

async def main():
    logging.basicConfig(level=logging.INFO)
    await dp.start_polling(bot)

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())