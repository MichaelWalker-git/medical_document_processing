"""
FHIR conversion API endpoints
"""
import logging
from typing import Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.base import get_db
from app.models.extraction import Extraction
from app.models.document import Document
from app.schemas.fhir import (
    FHIRConversionRequest,
    FHIRConversionResponse,
    DirectConversionRequest
)
from app.schemas.extraction import ExtractionResultSchema
from app.services.fhir_service import FHIRConversionService
from app.services.extraction_service import ExtractionService
from sqlalchemy import select, desc

router = APIRouter(prefix="/fhir", tags=["FHIR Conversion"])
logger = logging.getLogger(__name__)

# Root-level router for /to_fhir endpoint (test compatibility)
from fastapi import APIRouter as RootAPIRouter
root_router = RootAPIRouter(tags=["FHIR Conversion"])


@root_router.post(
    "/to_fhir",
    status_code=status.HTTP_200_OK,
    summary="Convert extraction to FHIR (simple)",
    description="Directly convert extraction result to FHIR R4 Bundle"
)
async def simple_to_fhir(extraction: ExtractionResultSchema):
    """
    Simple FHIR conversion endpoint for test compatibility
    
    Accepts extraction result directly and returns FHIR bundle
    """
    try:
        fhir_service = FHIRConversionService()
        bundle = fhir_service.convert_to_fhir_bundle(
            extraction=extraction,
            bundle_type="collection",
            validate=False
        )
        return bundle
    except Exception as e:
        logger.error(f"Simple FHIR conversion failed: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"FHIR conversion failed: {str(e)}"
        )


@router.post(
    "/convert",
    response_model=FHIRConversionResponse,
    status_code=status.HTTP_200_OK,
    summary="Convert extraction to FHIR",
    description="Convert an existing extraction result to FHIR R4 Bundle"
)
async def convert_to_fhir(
    request: FHIRConversionRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Convert structured extraction to FHIR R4 Bundle
    
    - **document_id**: Document ID with extraction
    - **extraction_id**: Specific extraction (optional, uses latest)
    - **bundle_type**: 'collection' or 'transaction'
    - **validate**: Validate FHIR resources
    """
    logger.info(f"FHIR conversion request for document {request.document_id}")
    
    try:
        # Get extraction
        if request.extraction_id:
            result = await db.execute(
                select(Extraction).where(Extraction.id == request.extraction_id)
            )
            extraction_record = result.scalar_one_or_none()
        else:
            # Get latest extraction for document
            result = await db.execute(
                select(Extraction)
                .where(Extraction.document_id == request.document_id)
                .order_by(desc(Extraction.created_at))
                .limit(1)
            )
            extraction_record = result.scalar_one_or_none()
        
        if not extraction_record:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"No extraction found for document {request.document_id}"
            )
        
        # Convert to schema
        extraction_data = extraction_record.structured_data
        extraction_schema = ExtractionResultSchema(**extraction_data)
        
        # Convert to FHIR
        fhir_service = FHIRConversionService()
        bundle = fhir_service.convert_to_fhir_bundle(
            extraction=extraction_schema,
            bundle_type=request.bundle_type,
            validate=request.validate
        )
        
        # Count resources
        resource_count = len(bundle.get("entry", []))
        
        # Update extraction record with FHIR bundle
        extraction_record.fhir_bundle = bundle
        await db.commit()
        
        logger.info(f"FHIR conversion complete: {resource_count} resources")
        
        return FHIRConversionResponse(
            document_id=request.document_id,
            bundle=bundle,
            resource_count=resource_count,
            validation_status="valid" if request.validate else "not_validated",
            validation_errors=[]
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"FHIR conversion failed: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"FHIR conversion failed: {str(e)}"
        )


@router.post(
    "/from_document/{document_id}",
    response_model=FHIRConversionResponse,
    status_code=status.HTTP_200_OK,
    summary="Extract and convert to FHIR",
    description="Perform extraction and FHIR conversion in one operation"
)
async def extract_and_convert_to_fhir(
    document_id: int,
    request: DirectConversionRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Extract structured data from document and convert to FHIR in one step
    
    - **document_id**: Document ID to process
    - **force_refresh**: Re-extract if extraction exists
    - **enrich_codes**: Enrich with ICD-10/RxNorm codes
    - **bundle_type**: FHIR Bundle type
    - **validate**: Validate FHIR resources
    """
    logger.info(f"Direct FHIR conversion for document {document_id}")
    
    try:
        # Get document
        result = await db.execute(
            select(Document).where(Document.id == document_id)
        )
        document = result.scalar_one_or_none()
        
        if not document:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Document {document_id} not found"
            )
        
        # Check for existing extraction
        result = await db.execute(
            select(Extraction)
            .where(Extraction.document_id == document_id)
            .order_by(desc(Extraction.created_at))
            .limit(1)
        )
        extraction_record = result.scalar_one_or_none()
        
        # Extract if needed
        if not extraction_record or request.force_refresh:
            logger.info(f"Performing extraction for document {document_id}")
            extraction_service = ExtractionService(db)
            extraction_result = await extraction_service.extract_document(
                document_id=document_id,
                enrich_codes=request.enrich_codes
            )
        else:
            logger.info(f"Using existing extraction for document {document_id}")
            extraction_data = extraction_record.structured_data
            extraction_result = ExtractionResultSchema(**extraction_data)
        
        # Convert to FHIR
        fhir_service = FHIRConversionService()
        bundle = fhir_service.convert_to_fhir_bundle(
            extraction=extraction_result,
            bundle_type=request.bundle_type,
            validate=request.validate
        )
        
        # Count resources
        resource_count = len(bundle.get("entry", []))
        
        # Update or create extraction record with FHIR bundle
        if extraction_record:
            extraction_record.fhir_bundle = bundle
        else:
            # This shouldn't happen but handle it
            new_extraction = Extraction(
                document_id=document_id,
                structured_data=extraction_result.dict(),
                fhir_bundle=bundle,
                confidence_scores={},
                flags=[]
            )
            db.add(new_extraction)
        
        await db.commit()
        
        logger.info(f"Direct FHIR conversion complete: {resource_count} resources")
        
        return FHIRConversionResponse(
            document_id=document_id,
            bundle=bundle,
            resource_count=resource_count,
            validation_status="valid" if request.validate else "not_validated",
            validation_errors=[]
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Direct FHIR conversion failed: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Direct FHIR conversion failed: {str(e)}"
        )


@router.get(
    "/{document_id}",
    response_model=Dict[str, Any],
    status_code=status.HTTP_200_OK,
    summary="Get FHIR bundle",
    description="Retrieve cached FHIR bundle for a document"
)
async def get_fhir_bundle(
    document_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    Get cached FHIR bundle for a document
    
    Returns the most recent FHIR bundle if available.
    """
    logger.info(f"Retrieving FHIR bundle for document {document_id}")
    
    try:
        # Get latest extraction with FHIR bundle
        result = await db.execute(
            select(Extraction)
            .where(
                Extraction.document_id == document_id,
                Extraction.fhir_bundle.isnot(None)
            )
            .order_by(desc(Extraction.created_at))
            .limit(1)
        )
        extraction = result.scalar_one_or_none()
        
        if not extraction or not extraction.fhir_bundle:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"No FHIR bundle found for document {document_id}"
            )
        
        return extraction.fhir_bundle
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to retrieve FHIR bundle: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve FHIR bundle: {str(e)}"
        )
