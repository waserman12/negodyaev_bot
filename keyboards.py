"""Inline-клавиатуры бота."""

from __future__ import annotations

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

# Префиксы callback_data вынесены в константы, чтобы их было удобно менять.
CALLBACK_KIND_POEM = "kind:poem"
CALLBACK_KIND_PROMPT = "kind:prompt"
CALLBACK_MOD_PREFIX = "mod"


def main_menu() -> InlineKeyboardMarkup:
    """Главное меню: выбор типа генерации."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="✍️ Стих", callback_data=CALLBACK_KIND_POEM
                ),
                InlineKeyboardButton(
                    text="🎨 Промпт", callback_data=CALLBACK_KIND_PROMPT
                ),
            ]
        ]
    )


def moderation_kb(submission_id: int) -> InlineKeyboardMarkup:
    """Кнопки модерации для конкретной заявки.

    id заявки попадает в callback_data, поэтому нажатие по старой заявке
    обрабатывается корректно (проверяется статус).
    """
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="✅ Одобрить",
                    callback_data=f"{CALLBACK_MOD_PREFIX}:approve:{submission_id}",
                ),
                InlineKeyboardButton(
                    text="❌ Отклонить",
                    callback_data=f"{CALLBACK_MOD_PREFIX}:reject:{submission_id}",
                ),
            ]
        ]
    )