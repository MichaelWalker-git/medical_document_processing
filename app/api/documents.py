"""
Document API endpoints
"""
from typing import Annotated
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
import math

from app.db.base import get_db
from app.schemas.document import (
    DocumentCreate,
    DocumentUpdate,
    DocumentResponse,
    DocumentListResponse,
    DocumentDeleteResponse,
)
from app.services.document_service import DocumentService
from app.core.logging import get_logger

logger = get_logger(__name__)
router = APIRouter()


@router.post(
    "/documents",
    response_model=DocumentResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Documents"],
    summary="Create a new document",
    description="Create a new medical document (e.g., SOAP note)",
)
async def create_document(
    document: DocumentCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> DocumentResponse:
    """
    Create a new document
    
    Args:
        document: Document data
        db: Database session
        
    Returns:
        Created document
    """
    created_document = await DocumentService.create_document(db, document)
    return DocumentResponse.model_validate(created_document)


@router.get(
    "/documents",
    response_model=DocumentListResponse,
    status_code=status.HTTP_200_OK,
    tags=["Documents"],
    summary="List documents",
    description="Get a paginated list of documents with sorting options",
)
async def list_documents(
    db: Annotated[AsyncSession, Depends(get_db)],
    page: Annotated[int, Query(ge=1, description="Page number")] = 1,
    size: Annotated[int, Query(ge=1, le=100, description="Page size")] = 10,
    sort_by: Annotated[
        str,
        Query(description="Field to sort by")
    ] = "created_at",
    order: Annotated[
        str,
        Query(regex="^(asc|desc)$", description="Sort order")
    ] = "desc",
) -> DocumentListResponse:
    """
    List documents with pagination
    
    Args:
        db: Database session
        page: Page number (1-indexed)
        size: Number of items per page
        sort_by: Field to sort by
        order: Sort order (asc or desc)
        
    Returns:
        Paginated list of documents
    """
    # Calculate skip
    skip = (page - 1) * size
    
    # Get documents
    documents, total = await DocumentService.list_documents(
        db, skip=skip, limit=size, sort_by=sort_by, order=order
    )
    
    # Calculate total pages
    pages = math.ceil(total / size) if total > 0 else 0
    
    return DocumentListResponse(
        items=[DocumentResponse.model_validate(doc) for doc in documents],
        total=total,
        page=page,
        size=size,
        pages=pages,
    )


@router.get(
    "/documents/{document_id}",
    response_model=DocumentResponse,
    status_code=status.HTTP_200_OK,
    tags=["Documents"],
    summary="Get a document",
    description="Get a specific document by ID",
)
async def get_document(
    document_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> DocumentResponse:
    """
    Get a document by ID
    
    Args:
        document_id: Document ID
        db: Database session
        
    Returns:
        Document
    """
    document = await DocumentService.get_document(db, document_id)
    return DocumentResponse.model_validate(document)


@router.put(
    "/documents/{document_id}",
    response_model=DocumentResponse,
    status_code=status.HTTP_200_OK,
    tags=["Documents"],
    summary="Update a document",
    description="Update an existing document",
)
async def update_document(
    document_id: int,
    document_update: DocumentUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> DocumentResponse:
    """
    Update a document
    
    Args:
        document_id: Document ID
        document_update: Document update data
        db: Database session
        
    Returns:
        Updated document
    """
    updated_document = await DocumentService.update_document(
        db, document_id, document_update
    )
    return DocumentResponse.model_validate(updated_document)


@router.delete(
    "/documents/{document_id}",
    response_model=DocumentDeleteResponse,
    status_code=status.HTTP_200_OK,
    tags=["Documents"],
    summary="Delete a document",
    description="Delete a document and all its associated data (chunks, extractions)",
)
async def delete_document(
    document_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> DocumentDeleteResponse:
    """
    Delete a document
    
    Args:
        document_id: Document ID
        db: Database session
        
    Returns:
        Deletion confirmation
    """
    await DocumentService.delete_document(db, document_id)
    return DocumentDeleteResponse(
        message="Document deleted successfully",
        id=document_id,
    )
