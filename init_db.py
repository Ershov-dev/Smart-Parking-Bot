import asyncio
from sqlalchemy import select, func

from database.base import async_session, init_db
from database.models.parking_lot import ParkingLot
from database.models.spot import ParkingSpot


async def seed_data():
    await init_db()

    async with async_session() as session:
        async with session.begin():
            # Проверяем парковки (правильный ORM-способ)
            count = await session.execute(
                select(func.count()).select_from(ParkingLot)
            )
            if count.scalar() > 0:
                print("Парковки уже существуют — пропускаем создание")
            else:
                print("Создаём начальные парковки...")
                lots = [
                    ParkingLot(name="ТЦ Европа", address="ул. Ленина, 15", total_spots=250, free_spots=250),
                    ParkingLot(name="БЦ Горизонт", address="пр. Победы, 88", total_spots=150, free_spots=150),
                    ParkingLot(name="ТЦ Мегаполис", address="ш. Энтузиастов, 10", total_spots=400, free_spots=400),
                ]
                session.add_all(lots)
                await session.flush()  # ← обязательно: присваиваем ID

            # Проверяем места
            count = await session.execute(
                select(func.count()).select_from(ParkingSpot)
            )
            if count.scalar() > 0:
                print("Места уже созданы — пропускаем генерацию")
                return

            print("Генерируем парковочные места...")
            lots_result = await session.execute(select(ParkingLot))
            for lot in lots_result.scalars():
                zone = "A" if lot.id == 1 else "B" if lot.id == 2 else "C"
                for i in range(1, lot.total_spots + 1):
                    spot = ParkingSpot(
                        parking_lot_id=lot.id,
                        spot_number=f"{zone}-{i:03d}",
                        status="free"
                    )
                    session.add(spot)

        await session.commit()
        print("Инициализация завершена! Парковки и места успешно созданы.")


async def main():
    await seed_data()


if __name__ == "__main__":
    asyncio.run(main())