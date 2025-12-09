"""
Pydantic schemas for Document model
"""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field, ConfigDict


class DocumentBase(BaseModel):
    """Base document schema"""
    title: str = Field(..., min_length=1, max_length=255, description="Document title")
    content: str = Field(..., min_length=1, description="Document content (SOAP note text)")
    source: Optional[str] = Field(None, max_length=255, description="Source of the document")
    document_type: str = Field(default="soap_note", max_length=50, description="Type of document")
    patient_id: Optional[str] = Field(None, max_length=100, description="Patient identifier")
    encounter_date: Optional[datetime] = Field(None, description="Date of encounter")


class DocumentCreate(DocumentBase):
    """Schema for creating a document"""
    pass


class DocumentUpdate(BaseModel):
    """Schema for updating a document"""
    title: Optional[str] = Field(None, min_length=1, max_length=255)
    content: Optional[str] = Field(None, min_length=1)
    source: Optional[str] = Field(None, max_length=255)
    document_type: Optional[str] = Field(None, max_length=50)
    patient_id: Optional[str] = Field(None, max_length=100)
    encounter_date: Optional[datetime] = None


class DocumentResponse(DocumentBase):
    """Schema for document response"""
    id: int
    created_at: datetime
    updated_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


class DocumentListResponse(BaseModel):
    """Schema for paginated document list response"""
    items: list[DocumentResponse]
    total: int
    page: int
    size: int
    pages: int


class DocumentDeleteResponse(BaseModel):
    """Schema for document deletion response"""
    message: str
    id: int
