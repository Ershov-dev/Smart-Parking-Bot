from sqlalchemy import String, Integer, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from database.base import Base


class ParkingSpot(Base):
    __tablename__ = "parking_spots"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    parking_lot_id: Mapped[int] = mapped_column(Integer, ForeignKey("parking_lots.id"), nullable=False)
    spot_number: Mapped[str] = mapped_column(String(20), nullable=False)  # например "A-17"
    status: Mapped[str] = mapped_column(String(20), default="free")  # free, reserved, occupied

    def __repr__(self):
        return f"<Spot {self.spot_number} ({self.status}) in lot {self.parking_lot_id}>"