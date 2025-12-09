"""
Pydantic schemas for RAG Q&A
"""
from pydantic import BaseModel, Field
from typing import List, Optional


class QuestionRequest(BaseModel):
    """Request to answer a question"""
    question: str = Field(..., description="Question to answer", min_length=1)
    top_k: int = Field(
        default=5,
        description="Number of chunks to retrieve",
        ge=1,
        le=20,
    )
    document_id: Optional[int] = Field(
        None,
        description="Optional document ID to restrict search to a specific document"
    )


class Source(BaseModel):
    """Information about a source chunk"""
    document_id: int
    chunk_id: int
    chunk_index: int
    content: str = Field(..., description="Preview of the source content")
    similarity_score: float = Field(..., description="Similarity score (0-1)")


class QuestionResponse(BaseModel):
    """Response to a question"""
    answer: str = Field(..., description="Generated answer")
    sources: List[Source] = Field(..., description="Source chunks used")
    num_sources: int = Field(..., description="Number of sources retrieved")
    confidence: float = Field(
        ...,
        description="Confidence score based on top source similarity (0-1)"
    )
    duration: float = Field(..., description="Processing time in seconds")
