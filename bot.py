import asyncio
import logging
import random

import requests
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import Message

# ================= НАСТРОЙКИ =================
BOT_TOKEN = "ВСТАВЬ_ТОКЕН_БОТА"
YANDEX_IAM_TOKEN = "ВСТАВЬ_IAM_ТОКЕН"
YANDEX_FOLDER_ID = "ВСТАВЬ_FOLDER_ID"
MUSIC_API_KEY = "ВСТАВЬ_КЛЮЧ_ОТ_МУЗЫКАЛЬНОГО_API"  # если есть
# =============================================

logging.basicConfig(level=logging.INFO)
dp = Dispatcher(storage=MemoryStorage())

themes = ["про зиму", "про кота", "про работу", "про чай", "про понедельник", "про рыбалку"]

# Списки для вариативности промпта музыки
genres = ["dark industrial metal", "darkwave", "industrial rock", "neofolk", "post-punk"]
moods = ["мрачно и торжественно", "нервно и рваными ритмами", "эпично, с оркестровыми нарастаниями"]
instruments = [
    "с балалайкой на фоне плотных гитар",
    "с низким басом и шумами станков",
    "с контрабасом и индустриальными ударными",
]
voices = ["низкий женский вокал", "хриплый мужской вокал", "женский вокал почти шёпотом"]


class MusicState(StatesGroup):
    waiting_for_theme = State()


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
            "temperature": 0.9,
            "maxTokens": "200",
        },
        "messages": [
            {"role": "user", "text": prompt}
        ],
    }
    try:
        response = requests.post(url, json=payload, headers=headers, timeout=30)
        response.raise_for_status()
        result = response.json()
        return result["result"]["alternatives"][0]["message"]["text"]
    except Exception as e:
        logging.error(f"Ошибка при запросе к YandexGPT: {e}")
        return "Генерация временно недоступна, ведутся работы. Попробуйте позже."


def generate_music(prompt: str) -> str:
    """
    Заготовка: отправляет промпт в музыкальный сервис и возвращает ссылку на трек.
    Замени тело функции под свой API.
    """
    # Пример для любого HTTP-API (подставь свои url и формат):
    # response = requests.post(
    #     "https://api.твой-сервис.ru/generate",
    #     headers={"Authorization": f"Bearer {MUSIC_API_KEY}"},
    #     json={"prompt": prompt, "duration": 60},
    #     timeout=120,
    # )
    # response.raise_for_status()
    # return response.json()["audio_url"]

    return "Здесь будет ссылка на трек. Подключи API внутри generate_music()."


def build_music_prompt(theme: str) -> str:
    """Каждый раз собирает новый промпт: случайные жанр, настроение, инструменты и вокал."""
    return (
        f"Трек {random.choice(genres)}, {random.choice(moods)}, "
        f"{random.choice(instruments)}, {random.choice(voices)}. "
        f"Тема: {theme}."
    )


@dp.message(Command("start"))
async def cmd_start(message: Message):
    await message.answer(
        "Привет! Я делаю частушки и музыку 🎶\n"
        "/chastushka про кота — частушка на тему\n"
        "/chastushka — частушка на случайную тему\n"
        "/music — закажу трек: спрошу тему и сгенерирую"
    )


@dp.message(Command("chastushka"))
async def chastushka(message: Message):
    parts = message.text.split(maxsplit=1)
    topic = parts[1].strip() if len(parts) > 1 else random.choice(themes)
    style = random.choice(["озорной", "грустный", "шуточный"])

    await message.answer("⏳ Генерация запущена, это займёт пару секунд…")

    text = await asyncio.to_thread(generate_text, f"Сочини частушку {topic}. Стиль — {style}.")
    await message.answer(text)


@dp.message(Command("music"))
async def music_start(message: Message, state: FSMContext):
    await state.set_state(MusicState.waiting_for_theme)
    await message.answer("🎧 О чём сделать трек? Напиши тему одним сообщением.")


@dp.message(MusicState.waiting_for_theme)
async def music_generate(message: Message, state: FSMContext):
    theme = message.text.strip()
    await state.clear()

    prompt = build_music_prompt(theme)
    await message.answer(
        f"Собрал промпт:\n\n«{prompt}»\n\n⏳ Генерирую, обычно это занимает 1–2 минуты…"
    )

    audio_url = await asyncio.to_thread(generate_music, prompt)

    # Если сервис отдаёт файл — можно отправить как аудио:
    # await message.answer_audio(audio_url, title=theme[:50])
    await message.answer(f"Готово! Твой трек: {audio_url}")


async def main():
    bot = Bot(
        token=BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
