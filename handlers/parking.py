from aiogram import Router, F
from aiogram.types import Message, CallbackQuery

from database.base import async_session
from database.models.parking_lot import ParkingLot
from keyboards.inline.parking import get_parking_list_keyboard, get_parking_detail_keyboard
from sqlalchemy import select


router = Router(name="parking_handler")


@router.message(F.text == "🅿️ Найти парковку")
async def find_parking(message: Message):
    async with async_session() as session:
        # Явно выбираем всю модель ParkingLot
        result = await session.execute(select(ParkingLot).order_by(ParkingLot.id))
        lots = result.scalars().all()

    if not lots:
        await message.answer("Парковки временно недоступны 😔")
        return

    await message.answer(
        "Доступные парковки:\n\nВыберите одну для подробностей:",
        reply_markup=get_parking_list_keyboard(lots)
    )


# Обработка выбора парковки
@router.callback_query(F.data.startswith("parking_"))
async def show_parking_detail(callback: CallbackQuery):
    parking_id = int(callback.data.split("_")[1])

    async with async_session() as session:
        parking = await session.get(ParkingLot, parking_id)

    if not parking:
        await callback.message.edit_text("Парковка не найдена 😔")
        await callback.answer()
        return

    text = (
        f"🅿️ <b>{parking.name}</b>\n"
        f"Адрес: {parking.address}\n"
        f"Всего мест: {parking.total_spots}\n"
        f"Свободно: <b>{parking.free_spots}</b>\n\n"
        f"{'Мест нет 😔' if parking.free_spots == 0 else 'Можно бронировать!'}"
    )

    await callback.message.edit_text(
        text,
        parse_mode="HTML",
        reply_markup=get_parking_detail_keyboard(parking.id, parking.free_spots)
    )
    await callback.answer()


# Кнопка назад
@router.callback_query(F.data == "back_to_list")
async def back_to_list(callback: CallbackQuery):
    async with async_session() as session:
        # Явно выбираем всю модель ParkingLot
        result = await session.execute(select(ParkingLot).order_by(ParkingLot.id))
        lots = result.scalars().all()

    await callback.message.edit_text(
        "Доступные парковки:\n\nВыберите одну для подробностей:",
        reply_markup=get_parking_list_keyboard(lots)
    )
    await callback.answer()
