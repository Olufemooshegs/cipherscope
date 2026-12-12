"""Finding model (M1 persistence)."""

import uuid
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.assessment import Assessment
    from app.models.scan import Scan


class Finding(Base):
    __tablename__ = "findings"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    scan_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("scans.id", ondelete="CASCADE"), index=True)
    
    rule_id: Mapped[str] = mapped_column(String(50), index=True)
    algorithm: Mapped[str] = mapped_column(String(100))
    algorithm_family: Mapped[str] = mapped_column(String(50))
    operation: Mapped[str] = mapped_column(String(50))
    file_path: Mapped[str] = mapped_column(String(1000))
    line_number: Mapped[int] = mapped_column(Integer)
    language: Mapped[str] = mapped_column(String(50))
    confidence: Mapped[str] = mapped_column(String(20))
    evidence: Mapped[str] = mapped_column(Text)

    scan: Mapped["Scan"] = relationship(back_populates="findings")
    assessment: Mapped["Assessment"] = relationship(back_populates="finding", cascade="all, delete-orphan", uselist=False)
