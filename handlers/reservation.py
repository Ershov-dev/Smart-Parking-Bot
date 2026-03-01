from aiogram import Router, F
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from aiogram.utils.keyboard import InlineKeyboardBuilder
from datetime import datetime, timedelta
from database.base import async_session
from database.models.parking_lot import ParkingLot
from database.models.reservation import Reservation
from database.models.spot import ParkingSpot
from keyboards.inline.parking import get_confirmation_keyboard, get_parking_detail_keyboard
from keyboards.reply import get_main_menu_keyboard
from sqlalchemy import select, func
from states.booking import BookingStates

router = Router(name="reservation_handler")

@router.callback_query(F.data.startswith("start_book_"))
async def start_booking(callback: CallbackQuery, state: FSMContext):
    parking_id = int(callback.data.split("_")[-1])
    await state.update_data(parking_id=parking_id)
    async with async_session() as session:
        parking = await session.get(ParkingLot, parking_id)
    if not parking or parking.free_spots <= 0:
        await callback.message.edit_text("Мест нет 😔 Попробуйте позже.", reply_markup=get_parking_detail_keyboard(parking_id, parking.free_spots))
        await callback.answer()
        return
    await callback.message.edit_text(
        f"Бронирование на <b>{parking.name}</b>\n\nВведите дату и время начала (формат: ДД.ММ.ГГГГ ЧЧ:ММ)\nПример: 06.02.2026 14:00",
        parse_mode="HTML",
    )
    await state.set_state(BookingStates.waiting_for_date_time)
    await callback.answer()

@router.message(BookingStates.waiting_for_date_time)
async def process_date_time(message: Message, state: FSMContext):
    try:
        start_str = message.text.strip()
        start_dt = datetime.strptime(start_str, "%d.%m.%Y %H:%M")

        if start_dt <= datetime.now():
            await message.answer("Дата и время должны быть в будущем! Попробуйте снова.")
            return

        await state.update_data(start_time=start_str)
        await message.answer("Сколько часов планируете парковаться? (введите число, например: 3)")
        await state.set_state(BookingStates.waiting_for_duration)

    except ValueError:
        await message.answer("Неверный формат даты и времени.\nИспользуйте: ДД.ММ.ГГГГ ЧЧ:ММ\nПример: 08.02.2026 14:00")

@router.message(BookingStates.waiting_for_duration)
async def process_duration(message: Message, state: FSMContext):
    if not message.text.isdigit() or int(message.text) < 1:
        await message.answer("Введите положительное число часов.")
        return
    data = await state.get_data()
    parking_id = data["parking_id"]
    async with async_session() as session:
        parking = await session.get(ParkingLot, parking_id)
    duration = int(message.text)
    cost = max(0, (duration - 2) * 100)
    start_dt = datetime.strptime(data["start_time"], "%d.%m.%Y %H:%M")
    end_dt = start_dt + timedelta(hours=duration)
    end_time_str = end_dt.strftime("%d.%m.%Y %H:%M")
    confirm_text = f"Подтвердите бронь:\n\n🅿️ <b>{parking.name}</b>\nНачало: {data['start_time']} \nОкончание: {end_time_str} \nДлительность: {duration} ч\nСтоимость: <b>{cost} ₽</b>\n\nПосле подтверждения место будет зарезервировано."
    await message.answer(confirm_text, parse_mode="HTML", reply_markup=get_confirmation_keyboard(parking_id))
    await state.update_data(duration=duration, cost=cost)
    await state.set_state(BookingStates.waiting_for_confirmation)

@router.callback_query(F.data.startswith("confirm_book_"))
async def confirm_booking(callback: CallbackQuery, state: FSMContext):
    parking_id = int(callback.data.split("_")[-1])
    data = await state.get_data()
    # Проверка на максимум 3 активные брони
    async with async_session() as session:
        active_count = await session.execute(
            select(func.count(Reservation.id))
            .where(Reservation.user_id == callback.from_user.id, Reservation.status == "active")
        )
        if active_count.scalar_one() >= 3:
            builder = InlineKeyboardBuilder()
            builder.button(text="🔙 Главное меню", callback_data="back_to_main")

            await callback.message.edit_text(
                "У вас уже 3 активные брони 😔\n"
                "Максимум 3 на пользователя.\n"
                "Отмените одну из существующих, чтобы создать новую.",
                reply_markup=builder.as_markup()
            )
            await state.clear()
            await callback.answer()
            return
    start_dt = datetime.strptime(data["start_time"], "%d.%m.%Y %H:%M")
    end_dt = start_dt + timedelta(hours=data["duration"])
    end_time_str = end_dt.strftime("%d.%m.%Y %H:%M")

    async with async_session() as session:
        async with session.begin():
            spot_result = await session.execute(select(ParkingSpot).where(ParkingSpot.parking_lot_id == parking_id, ParkingSpot.status == "free").limit(1))
            spot = spot_result.scalars().first()
            if not spot:
                await callback.message.edit_text("К сожалению, все места заняты 😔 Попробуйте позже.")
                await state.clear()
                await callback.answer()
                return
            spot.status = "reserved"
            parking = await session.get(ParkingLot, parking_id)
            new_reservation = Reservation(user_id=callback.from_user.id, parking_lot_id=parking_id, spot_id=spot.id, start_time=data["start_time"], end_time=end_dt, duration_hours=data["duration"], cost=data["cost"], status="active")
            session.add(new_reservation)
            parking.free_spots -= 1
        await session.commit()
    builder = InlineKeyboardBuilder()
    builder.button(text="🔙 Главное меню", callback_data="back_to_main")
    await callback.message.edit_text(
        f"✅ Бронь успешно подтверждена!\n\nПарковка: <b>{parking.name}</b>\nВаше место: <b>{spot.spot_number}</b>\nНачало: {data['start_time']}\nОкончание: {end_time_str} \nДлительность: {data['duration']} ч\nСтоимость: {data['cost']} ₽\n\nПриезжайте вовремя — место зарезервировано!",
        parse_mode="HTML",
        reply_markup=builder.as_markup()
    )
    await state.clear()
    await callback.answer("Бронь создана!")

@router.callback_query(F.data == "cancel_book")
async def cancel_booking(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    if "parking_id" in data:
        async with async_session() as session:
            parking = await session.get(ParkingLot, data["parking_id"])
            if parking:
                parking.free_spots += 1
                await session.commit()
    await callback.message.edit_text("❌ Бронирование отменено.")
    await state.clear()
    await callback.answer()

@router.callback_query(F.data.startswith("cancel_res_"))
async def cancel_reservation(callback: CallbackQuery):
    res_id = int(callback.data.split("_")[2])
    async with async_session() as session:
        async with session.begin():
            reservation = await session.get(Reservation, res_id)
            if not reservation or reservation.user_id != callback.from_user.id:
                await callback.answer("Это не ваша бронь или она уже отменена")
                return
            spot = await session.get(ParkingSpot, reservation.spot_id)
            if spot:
                spot.status = "free"
            parking = await session.get(ParkingLot, reservation.parking_lot_id)
            if parking:
                parking.free_spots += 1
            reservation.status = "cancelled"
        await session.commit()
    await callback.message.edit_text("❌ Бронь успешно отменена!\n\nМесто снова доступно для бронирования.", parse_mode="HTML")
    await callback.answer("Отменено")

@router.callback_query(F.data.startswith("confirm_cancel_"))
async def ask_confirm_cancel(callback: CallbackQuery):
    res_id = int(callback.data.split("_")[2])
    builder = InlineKeyboardBuilder()
    builder.button(text="✅ Да, отменить", callback_data=f"do_cancel_{res_id}")
    builder.button(text="❌ Нет, оставить", callback_data="cancel_cancel")
    builder.adjust(2)
    await callback.message.edit_reply_markup(reply_markup=builder.as_markup())
    await callback.answer()

@router.callback_query(F.data.startswith("do_cancel_"))
async def do_cancel_reservation(callback: CallbackQuery):
    res_id = int(callback.data.split("_")[2])
    async with async_session() as session:
        async with session.begin():
            reservation = await session.get(Reservation, res_id)
            if not reservation or reservation.user_id != callback.from_user.id or reservation.status != "active":
                await callback.answer("Бронь уже отменена или не ваша")
                return
            spot = await session.get(ParkingSpot, reservation.spot_id)
            if spot:
                spot.status = "free"
            parking = await session.get(ParkingLot, reservation.parking_lot_id)
            if parking:
                parking.free_spots += 1
            reservation.status = "cancelled"
        await session.commit()
    builder = InlineKeyboardBuilder()
    builder.button(text="🔙 Главное меню", callback_data="back_to_main")
    await callback.message.edit_text("❌ Бронь успешно отменена!\n\nМесто снова доступно для бронирования.", parse_mode="HTML", reply_markup=builder.as_markup())
    await callback.answer("Отменено")

@router.callback_query(F.data == "cancel_cancel")
async def cancel_cancel(callback: CallbackQuery):
    builder = InlineKeyboardBuilder()
    builder.button(text="🔙 Главное меню", callback_data="back_to_main")

    await callback.message.edit_text(
        "Отмена отменена — бронь сохранена!",
        reply_markup=builder.as_markup()
    )
    await callback.answer()

@router.callback_query(F.data == "back_to_main")
async def back_to_main(callback: CallbackQuery):
    await callback.message.answer(
        "Главное меню 👇",
        reply_markup=get_main_menu_keyboard()
    )
    await callback.answer()
