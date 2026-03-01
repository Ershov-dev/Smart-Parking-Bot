import asyncio
import logging
import sys

# Фикс для Windows
if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

from database.base import init_db
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger
from datetime import datetime

from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage

from config import BOT_TOKEN
from middlewares.throttling import ThrottlingMiddleware
from handlers.start import router as start_router
from handlers.parking import router as parking_router
from handlers.reservation import router as reservation_router

from database.base import async_session
from database.models.parking_lot import ParkingLot
from database.models.spot import ParkingSpot
from database.models.reservation import Reservation
from sqlalchemy import select

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)

logging.getLogger('apscheduler').setLevel(logging.WARNING)

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher(storage=MemoryStorage())

dp.message.middleware(ThrottlingMiddleware(rate_limit=1.0))
dp.include_router(start_router)
dp.include_router(parking_router)
dp.include_router(reservation_router)

# APScheduler для авто-отмены просроченных броней
scheduler = AsyncIOScheduler()

async def check_expired_reservations():
    async with async_session() as session:
        now = datetime.now()

        result = await session.execute(
            select(Reservation).where(Reservation.status == "active")
        )
        reservations = result.scalars().all()

        for res in reservations:
            start_dt = datetime.strptime(res.start_time, "%d.%m.%Y %H:%M")
            if start_dt < now:
                res.status = "cancelled"

                spot = await session.get(ParkingSpot, res.spot_id)
                if spot:
                    spot.status = "free"

                parking = await session.get(ParkingLot, res.parking_lot_id)
                if parking:
                    parking.free_spots += 1

                await session.commit()

scheduler.add_job(check_expired_reservations, IntervalTrigger(minutes=5))

async def main():
    await init_db()
    scheduler.start()
    await dp.start_polling(bot, drop_pending_updates=True)

if __name__ == "__main__":
    asyncio.run(main())