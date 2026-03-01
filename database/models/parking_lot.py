from sqlalchemy import String, Integer
from sqlalchemy.orm import Mapped, mapped_column

from database.base import Base


class ParkingLot(Base):
    __tablename__ = "parking_lots"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    address: Mapped[str] = mapped_column(String(200), nullable=False)
    total_spots: Mapped[int] = mapped_column(Integer, nullable=False)
    free_spots: Mapped[int] = mapped_column(Integer, nullable=False)

    def __repr__(self):
        return f"<ParkingLot {self.name} ({self.free_spots}/{self.total_spots})>"