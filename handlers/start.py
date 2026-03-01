from aiogram import Router, F
from aiogram.filters import CommandStart
from aiogram.types import Message, CallbackQuery
from aiogram.utils.keyboard import InlineKeyboardBuilder

from database.base import async_session
from database.models.spot import ParkingSpot
from database.models.parking_lot import ParkingLot
from database.models.reservation import Reservation
from database.models.user import User

from keyboards.reply import get_main_menu_keyboard
from keyboards.inline.parking import get_parking_detail_keyboard
from sqlalchemy import select
from datetime import datetime

router = Router(name="start_handler")

@router.message(CommandStart())
async def cmd_start(message: Message):
    user_id = message.from_user.id
    full_name = message.from_user.full_name
    username = message.from_user.username

    async with async_session() as session:
        async with session.begin():
            # Проверяем, есть ли уже пользователь
            existing_user = await session.get(User, user_id)
            if not existing_user:
                new_user = User(
                    id=user_id,
                    full_name=full_name,
                    username=username
                )
                session.add(new_user)
                await session.commit()
                print(f"Новый пользователь зарегистрирован: {full_name} ({user_id})")
            else:
                print(f"Существующий пользователь: {full_name} ({user_id})")

    await message.answer(
        "Добро пожаловать в <b>Smart Parking Bot</b> 🚗\n\n"
        "Здесь ты можешь:\n"
        "• найти свободные места\n"
        "• забронировать место\n"
        "• управлять сессией и историей\n\n"
        "Выбери действие на клавиатуре 👇",
        reply_markup=get_main_menu_keyboard(),
        parse_mode="HTML"
    )


@router.message(F.text == "📅 Мои брони")
async def my_bookings(message: Message):
    user_id = message.from_user.id

    async with async_session() as session:
        # Шаг 1: Находим все активные брони пользователя
        result = await session.execute(
            select(Reservation)
            .where(Reservation.user_id == user_id, Reservation.status == "active")
            .order_by(Reservation.created_at.desc())
        )
        reservations = result.scalars().all()

        # Шаг 2: Проверяем и отменяем просроченные брони
        now = datetime.now()
        updated = False

        for res in reservations:
            start_dt = datetime.strptime(res.start_time, "%d.%m.%Y %H:%M")
            if start_dt < now:
                # Просрочена — отменяем
                res.status = "cancelled"

                # Возвращаем место
                spot = await session.get(ParkingSpot, res.spot_id)
                if spot:
                    spot.status = "free"

                parking = await session.get(ParkingLot, res.parking_lot_id)
                if parking:
                    parking.free_spots += 1

                updated = True

        # Если были изменения — сохраняем
        if updated:
            await session.commit()

        # Шаг 3: Перезагружаем список активных броней (после отмены)
        result = await session.execute(
            select(Reservation)
            .where(Reservation.user_id == user_id, Reservation.status == "active")
            .order_by(Reservation.created_at.desc())
        )
        reservations = result.scalars().all()

    if not reservations:
        await message.answer(
            "У вас пока нет активных броней 🚗\n\n"
            "Забронируйте место через «Найти парковку»!",
            reply_markup=get_main_menu_keyboard()
        )
        return

    text = "Ваши активные брони:\n\n"
    builder = InlineKeyboardBuilder()

    for res in reservations:
        async with async_session() as s:
            parking = await s.get(ParkingLot, res.parking_lot_id)
            spot = await s.get(ParkingSpot, res.spot_id)

        end_time_display = res.end_time.strftime("%d.%m.%Y %H:%M") if res.end_time else "Не указано"

        text += (
            f"🅿️ <b>{parking.name}</b>\n"
            f"Место: <b>{spot.spot_number if spot else 'Не назначено'}</b>\n"
            f"Начало: {res.start_time}\n"
            f"Окончание: <b>{end_time_display}</b>\n"
            f"Длительность: {res.duration_hours} ч\n"
            f"Стоимость: {res.cost} ₽\n\n"
        )

        button_text = f"❌ Отменить: {parking.name}, место {spot.spot_number}"
        builder.button(text=button_text, callback_data=f"confirm_cancel_{res.id}")

    builder.adjust(1)

    # Статистика (если уже добавил)
    total_bookings = len(reservations)
    total_cost = sum(res.cost for res in reservations)
    text += (
        f"\n<b>Статистика:</b>\n"
        f"Всего активных броней: {total_bookings}\n"
        f"Общая стоимость: {total_cost} ₽"
    )

    await message.answer(text, parse_mode="HTML", reply_markup=builder.as_markup())

# Заглушки для остальных кнопок меню
@router.message(F.text.in_({"🚪 Активная сессия", "📊 История", "💳 Абонементы"}))
async def placeholder(message: Message):
    await message.answer(
        f"Функция «{message.text}» в разработке 🚧\n\n"
        "Скоро здесь будет полноценная логика!",
        reply_markup=get_main_menu_keyboard()
    )
