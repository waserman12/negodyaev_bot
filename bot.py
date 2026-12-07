import asyncio
import logging

import requests
from aiogram import Bot, Dispatcher, types
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import Command
from aiogram.fsm.storage.memory import MemoryStorage

# ================= НАСТРОЙКИ =================
BOT_TOKEN = 
YANDEX_IAM_TOKEN =
YANDEX_FOLDER_ID =
# =============================================

logging.basicConfig(level=logging.INFO)
dp = Dispatcher(storage=MemoryStorage())


def generate_text(prompt: str) -> str:
    """Отправляет запрос к YandexGPT и возвращает текст"""
    url = "https://llm.api.cloud.yandex.net/foundationModels/v1/completion"

    headers = {
        "Authorization": f"Bearer {YANDEX_IAM_TOKEN}",
        "Content-Type": "application/json",
    }

    full_prompt = (
        f"Напиши 3 короткие частушки в стиле русского народного фольклора "
        f"на тему Warhammer 40000. Тема: {prompt}. "
        f"Каждая частушка — ровно 4 строки, с рифмой, бодрым ритмом, "
        f"чтобы можно было пропеть под гармошку. Не добавляй пояснений, "
        f"только сами частушки."
    )

    payload = {
        "modelUri": f"gpt://{YANDEX_FOLDER_ID}/yandexgpt/latest",
        "completionOptions": {
            "stream": False,
            "temperature": 0.7,
            "maxTokens": "200",
        },
        "messages": [
            {"role": "user", "text": full_prompt}
        ],
    }

    try:
        response = requests.post(url, json=payload, headers=headers, timeout=10)
        response.raise_for_status()
        result = response.json()
        return result["result"]["alternatives"][0]["message"]["text"]
    except Exception as e:
        logging.error(f"Ошибка при запросе к YandexGPT: {e}")
        return "Генерация временно недоступна, ведутся работы. Попробуйте позже."


@dp.message(Command("chastushki"))
async def cmd_chastushki(message: types.Message):
    # Разбираем текст команды
    parts = (message.text or "").split(maxsplit=1)

    # Если пользователь написал просто /chastushki без темы
    if len(parts) < 2:
        await message.answer(
            "Укажите тему после команды, например:\n"
            "/chastushki про космодесант\n"
            "/chastushki про Тзинча\n"
            "/chastushki про сервиторов"
        )
        return

    # Извлекаем тему после команды
    topic = parts[1]

    await message.answer("⏳ Генерация запущена, это займёт пару секунд…")

    # Генерируем текст через API
    text = generate_text(topic)

    await message.answer(text)


async def main():
    bot = Bot(
        token=BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())