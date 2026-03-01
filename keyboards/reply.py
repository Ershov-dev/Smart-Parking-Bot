from aiogram.types import ReplyKeyboardMarkup, KeyboardButton


def get_main_menu_keyboard() -> ReplyKeyboardMarkup:
    buttons = [
        [KeyboardButton(text="🅿️ Найти парковку"), KeyboardButton(text="📅 Мои брони")],
        [KeyboardButton(text="🚪 Активная сессия"), KeyboardButton(text="📊 История")],
        [KeyboardButton(text="💳 Абонементы")],
    ]
    return ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True)