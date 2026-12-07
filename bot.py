



"""
Telegram-бот: генерация частушек и баллад в стиле Warhammer 40000
через YandexGPT.

Готов к запуску и на локальном ПК, и на хостинге:
- все настройки читаются из переменных окружения (.env локально
  или переменные окружения в панели хостинга);
- доступ к YandexGPT идёт через API-ключ сервисного аккаунта
  (Authorization: Api-Key ...), поэтому утилита `yc` не нужна.
"""

import os
import logging

import httpx
from dotenv import load_dotenv

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.enums import ParseMode
from aiogram.filters import Command
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton

# ---------- Настройки из окружения ----------
load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
YANDEX_API_KEY = os.getenv("YANDEX_API_KEY", "").strip()
YANDEX_FOLDER_ID = os.getenv("YANDEX_FOLDER_ID", "").strip()
YANDEX_MODEL = os.getenv("YANDEX_MODEL", "yandexgpt/latest").strip()
PROXY_URL = os.getenv("PROXY_URL", "").strip() or None

if not BOT_TOKEN:
    raise RuntimeError("Не задан BOT_TOKEN. Укажите его в .env или в переменных окружения хостинга.")
if not YANDEX_API_KEY:
    raise RuntimeError("Не задан YANDEX_API_KEY. Нужен API-ключ сервисного аккаунта Яндекс Облака.")
if not YANDEX_FOLDER_ID:
    raise RuntimeError("Не задан YANDEX_FOLDER_ID. Это id каталога в Яндекс Облаке.")

API_URL = "https://llm.api.cloud.yandex.net/foundationModels/v1/completion"

logging.basicConfig(level=logging.INFO)
dp = Dispatcher(storage=MemoryStorage())


def _headers() -> dict:
    return {
        "Authorization": f"Api-Key {YANDEX_API_KEY}",
        "Content-Type": "application/json",
    }


async def ask_yandex(prompt: str, max_tokens: int = 200) -> str:
    """Отправляет запрос к YandexGPT и возвращает текст ответа."""
    payload = {
        "modelUri": f"gpt://{YANDEX_FOLDER_ID}/{YANDEX_MODEL}",
        "completionOptions": {
            "stream": False,
            "temperature": 0.7,
            "maxTokens": str(max_tokens),
        },
        "messages": [{"role": "user", "text": prompt}],
    }
    try:
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.post(API_URL, json=payload, headers=_headers())
            resp.raise_for_status()
            data = resp.json()
            return data["result"]["alternatives"][0]["message"]["text"]
    except Exception as e:
        logging.error("Ошибка запроса к YandexGPT: %s", e)
        return "Генерация временно недоступна, ведутся работы. Попробуйте позже."


@dp.message(Command("start"))
async def cmd_start(message: Message):
    kb = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🎼 Частушка про космодесант")],
            [KeyboardButton(text="📖 Баллада по лору"), KeyboardButton(text="❓ Помощь")],
        ],
        resize_keyboard=True,
    )
    await message.answer("Привет, брат-космодесантник! Чем могу помочь?", reply_markup=kb)


@dp.message(lambda m: m.text in ("🎼 Частушка про космодесант", "📖 Баллада по лору", "❓ Помощь"))
async def handle_buttons(message: Message):
    if message.text == "🎼 Частушка про космодесант":
        await message.answer("⏳ Генерация запущена, это займёт пару секунд…")
        await message.answer(await generate_text("про космодесант"))
    elif message.text == "📖 Баллада по лору":
        await message.answer("⏳ Генерирую балладу…")
        await message.answer(await generate_text_ballad())
    elif message.text == "❓ Помощь":
        await message.answer(
            "Напиши /chastushki и тему, например:\n"
            "/chastushki про Тзинча\n"
            "/chastushki про сервиторов"
        )


@dp.message(Command("chastushki"))
async def cmd_chastushki(message: Message):
    topic = (message.text or "").partition(" ")[2].strip() or "про космодесант"
    await message.answer("⏳ Генерация запущена, это займёт пару секунд…")
    await message.answer(await generate_text(topic))


async def generate_text(prompt: str) -> str:
    """Генерирует 3 короткие частушки в стиле русского фольклора."""
    full_prompt = (
        f"Напиши 3 короткие частушки в стиле русского народного фольклора "
        f"на тему Warhammer 40000. Тема: {prompt}. "
        f"Каждая частушка — ровно 4 строки, с рифмой, бодрым ритмом, "
        f"чтобы можно было пропеть под гармошку. Не добавляй пояснений, "
        f"только сами частушки."
    )
    return await ask_yandex(full_prompt, max_tokens=200)


async def generate_text_ballad() -> str:
    """Генерирует эпическую балладу в духе Warhammer 40000."""
    prompt = (
        "Напиши эпическую балладу из 8 строк в духе Warhammer 40000 "
        "про космодесантников и Императора. Только сама баллада, без пояснений."
    )
    return await ask_yandex(prompt, max_tokens=400)


async def main():
    session = AiohttpSession(timeout=60, proxy=PROXY_URL)
    bot = Bot(
        token=BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
        session=session,
    )
    await bot.delete_webhook(drop_pending_updates=True)
    logging.info("Бот запущен.")
    await dp.start_polling(bot)


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
