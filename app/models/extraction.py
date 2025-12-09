"""
Extraction model for structured data
"""
from datetime import datetime
from typing import TYPE_CHECKING, Any
from sqlalchemy import String, Text, DateTime, Integer, ForeignKey, Float
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func
from sqlalchemy.dialects.postgresql import JSONB

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.document import Document


class Extraction(Base):
    """
    Extraction model for structured data from documents
    
    Stores extracted structured information with confidence scores and flags
    """
    __tablename__ = "extractions"
    
    # Primary key
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    
    # Foreign key
    document_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("documents.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    
    # Extraction type
    extraction_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="structured",
        index=True
    )  # structured, summary, fhir
    
    # Extracted data (stored as JSONB for flexibility)
    data: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    
    # Confidence and quality
    confidence: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    flags: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    
    # Processing metadata
    model_used: Mapped[str | None] = mapped_column(String(100), nullable=True)
    processing_time: Mapped[float | None] = mapped_column(Float, nullable=True)  # seconds
    token_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    
    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )
    
    # Relationships
    document: Mapped["Document"] = relationship(
        "Document",
        back_populates="extractions"
    )
    
    def __repr__(self) -> str:
        return f"<Extraction(id={self.id}, type='{self.extraction_type}', confidence={self.confidence})>"
