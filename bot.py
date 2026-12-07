import asyncio
import logging
import random
themes = ["про зиму", "про кота", "про работу", "про чай", "про понедельник", "про рыбалку"]
prompt = f"Сочини частушку {random.choice(themes)}. Стиль — {random.choice(['озорной','грустный','шуточный'])}"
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