from datetime import datetime, timezone
from sqlalchemy import String, Text, Float, Integer, DateTime, ForeignKey, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

class Base(DeclarativeBase): pass

def now(): return datetime.now(timezone.utc)

class Company(Base):
    __tablename__="companies"
    __table_args__=(UniqueConstraint("sheet_row_id", name="uq_sheet_row"),)
    id:Mapped[int]=mapped_column(primary_key=True)
    sheet_row_id:Mapped[str]=mapped_column(String(200), index=True)
    name:Mapped[str]=mapped_column(String(300))
    website:Mapped[str|None]=mapped_column(String(500), nullable=True)
    status:Mapped[str]=mapped_column(String(50), default="pending")
    created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True), default=now)
    updated_at:Mapped[datetime]=mapped_column(DateTime(timezone=True), default=now, onupdate=now)
    signals:Mapped[list["Signal"]]=relationship(back_populates="company", cascade="all,delete-orphan")
    verdict:Mapped["Verdict|None"]=relationship(back_populates="company", cascade="all,delete-orphan", uselist=False)

class Signal(Base):
    __tablename__="signals"
    id:Mapped[int]=mapped_column(primary_key=True)
    company_id:Mapped[int]=mapped_column(ForeignKey("companies.id"))
    kind:Mapped[str]=mapped_column(String(80))
    source_url:Mapped[str]=mapped_column(String(1000))
    method:Mapped[str]=mapped_column(String(80))
    ok:Mapped[int]=mapped_column(Integer, default=1)
    content:Mapped[str]=mapped_column(Text, default="")
    fetched_at:Mapped[datetime]=mapped_column(DateTime(timezone=True), default=now)
    company:Mapped[Company]=relationship(back_populates="signals")

class Verdict(Base):
    __tablename__="verdicts"
    id:Mapped[int]=mapped_column(primary_key=True)
    company_id:Mapped[int]=mapped_column(ForeignKey("companies.id"), unique=True)
    fit:Mapped[str]=mapped_column(String(30))
    confidence:Mapped[float]=mapped_column(Float)
    evidence:Mapped[str]=mapped_column(Text)
    follow_up:Mapped[str]=mapped_column(Text)
    model:Mapped[str]=mapped_column(String(120), default="heuristic-fallback")
    created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True), default=now)
    company:Mapped[Company]=relationship(back_populates="verdict")
