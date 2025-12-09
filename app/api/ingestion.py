"""
API endpoints for document ingestion
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.base import get_db
from app.services.ingestion_service import IngestionService
from app.schemas.ingestion import (
    IngestRequest,
    IngestResponse,
    IngestionStatusResponse,
)
from app.core.exceptions import DocumentNotFoundException
from app.core.logging import get_logger

router = APIRouter()
logger = get_logger(__name__)


@router.post("/ingest_document", response_model=IngestResponse, status_code=200)
async def ingest_document(
    request: IngestRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Ingest a document into the RAG pipeline
    
    This endpoint:
    1. Chunks the document into overlapping segments (500 tokens, 50 overlap)
    2. Generates embeddings for each chunk using Amazon Titan
    3. Stores chunks and embeddings in the database
    
    If the document has already been ingested, returns existing stats unless
    force=true is specified.
    
    **Example Request:**
    ```json
    {
      "document_id": 1,
      "force": false
    }
    ```
    
    **Example Response:**
    ```json
    {
      "document_id": 1,
      "status": "ingested",
      "num_chunks": 5,
      "total_tokens": 2300,
      "duration": 3.45
    }
    ```
    """
    try:
        service = IngestionService()
        result = await service.ingest_document(
            db=db,
            document_id=request.document_id,
            force=request.force,
        )
        
        return IngestResponse(**result)
        
    except DocumentNotFoundException as e:
        logger.error(
            "document_not_found",
            document_id=request.document_id,
        )
        raise HTTPException(status_code=404, detail=str(e))
    
    except Exception as e:
        logger.exception(
            "ingestion_failed",
            document_id=request.document_id,
            error=str(e),
        )
        raise HTTPException(
            status_code=500,
            detail=f"Failed to ingest document: {str(e)}"
        )


@router.get(
    "/ingestion_status/{document_id}",
    response_model=IngestionStatusResponse,
    status_code=200
)
async def get_ingestion_status(
    document_id: int,
    db: AsyncSession = Depends(get_db),
):
    """
    Check ingestion status for a document
    
    Returns whether a document has been ingested and chunk statistics.
    
    **Example Response:**
    ```json
    {
      "document_id": 1,
      "ingested": true,
      "num_chunks": 5,
      "total_tokens": 2300
    }
    ```
    """
    try:
        service = IngestionService()
        result = await service.get_ingestion_status(
            db=db,
            document_id=document_id,
        )
        
        return IngestionStatusResponse(**result)
        
    except DocumentNotFoundException as e:
        logger.error(
            "document_not_found",
            document_id=document_id,
        )
        raise HTTPException(status_code=404, detail=str(e))
    
    except Exception as e:
        logger.exception(
            "status_check_failed",
            document_id=document_id,
            error=str(e),
        )
        raise HTTPException(
            status_code=500,
            detail=f"Failed to check ingestion status: {str(e)}"
        )
