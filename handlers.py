"""Обработчики команд, сообщений и кнопок модерации."""

from __future__ import annotations

import html
import logging

from aiogram import Bot, F, Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message

import db
import keyboards as kb
from ai import AIClient, AIError, KIND_TITLES
from config import Config

logger = logging.getLogger(__name__)

router = Router(name="main")

MAX_TOPIC_LEN = 300


class GenFlow(StatesGroup):
    """Состояния диалога генерации."""

    waiting_topic = State()


def _kind_title(kind: str) -> str:
    return KIND_TITLES.get(kind, "Результат")


def _esc(text: str) -> str:
    return html.escape(text or "")


@router.message(CommandStart())
async def cmd_start(message: Message) -> None:
    """Приветствие и главное меню."""
    text = (
        "👋 Привет! Я бот-поэт.\n\n"
        "Выберите, что нужно сгенерировать:\n"
        "✍️ <b>Стих</b> — стихотворение на русском по вашей теме\n"
        "🎨 <b>Промпт</b> — подробный промпт для генерации изображения\n\n"
        "После выбора отправьте тему обычным текстом."
    )
    await message.answer(text, reply_markup=kb.main_menu())


@router.message(Command("help"))
async def cmd_help(message: Message) -> None:
    """Краткая справка."""
    text = (
        "<b>Как пользоваться</b>\n"
        "/start — меню\n"
        "/help — эта справка\n\n"
        "1. Нажмите «✍️ Стих» или «🎨 Промпт».\n"
        "2. Отправьте тему текстом (до 300 символов).\n"
        "3. Администратор получит результат сразу.\n"
        "4. Обычный подписчик получит результат после одобрения модератором."
    )
    await message.answer(text, reply_markup=kb.main_menu())


@router.callback_query(F.data.in_({kb.CALLBACK_KIND_POEM, kb.CALLBACK_KIND_PROMPT}))
async def choose_kind(call: CallbackQuery, state: FSMContext) -> None:
    """Пользователь выбрал тип генерации — ждём тему."""
    kind = "poem" if call.data == kb.CALLBACK_KIND_POEM else "prompt"
    await state.set_state(GenFlow.waiting_topic)
    await state.update_data(kind=kind)
    await call.answer()
    if call.message is not None:
        await call.message.answer(
            f"Отлично, выбран режим «{_kind_title(kind)}».\n"
            "Напишите тему одним сообщением (до 300 символов)."
        )


@router.message(GenFlow.waiting_topic)
async def handle_topic(
    message: Message, state: FSMContext, config: Config, ai: AIClient
) -> None:
    """Получили тему — генерируем результат и маршрутизируем его."""
    data = await state.get_data()
    kind = data.get("kind", "poem")

    topic = (message.text or "").strip()
    if not topic:
        await message.answer(
            "Тема пустая. Пришлите текстом тему для генерации или нажмите /start."
        )
        return

    if len(topic) > MAX_TOPIC_LEN:
        topic = topic[:MAX_TOPIC_LEN]
        await message.answer(
            f"Тема оказалась слишком длинной — я обрезал её до {MAX_TOPIC_LEN} символов."
        )

    await state.clear()
    await message.answer("⏳ Генерирую, это может занять несколько секунд…")

    try:
        result = await ai.generate(topic, kind)
    except AIError as exc:
        logger.warning("AI error for user %s: %s", message.from_user.id, exc)
        await message.answer(
            "😔 Не удалось получить результат от AI-сервиса.\n"
            "Попробуйте позже или измените тему и нажмите /start заново.\n\n"
            f"<i>Причина: {_esc(str(exc))}</i>"
        )
        return

    user = message.from_user
    if user.id in config.admin_ids:
        await _deliver_to_admin(message.bot, user.id, kind, topic, result)
        return

    submission_id = await db.create_submission(
        user_id=user.id,
        username=user.username,
        kind=kind,
        topic=topic,
        result=result,
    )

    await _notify_admins(message.bot, config, submission_id, user, kind, topic, result)

    await message.answer(
        "📨 Ваша заявка отправлена на модерацию. "
        "Результат придёт в личку после одобрения."
    )


async def _deliver_to_admin(
    bot: Bot, admin_id: int, kind: str, topic: str, result: str
) -> None:
    """Админ получает результат сразу отдельным сообщением."""
    text = (
        f"✅ Готово ({_kind_title(kind)})\n"
        f"<b>Тема:</b> {_esc(topic)}\n\n"
        f"{_esc(result)}"
    )
    try:
        await bot.send_message(admin_id, text)
    except Exception as exc:  # noqa: BLE001 - не роняем бота из-за отправки
        logger.warning("Не удалось отправить результат админу %s: %s", admin_id, exc)


async def _notify_admins(
    bot: Bot,
    config: Config,
    submission_id: int,
    user,
    kind: str,
    topic: str,
    result: str,
) -> None:
    """Отправляет всем админам заявку с кнопками модерации."""
    username = f"@{user.username}" if user.username else "без username"
    text = (
        f"🆕 Новая заявка №{submission_id} на модерацию\n"
        f"<b>Пользователь:</b> {_esc(user.full_name)} ({username}, id {user.id})\n"
        f"<b>Тип:</b> {_kind_title(kind)}\n"
        f"<b>Тема:</b> {_esc(topic)}\n\n"
        f"<b>Результат:</b>\n{_esc(result)}\n\n"
        "Выберите действие:"
    )
    for admin_id in config.admin_ids:
        try:
            await bot.send_message(
                admin_id, text, reply_markup=kb.moderation_kb(submission_id)
            )
        except Exception as exc:  # noqa: BLE001
            logger.warning("Не удалось уведомить админа %s: %s", admin_id, exc)


@router.callback_query(F.data.startswith(f"{kb.CALLBACK_MOD_PREFIX}:"))
async def on_moderation(call: CallbackQuery, config: Config) -> None:
    """Обработка кнопок «Одобрить»/«Отклонить»."""
    parts = (call.data or "").split(":")
    if len(parts) != 3:
        await call.answer("Некорректное действие.", show_alert=True)
        return

    action = parts[1]
    try:
        submission_id = int(parts[2])
    except ValueError:
        await call.answer("Некорректный номер заявки.", show_alert=True)
        return

    if call.from_user.id not in config.admin_ids:
        await call.answer("Недостаточно прав.", show_alert=True)
        return

    submission = await db.get_submission(submission_id)
    if submission is None:
        await call.answer("Заявка не найдена.", show_alert=True)
        return

    if submission["status"] != "pending":
        await call.answer("Эта заявка уже обработана.", show_alert=True)
        return

    user_id = submission["user_id"]
    kind = submission["kind"]
    topic = submission["topic"]
    result = submission["result"]

    base_info = (
        f"Заявка №{submission_id}\n"
        f"Тип: {_kind_title(kind)}\n"
        f"Тема: {_esc(topic)}\n\n"
        f"<b>Результат:</b>\n{_esc(result)}\n\n"
    )

    if action == "approve":
        await db.set_status(submission_id, "approved")
        try:
            await call.bot.send_message(
                user_id,
                f"🎉 Ваша заявка одобрена ({_kind_title(kind)})\n"
                f"<b>Тема:</b> {_esc(topic)}\n\n{_esc(result)}",
            )
        except Exception as exc:  # noqa: BLE001
            logger.warning("Не удалось отправить результат пользователю %s: %s", user_id, exc)
        await _edit_admin_message(call, base_info + "✅ <b>Одобрено</b>")
        await call.answer("Одобрено")

    elif action == "reject":
        await db.set_status(submission_id, "rejected")
        try:
            await call.bot.send_message(
                user_id, "😔 Ваша заявка отклонена модератором."
            )
        except Exception as exc:  # noqa: BLE001
            logger.warning("Не удалось уведомить пользователя %s: %s", user_id, exc)
        await _edit_admin_message(call, base_info + "❌ <b>Отклонено</b>")
        await call.answer("Отклонено")

    else:
        await call.answer("Неизвестное действие.", show_alert=True)


async def _edit_admin_message(call: CallbackQuery, text: str) -> None:
    """Редактирует сообщение админа, убирая кнопки. Не падает при ошибке."""
    if call.message is None:
        return
    try:
        await call.message.edit_text(text, reply_markup=None)
    except Exception as exc:  # noqa: BLE001
        logger.warning("Не удалось отредактировать сообщение админа: %s", exc)


@router.message()
async def fallback(message: Message) -> None:
    """Любой текст вне сценария — подсказываем меню."""
    await message.answer(
        "Чтобы начать, нажмите /start и выберите действие.", reply_markup=kb.main_menu()
    )