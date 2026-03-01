from aiogram.types import InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from database.models.parking_lot import ParkingLot


def get_parking_list_keyboard(lots: list[ParkingLot]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()

    for lot in lots:
        free_text = f"{lot.free_spots} свободно" if lot.free_spots > 0 else "полно"
        builder.button(
            text=f"🅿️ {lot.name} ({free_text})",
            callback_data=f"parking_{lot.id}"
        )

    builder.adjust(1)  # по одной кнопке в ряд
    return builder.as_markup()


def get_parking_detail_keyboard(parking_id: int, free_spots: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    if free_spots > 0:
        builder.button(text="📅 Забронировать место", callback_data=f"start_book_{parking_id}")
    builder.button(text="🔙 Назад к списку", callback_data="back_to_list")
    builder.adjust(1)
    return builder.as_markup()


def get_confirmation_keyboard(parking_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="✅ Подтвердить", callback_data=f"confirm_book_{parking_id}")
    builder.button(text="❌ Отмена", callback_data="cancel_book")
    builder.adjust(2)
    return builder.as_markup()


# Клавиатура для "Мои брони" (оставляем как была, но можно улучшить позже)
def get_user_bookings_keyboard(has_active: bool = False) -> InlineKeyboardMarkup | None:
    if not has_active:
        return None
    builder = InlineKeyboardBuilder()
    builder.button(text="❌ Отменить бронь", callback_data="cancel_user_book")
    builder.button(text="🔙 В главное меню", callback_data="back_to_main")
    builder.adjust(1)
    return builder.as_markup()