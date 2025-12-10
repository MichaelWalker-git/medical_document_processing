"""
Pydantic schemas
"""
from app.schemas.document import DocumentCreate, DocumentResponse
from app.schemas.summarization import SummarizeRequest, SummarizeResponse
from app.schemas.ingestion import IngestRequest, IngestResponse
from app.schemas.rag import QuestionRequest, QuestionResponse
from app.schemas.extraction import (
    ExtractDocumentRequest,
    ExtractionResultSchema,
    BatchExtractionRequest,
    ExtractionStatusResponse,
)
from app.schemas.fhir import (
    FHIRConversionRequest,
    FHIRConversionResponse,
    DirectConversionRequest,
    FHIRResourceSummary,
    BundleSummaryResponse,
)

__all__ = [
    "DocumentCreate",
    "DocumentResponse",
    "SummarizeRequest",
    "SummarizeResponse",
    "IngestRequest",
    "IngestResponse",
    "QuestionRequest",
    "QuestionResponse",
    "ExtractDocumentRequest",
    "ExtractionResultSchema",
    "BatchExtractionRequest",
    "ExtractionStatusResponse",
    "FHIRConversionRequest",
    "FHIRConversionResponse",
    "DirectConversionRequest",
    "FHIRResourceSummary",
    "BundleSummaryResponse",
]
