"""
Main extraction service orchestrating all extraction components
"""
import time
from typing import List, Dict, Any, Optional, Set
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.document import Document
from app.models.extraction import Extraction
from app.utils.ocr_correction import OCRCorrector
from app.utils.patient_normalizer import PatientNormalizer, PatientInfo
from app.utils.clinical_parser import ClinicalParser, ClinicalData
from app.services.code_enrichment_service import get_code_enrichment_service
from app.schemas.extraction import (
    ExtractionResultSchema,
    PatientInfoSchema,
    VitalSignSchema,
    DiagnosisSchema,
    MedicationSchema,
)
from app.core.logging import get_logger
from app.core.exceptions import DocumentNotFoundException, ExtractionNotFoundException

logger = get_logger(__name__)


class ExtractionService:
    """Service for extracting structured data from medical documents"""
    
    # Quality flag definitions
    QUALITY_FLAGS = {
        'OCR_ERRORS': 'OCR corrections were applied',
        'VAGUE_MEDICATION': 'Generic medication terms detected',
        'PROVISIONAL_DIAGNOSIS': 'Provisional or uncertain diagnoses detected',
        'MISSING_VITAL_SIGNS': 'Expected vital signs not found',
        'UNSTRUCTURED_DATA': 'Significant unstructured data',
        'CODE_LOOKUP_FAILED': 'ICD-10 or RxNorm lookup failed',
        'LOW_CONFIDENCE': 'Overall extraction confidence below threshold',
    }
    
    def __init__(self):
        """Initialize extraction service"""
        self.ocr_corrector = OCRCorrector()
        self.patient_normalizer = PatientNormalizer()
        self.clinical_parser = ClinicalParser()
        self.code_enrichment = get_code_enrichment_service()
    
    async def extract_document(
        self,
        db: AsyncSession,
        document_id: int,
        force_refresh: bool = False,
        enrich_codes: bool = True,
    ) -> ExtractionResultSchema:
        """
        Extract structured data from a document
        
        Args:
            db: Database session
            document_id: Document ID to extract
            force_refresh: Force re-extraction even if exists
            enrich_codes: Whether to enrich with ICD-10/RxNorm codes
            
        Returns:
            ExtractionResultSchema with extracted data
        """
        start_time = time.time()
        
        logger.info("extraction_started", document_id=document_id)
        
        # Check if extraction already exists
        if not force_refresh:
            existing = await self._get_existing_extraction(db, document_id)
            if existing:
                logger.info("extraction_exists", document_id=document_id)
                return await self._format_extraction_result(existing)
        
        # Get document
        document = await self._get_document(db, document_id)
        
        # Step 1: OCR Correction
        corrected_text, ocr_corrections = self._apply_ocr_correction(document.content)
        
        # Step 2: Patient Normalization
        patient_info = self._extract_patient_info(corrected_text)
        
        # Step 3: Clinical Parsing
        clinical_data = self._parse_clinical_data(corrected_text)
        
        # Step 4: Code Enrichment (if requested)
        if enrich_codes:
            await self._enrich_clinical_data(clinical_data)
        
        # Step 5: Quality Flags
        quality_flags = self._determine_quality_flags(
            ocr_corrections=ocr_corrections,
            patient_info=patient_info,
            clinical_data=clinical_data,
        )
        
        # Step 6: Overall Confidence
        overall_confidence = self._calculate_overall_confidence(
            patient_info=patient_info,
            clinical_data=clinical_data,
            quality_flags=quality_flags,
        )
        
        # Step 7: Build result
        result = self._build_extraction_result(
            document_id=document_id,
            patient_info=patient_info,
            clinical_data=clinical_data,
            quality_flags=quality_flags,
            overall_confidence=overall_confidence,
            ocr_corrections_count=len(ocr_corrections),
        )
        
        # Step 8: Save to database
        await self._save_extraction(db, result)
        
        duration = time.time() - start_time
        logger.info(
            "extraction_completed",
            document_id=document_id,
            duration=f"{duration:.2f}s",
            confidence=overall_confidence,
            num_flags=len(quality_flags),
        )
        
        return result
    
    async def extract_documents_batch(
        self,
        db: AsyncSession,
        document_ids: List[int],
        force_refresh: bool = False,
        enrich_codes: bool = True,
    ) -> List[ExtractionResultSchema]:
        """
        Extract structured data from multiple documents
        
        Args:
            db: Database session
            document_ids: List of document IDs
            force_refresh: Force re-extraction
            enrich_codes: Whether to enrich with codes
            
        Returns:
            List of extraction results
        """
        results = []
        
        for document_id in document_ids:
            try:
                result = await self.extract_document(
                    db=db,
                    document_id=document_id,
                    force_refresh=force_refresh,
                    enrich_codes=enrich_codes,
                )
                results.append(result)
            except Exception as e:
                logger.error(
                    "batch_extraction_error",
                    document_id=document_id,
                    error=str(e),
                )
                # Continue with other documents
                continue
        
        return results
    
    def _apply_ocr_correction(self, text: str) -> tuple[str, List]:
        """Apply OCR correction"""
        corrected_text = self.ocr_corrector.correct_document(text)
        corrections = self.ocr_corrector.corrections_made
        
        if corrections:
            logger.info(
                "ocr_corrections_applied",
                num_corrections=len(corrections),
            )
        
        return corrected_text, corrections
    
    def _extract_patient_info(self, text: str) -> PatientInfo:
        """Extract patient information"""
        patient_info = self.patient_normalizer.normalize_patient_info(text)
        
        logger.info(
            "patient_info_extracted",
            patient_id=patient_info.patient_id,
            has_name=patient_info.name is not None,
        )
        
        return patient_info
    
    def _parse_clinical_data(self, text: str) -> ClinicalData:
        """Parse clinical data"""
        clinical_data = self.clinical_parser.parse_clinical_data(text)
        
        logger.info(
            "clinical_data_parsed",
            num_vitals=len(clinical_data.vitals),
            num_diagnoses=len(clinical_data.diagnoses),
            num_medications=len(clinical_data.medications),
        )
        
        return clinical_data
    
    async def _enrich_clinical_data(self, clinical_data: ClinicalData):
        """Enrich clinical data with ICD-10 and RxNorm codes"""
        async with self.code_enrichment:
            # Enrich diagnoses
            if clinical_data.diagnoses:
                diagnosis_texts = [dx.text for dx in clinical_data.diagnoses]
                enriched = await self.code_enrichment.enrich_diagnoses_batch(diagnosis_texts)
                
                for dx, enrichment in zip(clinical_data.diagnoses, enriched):
                    dx.icd10_codes = enrichment.get('icd10_codes', [])
                    dx.enrichment_status = enrichment.get('enrichment_status')
            
            # Enrich medications
            if clinical_data.medications:
                med_names = [med.name for med in clinical_data.medications]
                enriched = await self.code_enrichment.enrich_medications_batch(med_names)
                
                for med, enrichment in zip(clinical_data.medications, enriched):
                    med.rxnorm_codes = enrichment.get('rxnorm_codes', [])
                    med.rxnorm_cui = enrichment.get('rxnorm_cui')
                    med.enrichment_status = enrichment.get('enrichment_status')
    
    def _determine_quality_flags(
        self,
        ocr_corrections: List,
        patient_info: PatientInfo,
        clinical_data: ClinicalData,
    ) -> List[str]:
        """Determine data quality flags"""
        flags: Set[str] = set()
        
        # OCR errors flag
        if ocr_corrections:
            flags.add('OCR_ERRORS')
        
        # Vague medication flag
        if any(med.is_vague for med in clinical_data.medications):
            flags.add('VAGUE_MEDICATION')
        
        # Provisional diagnosis flag
        if any(dx.is_provisional for dx in clinical_data.diagnoses):
            flags.add('PROVISIONAL_DIAGNOSIS')
        
        # Missing vital signs flag
        expected_vitals = {'blood_pressure', 'heart_rate', 'temperature'}
        found_vitals = set(clinical_data.vitals.keys())
        if not expected_vitals.issubset(found_vitals):
            flags.add('MISSING_VITAL_SIGNS')
        
        # Code lookup failures
        failed_dx_enrichment = any(
            getattr(dx, 'enrichment_status', None) == 'error'
            for dx in clinical_data.diagnoses
        )
        failed_med_enrichment = any(
            getattr(med, 'enrichment_status', None) == 'error'
            for med in clinical_data.medications
        )
        if failed_dx_enrichment or failed_med_enrichment:
            flags.add('CODE_LOOKUP_FAILED')
        
        return sorted(list(flags))
    
    def _calculate_overall_confidence(
        self,
        patient_info: PatientInfo,
        clinical_data: ClinicalData,
        quality_flags: List[str],
    ) -> float:
        """Calculate overall extraction confidence"""
        confidences = []
        
        # Patient info confidence
        if patient_info.patient_id:
            confidences.append(patient_info.patient_id_confidence)
        if patient_info.gender:
            confidences.append(patient_info.gender_confidence)
        
        # Vitals confidence
        for vital in clinical_data.vitals.values():
            confidences.append(vital.confidence)
        
        # Diagnosis confidence
        for dx in clinical_data.diagnoses:
            confidences.append(dx.confidence)
        
        # Medication confidence
        for med in clinical_data.medications:
            confidences.append(med.confidence)
        
        # Base confidence is average
        if confidences:
            base_confidence = sum(confidences) / len(confidences)
        else:
            base_confidence = 0.5
        
        # Penalty for quality flags
        flag_penalty = len(quality_flags) * 0.05
        
        # Final confidence
        overall = max(0.0, min(1.0, base_confidence - flag_penalty))
        
        # Add LOW_CONFIDENCE flag if needed
        if overall < 0.6 and 'LOW_CONFIDENCE' not in quality_flags:
            quality_flags.append('LOW_CONFIDENCE')
        
        return overall
    
    def _build_extraction_result(
        self,
        document_id: int,
        patient_info: PatientInfo,
        clinical_data: ClinicalData,
        quality_flags: List[str],
        overall_confidence: float,
        ocr_corrections_count: int,
    ) -> ExtractionResultSchema:
        """Build extraction result schema"""
        # Convert patient info
        patient_schema = PatientInfoSchema(
            patient_id=patient_info.patient_id,
            patient_id_confidence=patient_info.patient_id_confidence,
            name=patient_info.name,
            name_confidence=patient_info.name_confidence,
            gender=patient_info.gender,
            gender_confidence=patient_info.gender_confidence,
            age=patient_info.age,
            age_confidence=patient_info.age_confidence,
        )
        
        # Convert vitals
        vitals_schema = {}
        for key, vital in clinical_data.vitals.items():
            vitals_schema[key] = VitalSignSchema(
                value=vital.value,
                unit=vital.unit,
                confidence=vital.confidence,
                raw_text=vital.raw_text,
            )
        
        # Convert diagnoses
        diagnoses_schema = []
        for dx in clinical_data.diagnoses:
            diagnoses_schema.append(DiagnosisSchema(
                text=dx.text,
                is_provisional=dx.is_provisional,
                confidence=dx.confidence,
                icd10_codes=getattr(dx, 'icd10_codes', []),
                enrichment_status=getattr(dx, 'enrichment_status', None),
            ))
        
        # Convert medications
        medications_schema = []
        for med in clinical_data.medications:
            medications_schema.append(MedicationSchema(
                name=med.name,
                dosage=med.dosage,
                frequency=med.frequency,
                route=med.route,
                confidence=med.confidence,
                is_vague=med.is_vague,
                rxnorm_codes=getattr(med, 'rxnorm_codes', []),
                enrichment_status=getattr(med, 'enrichment_status', None),
            ))
        
        return ExtractionResultSchema(
            document_id=document_id,
            patient=patient_schema,
            vitals=vitals_schema,
            diagnoses=diagnoses_schema,
            medications=medications_schema,
            quality_flags=quality_flags,
            overall_confidence=overall_confidence,
            ocr_corrections_count=ocr_corrections_count,
        )
    
    async def _get_document(self, db: AsyncSession, document_id: int) -> Document:
        """Get document from database"""
        result = await db.execute(
            select(Document).where(Document.id == document_id)
        )
        document = result.scalar_one_or_none()
        
        if not document:
            raise DocumentNotFoundException(document_id)
        
        return document
    
    async def _get_existing_extraction(
        self,
        db: AsyncSession,
        document_id: int,
    ) -> Optional[Extraction]:
        """Get existing extraction if present"""
        result = await db.execute(
            select(Extraction).where(Extraction.document_id == document_id)
        )
        return result.scalar_one_or_none()
    
    async def _save_extraction(
        self,
        db: AsyncSession,
        result: ExtractionResultSchema,
    ):
        """Save extraction result to database"""
        # Check if exists
        existing = await self._get_existing_extraction(db, result.document_id)
        
        # Build data dict for JSONB storage
        data_dict = {
            'patient': result.patient.model_dump(),
            'vitals': {k: v.model_dump() for k, v in result.vitals.items()},
            'diagnoses': [d.model_dump() for d in result.diagnoses],
            'medications': [m.model_dump() for m in result.medications],
            'ocr_corrections_count': result.ocr_corrections_count,
        }
        
        if existing:
            # Update existing
            existing.extraction_type = "structured"
            existing.data = data_dict
            existing.confidence = result.overall_confidence
            existing.flags = result.quality_flags
            existing.updated_at = datetime.utcnow()
        else:
            # Create new
            extraction = Extraction(
                document_id=result.document_id,
                extraction_type="structured",
                data=data_dict,
                confidence=result.overall_confidence,
                flags=result.quality_flags,
            )
            db.add(extraction)
        
        await db.commit()
        
        logger.info(
            "extraction_saved",
            document_id=result.document_id,
            action="updated" if existing else "created",
        )
    
    async def _format_extraction_result(
        self,
        extraction: Extraction,
    ) -> ExtractionResultSchema:
        """Format database extraction to schema"""
        # Read from JSONB data field
        data = extraction.data
        
        # Reconstruct schema from stored data
        return ExtractionResultSchema(
            document_id=extraction.document_id,
            patient=PatientInfoSchema(**data['patient']),
            vitals={k: VitalSignSchema(**v) for k, v in data.get('vitals', {}).items()},
            diagnoses=[DiagnosisSchema(**d) for d in data.get('diagnoses', [])],
            medications=[MedicationSchema(**m) for m in data.get('medications', [])],
            quality_flags=extraction.flags,
            overall_confidence=extraction.confidence,
            extraction_date=extraction.created_at,
            ocr_corrections_count=data.get('ocr_corrections_count', 0),
        )


# Singleton
_extraction_service: Optional[ExtractionService] = None


def get_extraction_service() -> ExtractionService:
    """Get or create extraction service singleton"""
    global _extraction_service
    if _extraction_service is None:
        _extraction_service = ExtractionService()
    return _extraction_service
