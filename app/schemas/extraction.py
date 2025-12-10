"""
Pydantic schemas for structured extraction
"""
from typing import List, Optional, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field


class VitalSignSchema(BaseModel):
    """Schema for a single vital sign"""
    value: Any = Field(..., description="Vital sign value (number or dict)")
    unit: Optional[str] = Field(None, description="Unit of measurement")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Extraction confidence")
    raw_text: Optional[str] = Field(None, description="Original text")


class DiagnosisSchema(BaseModel):
    """Schema for a diagnosis"""
    text: str = Field(..., description="Diagnosis description")
    is_provisional: bool = Field(False, description="Whether diagnosis is provisional")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Extraction confidence")
    icd10_codes: List[Dict[str, str]] = Field(default_factory=list, description="ICD-10 codes")
    enrichment_status: Optional[str] = Field(None, description="Code enrichment status")


class MedicationSchema(BaseModel):
    """Schema for a medication"""
    name: str = Field(..., description="Medication name")
    dosage: Optional[str] = Field(None, description="Dosage")
    frequency: Optional[str] = Field(None, description="Frequency")
    route: Optional[str] = Field(None, description="Route of administration")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Extraction confidence")
    is_vague: bool = Field(False, description="Whether medication term is vague")
    rxnorm_codes: List[Dict[str, Any]] = Field(default_factory=list, description="RxNorm codes")
    enrichment_status: Optional[str] = Field(None, description="Code enrichment status")


class PatientInfoSchema(BaseModel):
    """Schema for patient information"""
    patient_id: Optional[str] = Field(None, description="Standardized patient ID")
    patient_id_confidence: float = Field(0.0, ge=0.0, le=1.0)
    name: Optional[str] = Field(None, description="Patient name")
    name_confidence: float = Field(0.0, ge=0.0, le=1.0)
    gender: Optional[str] = Field(None, description="Patient gender")
    gender_confidence: float = Field(0.0, ge=0.0, le=1.0)
    age: Optional[int] = Field(None, description="Patient age", ge=0, le=120)
    age_confidence: float = Field(0.0, ge=0.0, le=1.0)


class ExtractionResultSchema(BaseModel):
    """Schema for complete extraction result"""
    document_id: int = Field(..., description="Document ID")
    patient: PatientInfoSchema = Field(..., description="Patient information")
    vitals: Dict[str, VitalSignSchema] = Field(default_factory=dict, description="Vital signs")
    diagnoses: List[DiagnosisSchema] = Field(default_factory=list, description="Diagnoses")
    medications: List[MedicationSchema] = Field(default_factory=list, description="Medications")
    quality_flags: List[str] = Field(default_factory=list, description="Data quality flags")
    overall_confidence: float = Field(..., ge=0.0, le=1.0, description="Overall extraction confidence")
    extraction_date: datetime = Field(default_factory=datetime.utcnow, description="Extraction timestamp")
    ocr_corrections_count: int = Field(0, description="Number of OCR corrections made")
    
    class Config:
        json_schema_extra = {
            "example": {
                "document_id": 2,
                "patient": {
                    "patient_id": "PATIENT-001",
                    "patient_id_confidence": 1.0,
                    "name": None,
                    "name_confidence": 0.0,
                    "gender": "Male",
                    "gender_confidence": 0.6,
                    "age": None,
                    "age_confidence": 0.0
                },
                "vitals": {
                    "blood_pressure": {
                        "value": {"systolic": 128, "diastolic": 82},
                        "unit": "mmHg",
                        "confidence": 0.95,
                        "raw_text": "BP: 128/82 mmHg"
                    },
                    "heart_rate": {
                        "value": 72,
                        "unit": "bpm",
                        "confidence": 0.95,
                        "raw_text": "HR: 72 bpm"
                    }
                },
                "diagnoses": [
                    {
                        "text": "Adult annual health exam, generally healthy",
                        "is_provisional": False,
                        "confidence": 0.9,
                        "icd10_codes": [
                            {
                                "code": "Z00.00",
                                "description": "Encounter for general adult medical examination without abnormal findings"
                            }
                        ],
                        "enrichment_status": "success"
                    }
                ],
                "medications": [],
                "quality_flags": [],
                "overall_confidence": 0.88,
                "extraction_date": "2025-12-09T15:30:00Z",
                "ocr_corrections_count": 0
            }
        }


class ExtractDocumentRequest(BaseModel):
    """Request schema for document extraction"""
    document_id: int = Field(..., description="Document ID to extract")
    force_refresh: bool = Field(False, description="Force re-extraction even if exists")
    enrich_codes: bool = Field(True, description="Enrich with ICD-10 and RxNorm codes")


class BatchExtractionRequest(BaseModel):
    """Request schema for batch extraction"""
    document_ids: List[int] = Field(..., description="List of document IDs to extract")
    force_refresh: bool = Field(False, description="Force re-extraction even if exists")
    enrich_codes: bool = Field(True, description="Enrich with ICD-10 and RxNorm codes")


class ExtractionStatusResponse(BaseModel):
    """Response schema for extraction status"""
    extraction_id: int = Field(..., description="Extraction record ID")
    document_id: int = Field(..., description="Document ID")
    status: str = Field(..., description="Extraction status")
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")
    quality_flags: List[str] = Field(default_factory=list)
    overall_confidence: float = Field(..., ge=0.0, le=1.0)
