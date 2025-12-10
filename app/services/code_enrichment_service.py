"""
Medical code enrichment service using NIH APIs
"""
import asyncio
import aiohttp
from typing import List, Dict, Optional, Any
from urllib.parse import quote

from app.core.logging import get_logger
from app.core.config import settings

logger = get_logger(__name__)


class CodeEnrichmentService:
    """Service for enriching medical data with standard codes"""
    
    def __init__(self):
        """Initialize code enrichment service"""
        self.icd10_base_url = settings.nih_icd10_api_url
        self.rxnorm_base_url = settings.nih_rxnorm_api_url
        self.session: Optional[aiohttp.ClientSession] = None
        self._cache: Dict[str, Any] = {}
    
    async def __aenter__(self):
        """Async context manager entry"""
        self.session = aiohttp.ClientSession()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        if self.session:
            await self.session.close()
    
    async def enrich_diagnosis(self, diagnosis_text: str) -> Dict[str, Any]:
        """
        Enrich diagnosis with ICD-10 codes
        
        Args:
            diagnosis_text: Diagnosis description
            
        Returns:
            Dictionary with ICD-10 codes and metadata
        """
        cache_key = f"icd10:{diagnosis_text}"
        if cache_key in self._cache:
            logger.debug("icd10_cache_hit", diagnosis=diagnosis_text[:50])
            return self._cache[cache_key]
        
        try:
            codes = await self._lookup_icd10(diagnosis_text)
            
            result = {
                'diagnosis': diagnosis_text,
                'icd10_codes': codes,
                'enrichment_status': 'success' if codes else 'no_match',
                'source': 'NIH Clinicaltables ICD-10 API',
            }
            
            self._cache[cache_key] = result
            
            logger.info(
                "diagnosis_enriched",
                diagnosis=diagnosis_text[:50],
                num_codes=len(codes),
            )
            
            return result
            
        except Exception as e:
            logger.error(
                "diagnosis_enrichment_failed",
                diagnosis=diagnosis_text[:50],
                error=str(e),
            )
            return {
                'diagnosis': diagnosis_text,
                'icd10_codes': [],
                'enrichment_status': 'error',
                'error': str(e),
            }
    
    async def enrich_medication(self, medication_name: str) -> Dict[str, Any]:
        """
        Enrich medication with RxNorm codes
        
        Args:
            medication_name: Medication name
            
        Returns:
            Dictionary with RxNorm codes and metadata
        """
        cache_key = f"rxnorm:{medication_name}"
        if cache_key in self._cache:
            logger.debug("rxnorm_cache_hit", medication=medication_name)
            return self._cache[cache_key]
        
        try:
            rxnorm_data = await self._lookup_rxnorm(medication_name)
            
            result = {
                'medication': medication_name,
                'rxnorm_codes': rxnorm_data.get('codes', []),
                'rxnorm_cui': rxnorm_data.get('cui'),
                'generic_name': rxnorm_data.get('generic_name'),
                'enrichment_status': 'success' if rxnorm_data.get('codes') else 'no_match',
                'source': 'NIH RxNorm API',
            }
            
            self._cache[cache_key] = result
            
            logger.info(
                "medication_enriched",
                medication=medication_name,
                num_codes=len(rxnorm_data.get('codes', [])),
            )
            
            return result
            
        except Exception as e:
            logger.error(
                "medication_enrichment_failed",
                medication=medication_name,
                error=str(e),
            )
            return {
                'medication': medication_name,
                'rxnorm_codes': [],
                'enrichment_status': 'error',
                'error': str(e),
            }
    
    async def _lookup_icd10(self, diagnosis: str, max_results: int = 5) -> List[Dict[str, str]]:
        """
        Lookup ICD-10 codes via NIH Clinicaltables API
        
        Args:
            diagnosis: Diagnosis description
            max_results: Maximum number of results
            
        Returns:
            List of ICD-10 code dictionaries
        """
        if not self.session:
            self.session = aiohttp.ClientSession()
        
        # Clean and prepare search term
        search_term = diagnosis.lower().strip()
        
        # NIH Clinicaltables API format
        # https://clinicaltables.nlm.nih.gov/api/icd10cm/v3/search?sf=code,name&terms=diabetes
        url = f"{self.icd10_base_url}?sf=code,name&terms={quote(search_term)}&maxList={max_results}"
        
        try:
            async with self.session.get(url, timeout=aiohttp.ClientTimeout(total=10)) as response:
                if response.status == 200:
                    data = await response.json()
                    
                    # API returns: [total_count, [codes], null, [names]]
                    if len(data) >= 4 and data[1] and data[3]:
                        codes = data[1]
                        names = data[3]
                        
                        results = []
                        for code, name in zip(codes, names):
                            results.append({
                                'code': code,
                                'description': name,
                            })
                        
                        return results
                    
                else:
                    logger.warning(
                        "icd10_api_error",
                        status=response.status,
                        diagnosis=diagnosis[:50],
                    )
                    
        except asyncio.TimeoutError:
            logger.warning("icd10_api_timeout", diagnosis=diagnosis[:50])
        except Exception as e:
            logger.error("icd10_lookup_error", error=str(e))
        
        return []
    
    async def _lookup_rxnorm(self, medication: str) -> Dict[str, Any]:
        """
        Lookup RxNorm codes via NIH RxNorm API
        
        Args:
            medication: Medication name
            
        Returns:
            Dictionary with RxNorm data
        """
        if not self.session:
            self.session = aiohttp.ClientSession()
        
        # Clean medication name
        search_term = medication.lower().strip()
        
        # RxNorm API - approximate search
        # https://rxnav.nlm.nih.gov/REST/approximateTerm.json?term=ibuprofen
        url = f"{self.rxnorm_base_url}/approximateTerm.json?term={quote(search_term)}&maxEntries=5"
        
        try:
            async with self.session.get(url, timeout=aiohttp.ClientTimeout(total=10)) as response:
                if response.status == 200:
                    data = await response.json()
                    
                    # Extract candidates
                    candidates = data.get('approximateGroup', {}).get('candidate', [])
                    if not candidates:
                        return {}
                    
                    # Get the first match
                    if isinstance(candidates, dict):
                        candidates = [candidates]
                    
                    results = []
                    for candidate in candidates[:3]:  # Top 3 matches
                        rxcui = candidate.get('rxcui')
                        name = candidate.get('name')
                        
                        if rxcui:
                            # Get additional details
                            generic_name = await self._get_generic_name(rxcui)
                            
                            results.append({
                                'code': rxcui,
                                'name': name,
                                'generic_name': generic_name,
                            })
                    
                    if results:
                        return {
                            'codes': results,
                            'cui': results[0]['code'],
                            'generic_name': results[0].get('generic_name'),
                        }
                    
                else:
                    logger.warning(
                        "rxnorm_api_error",
                        status=response.status,
                        medication=medication,
                    )
                    
        except asyncio.TimeoutError:
            logger.warning("rxnorm_api_timeout", medication=medication)
        except Exception as e:
            logger.error("rxnorm_lookup_error", error=str(e))
        
        return {}
    
    async def _get_generic_name(self, rxcui: str) -> Optional[str]:
        """
        Get generic name for an RxNorm concept
        
        Args:
            rxcui: RxNorm concept unique identifier
            
        Returns:
            Generic name if found
        """
        try:
            url = f"{self.rxnorm_base_url}/rxcui/{rxcui}/property.json?propName=RxNorm%20Name"
            
            async with self.session.get(url, timeout=aiohttp.ClientTimeout(total=5)) as response:
                if response.status == 200:
                    data = await response.json()
                    properties = data.get('propConceptGroup', {}).get('propConcept', [])
                    
                    if properties and isinstance(properties, list):
                        return properties[0].get('propValue')
                    elif isinstance(properties, dict):
                        return properties.get('propValue')
                        
        except Exception as e:
            logger.debug("generic_name_lookup_error", rxcui=rxcui, error=str(e))
        
        return None
    
    async def enrich_diagnoses_batch(self, diagnoses: List[str]) -> List[Dict[str, Any]]:
        """
        Enrich multiple diagnoses in batch
        
        Args:
            diagnoses: List of diagnosis descriptions
            
        Returns:
            List of enriched diagnosis dictionaries
        """
        tasks = [self.enrich_diagnosis(dx) for dx in diagnoses]
        return await asyncio.gather(*tasks, return_exceptions=False)
    
    async def enrich_medications_batch(self, medications: List[str]) -> List[Dict[str, Any]]:
        """
        Enrich multiple medications in batch
        
        Args:
            medications: List of medication names
            
        Returns:
            List of enriched medication dictionaries
        """
        tasks = [self.enrich_medication(med) for med in medications]
        return await asyncio.gather(*tasks, return_exceptions=False)
    
    def clear_cache(self):
        """Clear the enrichment cache"""
        self._cache.clear()
        logger.info("enrichment_cache_cleared")


# Singleton pattern
_code_enrichment_service: Optional[CodeEnrichmentService] = None


def get_code_enrichment_service() -> CodeEnrichmentService:
    """Get or create code enrichment service singleton"""
    global _code_enrichment_service
    if _code_enrichment_service is None:
        _code_enrichment_service = CodeEnrichmentService()
    return _code_enrichment_service
