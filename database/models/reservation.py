from sqlalchemy import BigInteger, String, Integer, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime

from database.base import Base


class Reservation(Base):
    __tablename__ = "reservations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    parking_lot_id: Mapped[int] = mapped_column(Integer, nullable=False)
    spot_id: Mapped[int] = mapped_column(Integer, ForeignKey("parking_spots.id"), nullable=False)
    start_time: Mapped[str] = mapped_column(String(50), nullable=False)  # пока строка, потом datetime
    duration_hours: Mapped[int] = mapped_column(Integer, nullable=False)
    cost: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    status: Mapped[str] = mapped_column(String(20), default="active")  # active / cancelled
    end_time: Mapped[datetime] = mapped_column(nullable=True)

    created_at: Mapped[datetime] = mapped_column(server_default=func.now())