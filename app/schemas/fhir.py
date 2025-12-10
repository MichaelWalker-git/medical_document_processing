"""
Pydantic schemas for FHIR conversion
"""
from typing import Optional, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field

from app.schemas.extraction import ExtractionResultSchema


class FHIRConversionRequest(BaseModel):
    """Request schema for FHIR conversion"""
    document_id: int = Field(..., gt=0, description="Document ID to convert")
    extraction_id: Optional[int] = Field(None, description="Specific extraction ID (uses latest if not provided)")
    bundle_type: str = Field(default="collection", description="FHIR Bundle type: 'collection' or 'transaction'")
    validate: bool = Field(default=True, description="Validate FHIR resources against spec")
    
    class Config:
        json_schema_extra = {
            "example": {
                "document_id": 2,
                "bundle_type": "collection",
                "validate": True
            }
        }


class FHIRConversionResponse(BaseModel):
    """Response schema for FHIR conversion"""
    document_id: int = Field(..., description="Source document ID")
    bundle: Dict[str, Any] = Field(..., description="FHIR Bundle (R4)")
    resource_count: int = Field(..., description="Number of resources in bundle")
    validation_status: str = Field(..., description="Validation status: 'valid', 'invalid', 'not_validated'")
    validation_errors: list[str] = Field(default_factory=list, description="Validation errors if any")
    conversion_date: datetime = Field(default_factory=datetime.utcnow, description="Conversion timestamp")
    
    class Config:
        json_schema_extra = {
            "example": {
                "document_id": 2,
                "bundle": {
                    "resourceType": "Bundle",
                    "type": "collection",
                    "entry": []
                },
                "resource_count": 5,
                "validation_status": "valid",
                "validation_errors": [],
                "conversion_date": "2025-12-09T15:30:00Z"
            }
        }


class DirectConversionRequest(BaseModel):
    """Request schema for direct extraction + FHIR conversion"""
    document_id: int = Field(..., gt=0, description="Document ID to process")
    force_refresh: bool = Field(default=False, description="Force re-extraction")
    enrich_codes: bool = Field(default=True, description="Enrich with ICD-10/RxNorm codes")
    bundle_type: str = Field(default="collection", description="FHIR Bundle type")
    validate: bool = Field(default=True, description="Validate FHIR output")
    
    class Config:
        json_schema_extra = {
            "example": {
                "document_id": 2,
                "force_refresh": False,
                "enrich_codes": True,
                "bundle_type": "collection",
                "validate": True
            }
        }


class FHIRResourceSummary(BaseModel):
    """Summary of a FHIR resource"""
    resource_type: str = Field(..., description="FHIR resource type")
    id: Optional[str] = Field(None, description="Resource ID")
    display: Optional[str] = Field(None, description="Human-readable display")


class BundleSummaryResponse(BaseModel):
    """Summary response for FHIR bundle"""
    document_id: int
    bundle_id: str
    total_resources: int
    resources: list[FHIRResourceSummary] = Field(default_factory=list)
    created_at: datetime
    
    class Config:
        json_schema_extra = {
            "example": {
                "document_id": 2,
                "bundle_id": "bundle-123",
                "total_resources": 5,
                "resources": [
                    {
                        "resource_type": "Patient",
                        "id": "patient-001",
                        "display": "Patient PATIENT-001"
                    },
                    {
                        "resource_type": "Condition",
                        "id": "condition-001",
                        "display": "Type 2 Diabetes Mellitus"
                    }
                ],
                "created_at": "2025-12-09T15:30:00Z"
            }
        }
