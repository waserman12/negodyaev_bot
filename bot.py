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
MUSIC_API_KEY = "ВСТАВЬ_КЛЮЧ_ОТ_МУЗЫКАЛЬНОГО_API"  # если есть
# =============================================

# Списки для вариативности промпта — от них зависит, что треки не будут одинаковыми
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


def generate_music(prompt: str) -> str:
    """
    Заготовка: отправляет промпт в музыкальный сервис и возвращает ссылку на трек.
    Замени тело функции под свой API (Suno через прокси-сервис, свой сервер и т.д.).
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


def build_prompt(theme: str) -> str:
    """Собирает разнообразный промпт: каждый раз случайные стиль, настроение и вокал."""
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
        "/music — закажу трек: спросу тему и сгенерирую"
    )


@dp.message(Command("chastushka"))
async def chastushka(message: Message):
    parts = message.text.split(maxsplit=1)
    topic = parts[1].strip() if len(parts) > 1 else random.choice(
        ["про зиму", "про кота", "про работу", "про чай", "про понедельник", "про рыбалку"]
    )
    await message.answer("⏳ Генерация запущена, это займёт пару секунд…")
    text = await asyncio.to_thread(generate_text, f"Сочини частушку {topic}.")
    await message.answer(text)


@dp.message(Command("music"))
async def music_start(message: Message, state: FSMContext):
    await state.set_state(MusicState.waiting_for_theme)
    await message.answer("🎧 О чём сделать трек? Напиши тему одним сообщением.")


@dp.message(MusicState.waiting_for_theme)
async def music_generate(message: Message, state: FSMContext):
    theme = message.text.strip()
    await state.clear()

    prompt = build_prompt(theme)
    await message.answer(
        f"Собрал промпт:\n\n«{prompt}»\n\n⏳ Генерирую, обычно это занимает 1–2 минуты…"
    )

    # Генерация музыки долгая — обязательно в отдельном потоке
    audio_url = await asyncio.to_thread(generate_music, prompt)

    # Если сервис отдаёт файл — можно отправить как аудио:
    # await message.answer_audio(audio_url, title=theme[:50])
    await message.answer(f"Готово! Твой трек: {audio_url}")


async def main():
    bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
