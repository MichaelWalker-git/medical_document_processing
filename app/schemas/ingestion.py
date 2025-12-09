"""
Pydantic schemas for document ingestion
"""
from pydantic import BaseModel, Field
from typing import Optional


class IngestRequest(BaseModel):
    """Request to ingest a document"""
    document_id: int = Field(..., description="ID of document to ingest")
    force: bool = Field(
        default=False,
        description="Force re-ingestion even if already processed"
    )


class IngestResponse(BaseModel):
    """Response from document ingestion"""
    document_id: int
    status: str = Field(
        ...,
        description="Status: 'ingested', 'already_ingested', or 'no_content'"
    )
    num_chunks: int = Field(..., description="Number of chunks created")
    total_tokens: Optional[int] = Field(
        None,
        description="Total tokens across all chunks"
    )
    duration: float = Field(..., description="Processing time in seconds")


class IngestionStatusResponse(BaseModel):
    """Status of document ingestion"""
    document_id: int
    ingested: bool = Field(..., description="Whether document has been ingested")
    num_chunks: int = Field(..., description="Number of chunks (0 if not ingested)")
    total_tokens: Optional[int] = Field(
        None,
        description="Total tokens (null if not ingested)"
    )
