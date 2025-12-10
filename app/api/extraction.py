"""
API endpoints for structured data extraction
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.base import get_db
from app.services.extraction_service import get_extraction_service
from app.schemas.extraction import (
    ExtractDocumentRequest,
    ExtractionResultSchema,
    BatchExtractionRequest,
    ExtractionStatusResponse,
)
from app.core.logging import get_logger

logger = get_logger(__name__)

router = APIRouter(prefix="/extraction", tags=["extraction"])


@router.post("/extract", response_model=ExtractionResultSchema)
async def extract_document(
    request: ExtractDocumentRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Extract structured data from a medical document
    
    This endpoint performs:
    1. OCR error correction
    2. Patient information extraction
    3. Clinical data parsing (vitals, diagnoses, medications)
    4. Optional medical code enrichment (ICD-10, RxNorm)
    5. Data quality flagging
    6. Confidence scoring
    
    **Example Request:**
    ```json
    {
        "document_id": 2,
        "force_refresh": false,
        "enrich_codes": true
    }
    ```
    
    **Example Response:**
    ```json
    {
        "document_id": 2,
        "patient": {
            "patient_id": "PATIENT-001",
            "patient_id_confidence": 1.0
        },
        "vitals": {
            "blood_pressure": {
                "value": {"systolic": 128, "diastolic": 82},
                "unit": "mmHg",
                "confidence": 0.95
            }
        },
        "diagnoses": [...],
        "medications": [],
        "quality_flags": ["MISSING_VITAL_SIGNS"],
        "overall_confidence": 0.88
    }
    ```
    """
    try:
        logger.info(
            "extract_document_request",
            document_id=request.document_id,
            force_refresh=request.force_refresh,
        )
        
        extraction_service = get_extraction_service()
        
        result = await extraction_service.extract_document(
            db=db,
            document_id=request.document_id,
            force_refresh=request.force_refresh,
            enrich_codes=request.enrich_codes,
        )
        
        return result
        
    except Exception as e:
        logger.error(
            "extract_document_error",
            document_id=request.document_id,
            error=str(e),
        )
        raise HTTPException(
            status_code=500,
            detail=f"Failed to extract document: {str(e)}"
        )


@router.post("/extract_batch", response_model=list[ExtractionResultSchema])
async def extract_documents_batch(
    request: BatchExtractionRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Extract structured data from multiple documents in batch
    
    Processes multiple documents sequentially. Failed extractions are logged
    but don't stop the batch process.
    
    **Example Request:**
    ```json
    {
        "document_ids": [1, 2, 3, 4, 5],
        "force_refresh": false,
        "enrich_codes": true
    }
    ```
    
    **Returns:** List of extraction results
    """
    try:
        logger.info(
            "extract_batch_request",
            num_documents=len(request.document_ids),
        )
        
        extraction_service = get_extraction_service()
        
        results = await extraction_service.extract_documents_batch(
            db=db,
            document_ids=request.document_ids,
            force_refresh=request.force_refresh,
            enrich_codes=request.enrich_codes,
        )
        
        logger.info(
            "extract_batch_completed",
            requested=len(request.document_ids),
            successful=len(results),
        )
        
        return results
        
    except Exception as e:
        logger.error(
            "extract_batch_error",
            error=str(e),
        )
        raise HTTPException(
            status_code=500,
            detail=f"Failed to extract batch: {str(e)}"
        )


@router.get("/{document_id}", response_model=ExtractionResultSchema)
async def get_extraction(
    document_id: int,
    db: AsyncSession = Depends(get_db),
):
    """
    Get existing extraction result for a document
    
    Returns cached extraction if available. If not found, suggests using
    POST /extraction/extract to create a new extraction.
    
    **Path Parameters:**
    - document_id: Document ID
    
    **Returns:** Extraction result if exists
    **Raises:** 404 if no extraction found
    """
    try:
        extraction_service = get_extraction_service()
        
        # Try to get existing extraction (without force_refresh)
        result = await extraction_service.extract_document(
            db=db,
            document_id=document_id,
            force_refresh=False,
            enrich_codes=False,  # Don't re-enrich
        )
        
        return result
        
    except Exception as e:
        logger.error(
            "get_extraction_error",
            document_id=document_id,
            error=str(e),
        )
        raise HTTPException(
            status_code=404,
            detail=f"Extraction not found for document {document_id}. Use POST /extraction/extract to create one."
        )


@router.get("/quality_flags/definitions")
async def get_quality_flag_definitions():
    """
    Get definitions of all data quality flags
    
    Returns a dictionary mapping flag codes to their descriptions.
    
    **Example Response:**
    ```json
    {
        "OCR_ERRORS": "OCR corrections were applied",
        "VAGUE_MEDICATION": "Generic medication terms detected",
        "PROVISIONAL_DIAGNOSIS": "Provisional or uncertain diagnoses detected",
        ...
    }
    ```
    """
    from app.services.extraction_service import ExtractionService
    
    return {
        "quality_flags": ExtractionService.QUALITY_FLAGS,
        "description": "Data quality flags indicate potential issues or areas requiring human review"
    }
