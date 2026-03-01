from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase

# Путь к SQLite (в корне проекта)
DATABASE_URL = "sqlite+aiosqlite:///parking_bot.db"

engine = create_async_engine(DATABASE_URL, echo=False)  # echo=True для дебага

async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


class Base(DeclarativeBase):
    pass

async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)