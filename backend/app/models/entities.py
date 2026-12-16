from sqlalchemy import String, Float, Boolean, DateTime, ForeignKey, Text, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship
from datetime import datetime, timezone
from app.db.session import Base

def now(): return datetime.now(timezone.utc)
class User(Base):
    __tablename__="users"
    id: Mapped[int]=mapped_column(primary_key=True)
    email: Mapped[str]=mapped_column(String(255), unique=True, index=True)
    password_hash: Mapped[str]=mapped_column(String(255))
    role: Mapped[str]=mapped_column(String(30), default="engineer")
    created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True), default=now)
class Equipment(Base):
    __tablename__="equipment"
    id: Mapped[int]=mapped_column(primary_key=True)
    equipment_code: Mapped[str]=mapped_column(String(80), unique=True, index=True)
    name: Mapped[str]=mapped_column(String(160))
    category: Mapped[str]=mapped_column(String(100), default="Industrial equipment")
    location: Mapped[str]=mapped_column(String(160), default="Unassigned")
    manufacturer: Mapped[str]=mapped_column(String(120), default="Unknown")
    operating_hours: Mapped[float]=mapped_column(Float, default=0)
    status: Mapped[str]=mapped_column(String(30), default="online")
    created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True), default=now)
    sensors = relationship("Sensor", cascade="all, delete-orphan", back_populates="equipment")
class Sensor(Base):
    __tablename__="sensors"
    id: Mapped[int]=mapped_column(primary_key=True)
    equipment_id: Mapped[int]=mapped_column(ForeignKey("equipment.id"))
    name: Mapped[str]=mapped_column(String(100))
    sensor_type: Mapped[str]=mapped_column(String(80))
    unit: Mapped[str]=mapped_column(String(30), default="")
    min_value: Mapped[float|None]=mapped_column(Float, nullable=True)
    max_value: Mapped[float|None]=mapped_column(Float, nullable=True)
    active: Mapped[bool]=mapped_column(Boolean, default=True)
    equipment = relationship("Equipment", back_populates="sensors")
class Reading(Base):
    __tablename__="readings"
    id: Mapped[int]=mapped_column(primary_key=True)
    equipment_id: Mapped[int]=mapped_column(ForeignKey("equipment.id"), index=True)
    sensor_name: Mapped[str]=mapped_column(String(100), index=True)
    value: Mapped[float]=mapped_column(Float)
    unit: Mapped[str]=mapped_column(String(30), default="")
    timestamp: Mapped[datetime]=mapped_column(DateTime(timezone=True), default=now, index=True)
    source: Mapped[str]=mapped_column(String(30), default="manual")
    quality: Mapped[str]=mapped_column(String(30), default="valid")
class Prediction(Base):
    __tablename__="predictions"
    id: Mapped[int]=mapped_column(primary_key=True)
    equipment_id: Mapped[int]=mapped_column(ForeignKey("equipment.id"), index=True)
    risk: Mapped[float]=mapped_column(Float)
    label: Mapped[str]=mapped_column(String(80))
    model_version: Mapped[str]=mapped_column(String(80), default="baseline-v1")
    explanation: Mapped[str]=mapped_column(Text, default="")
    created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True), default=now)
class Anomaly(Base):
    __tablename__="anomalies"
    id: Mapped[int]=mapped_column(primary_key=True)
    equipment_id: Mapped[int]=mapped_column(ForeignKey("equipment.id"))
    sensor_name: Mapped[str]=mapped_column(String(100))
    score: Mapped[float]=mapped_column(Float)
    severity: Mapped[str]=mapped_column(String(30))
    observed_value: Mapped[float]=mapped_column(Float)
    details: Mapped[str]=mapped_column(Text, default="")
    created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True), default=now)
class MaintenanceTask(Base):
    __tablename__="maintenance_tasks"
    id: Mapped[int]=mapped_column(primary_key=True)
    equipment_id: Mapped[int]=mapped_column(ForeignKey("equipment.id"))
    title: Mapped[str]=mapped_column(String(180))
    priority: Mapped[str]=mapped_column(String(30), default="medium")
    status: Mapped[str]=mapped_column(String(30), default="open")
    rationale: Mapped[str]=mapped_column(Text, default="")
    resolution_notes: Mapped[str]=mapped_column(Text, default="")
    created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True), default=now)
class ModelRun(Base):
    __tablename__="model_runs"
    id: Mapped[int]=mapped_column(primary_key=True)
    name: Mapped[str]=mapped_column(String(120))
    algorithm: Mapped[str]=mapped_column(String(100))
    dataset: Mapped[str]=mapped_column(String(160))
    accuracy: Mapped[float]=mapped_column(Float)
    precision: Mapped[float]=mapped_column(Float)
    recall: Mapped[float]=mapped_column(Float)
    f1: Mapped[float]=mapped_column(Float)
    status: Mapped[str]=mapped_column(String(30), default="candidate")
    created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True), default=now)
