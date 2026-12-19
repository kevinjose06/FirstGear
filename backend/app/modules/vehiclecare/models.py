"""SQLAlchemy models owned by the vehiclecare module."""

from datetime import date, datetime

from sqlalchemy import Column, Date, DateTime, Float, ForeignKey, Integer, String, Text

from app.core.db import Base


class VehicleDocument(Base):
    __tablename__ = "vehicle_documents"

    id = Column(Integer, primary_key=True, index=True)
    vehicle_id = Column(Integer, ForeignKey("vehicles.id"), nullable=False, index=True)
    kind = Column(String(24), nullable=False)  # insurance | puc | rc | fitness
    number = Column(String(64), nullable=True)
    issued_on = Column(Date, nullable=True)
    expires_on = Column(Date, nullable=False, index=True)
    cost = Column(Integer, nullable=False, default=0)
    file_path = Column(String(255), nullable=True)


class ServiceRecord(Base):
    __tablename__ = "service_records"

    id = Column(Integer, primary_key=True, index=True)
    vehicle_id = Column(Integer, ForeignKey("vehicles.id"), nullable=False, index=True)
    kind = Column(String(32), nullable=False)  # periodic_service | repair | tyre | clutch
    done_on = Column(Date, nullable=False, default=date.today)
    odometer = Column(Integer, nullable=False, default=0)
    cost = Column(Integer, nullable=False, default=0)
    next_due_on = Column(Date, nullable=True)
    next_due_odometer = Column(Integer, nullable=True)
    notes = Column(Text, nullable=True)


class FuelLog(Base):
    __tablename__ = "fuel_logs"

    id = Column(Integer, primary_key=True, index=True)
    vehicle_id = Column(Integer, ForeignKey("vehicles.id"), nullable=False, index=True)
    litres = Column(Float, nullable=False)
    amount = Column(Integer, nullable=False)
    odometer = Column(Integer, nullable=False, default=0)
    filled_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    filled_by_instructor_id = Column(Integer, ForeignKey("instructors.id"), nullable=True)
