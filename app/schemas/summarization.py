"""
Pydantic schemas for document summarization
"""
from enum import Enum
from pydantic import BaseModel, Field


class SummaryType(str, Enum):
    """Types of summaries to generate"""
    BRIEF = "brief"
    DETAILED = "detailed"
    PATIENT_FRIENDLY = "patient_friendly"


class SummarizeRequest(BaseModel):
    """Request schema for summarization"""
    note_text: str = Field(..., min_length=1, description="SOAP note text to summarize")
    summary_type: SummaryType = Field(
        default=SummaryType.BRIEF,
        description="Type of summary to generate"
    )


class SummarizeResponse(BaseModel):
    """Response schema for summarization"""
    summary: str = Field(..., description="Generated summary")
    summary_type: str = Field(..., description="Type of summary generated")
    model: str = Field(..., description="Model used for generation")
    input_tokens: int = Field(..., description="Number of input tokens")
    output_tokens: int = Field(..., description="Number of output tokens")
    total_tokens: int = Field(..., description="Total tokens used")
    processing_time: float = Field(..., description="Processing time in seconds")
