"""
Patient information normalization utilities
"""
import re
from typing import Dict, Optional, Tuple
from dataclasses import dataclass


@dataclass
class PatientInfo:
    """Normalized patient information"""
    patient_id: Optional[str] = None
    patient_id_confidence: float = 0.0
    name: Optional[str] = None
    name_confidence: float = 0.0
    gender: Optional[str] = None
    gender_confidence: float = 0.0
    age: Optional[int] = None
    age_confidence: float = 0.0


class PatientNormalizer:
    """Normalizes patient information from medical documents"""
    
    # Patient ID patterns
    PATIENT_ID_PATTERNS = [
        r'Patient:\s*([a-zA-Z0-9_-]+)',
        r'Patient\s+ID:\s*([a-zA-Z0-9_-]+)',
        r'Pt:\s*([a-zA-Z0-9_-]+)',
        r'MRN:\s*([a-zA-Z0-9_-]+)',
        r'Medical\s+Record\s+Number:\s*([a-zA-Z0-9_-]+)',
    ]
    
    # Name patterns
    NAME_PATTERNS = [
        r'Patient\s+Name:\s*([A-Z][a-z]+(?:\s+[A-Z][a-z]+)+)',
        r'Name:\s*([A-Z][a-z]+(?:\s+[A-Z][a-z]+)+)',
        r'Pt\s+Name:\s*([A-Z][a-z]+(?:\s+[A-Z][a-z]+)+)',
    ]
    
    # Gender patterns
    GENDER_PATTERNS = [
        r'\b(male|female|M|F)\b',
        r'Gender:\s*(male|female|M|F)',
        r'Sex:\s*(male|female|M|F)',
    ]
    
    # Age patterns
    AGE_PATTERNS = [
        r'Age:\s*(\d+)',
        r'(\d+)\s*(?:year|yr|y/o)\s*old',
        r'(\d+)\s*y\.?o\.?',
    ]
    
    def __init__(self):
        """Initialize patient normalizer"""
        pass
    
    def normalize_patient_info(self, text: str) -> PatientInfo:
        """
        Extract and normalize patient information from text
        
        Args:
            text: Medical document text
            
        Returns:
            PatientInfo object with normalized data
        """
        patient_info = PatientInfo()
        
        # Extract patient ID
        patient_id, id_confidence = self._extract_patient_id(text)
        if patient_id:
            patient_info.patient_id = self._standardize_patient_id(patient_id)
            patient_info.patient_id_confidence = id_confidence
        
        # Extract name
        name, name_confidence = self._extract_name(text)
        if name:
            patient_info.name = self._standardize_name(name)
            patient_info.name_confidence = name_confidence
        
        # Extract gender
        gender, gender_confidence = self._extract_gender(text)
        if gender:
            patient_info.gender = self._standardize_gender(gender)
            patient_info.gender_confidence = gender_confidence
        
        # Extract age
        age, age_confidence = self._extract_age(text)
        if age:
            patient_info.age = age
            patient_info.age_confidence = age_confidence
        
        return patient_info
    
    def _extract_patient_id(self, text: str) -> Tuple[Optional[str], float]:
        """
        Extract patient ID from text
        
        Args:
            text: Input text
            
        Returns:
            Tuple of (patient_id, confidence)
        """
        # Try each pattern in order of specificity
        for i, pattern in enumerate(self.PATIENT_ID_PATTERNS):
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                patient_id = match.group(1).strip()
                # Higher confidence for more specific patterns
                confidence = 1.0 - (i * 0.1)
                return patient_id, confidence
        
        return None, 0.0
    
    def _standardize_patient_id(self, patient_id: str) -> str:
        """
        Standardize patient ID format
        
        Args:
            patient_id: Raw patient ID
            
        Returns:
            Standardized patient ID
        """
        # Convert to uppercase
        patient_id = patient_id.upper()
        
        # Replace multiple dashes/underscores with single dash
        patient_id = re.sub(r'[-_]+', '-', patient_id)
        
        # Common format: "patient--001" → "PATIENT-001"
        patient_id = patient_id.replace('--', '-')
        
        # Ensure format: PATIENT-XXX
        if patient_id.startswith('PATIENT') and not patient_id.startswith('PATIENT-'):
            patient_id = patient_id.replace('PATIENT', 'PATIENT-', 1)
        
        return patient_id
    
    def _extract_name(self, text: str) -> Tuple[Optional[str], float]:
        """
        Extract patient name from text
        
        Args:
            text: Input text
            
        Returns:
            Tuple of (name, confidence)
        """
        for i, pattern in enumerate(self.NAME_PATTERNS):
            match = re.search(pattern, text)
            if match:
                name = match.group(1).strip()
                # Higher confidence for more explicit patterns
                confidence = 0.9 - (i * 0.1)
                return name, confidence
        
        return None, 0.0
    
    def _standardize_name(self, name: str) -> str:
        """
        Standardize name format
        
        Args:
            name: Raw name
            
        Returns:
            Standardized name
        """
        # Title case
        name = name.title()
        
        # Remove extra whitespace
        name = ' '.join(name.split())
        
        # Handle common prefixes (Dr., Mr., Ms., Mrs.)
        name = re.sub(r'\b(Dr|Mr|Ms|Mrs)\.?\s+', '', name)
        
        return name
    
    def _extract_gender(self, text: str) -> Tuple[Optional[str], float]:
        """
        Extract gender from text
        
        Args:
            text: Input text
            
        Returns:
            Tuple of (gender, confidence)
        """
        # Try explicit gender labels first
        for pattern in self.GENDER_PATTERNS[1:]:  # Start with labeled patterns
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                gender = match.group(1)
                return gender, 0.95
        
        # Try general pattern (less confidence)
        match = re.search(self.GENDER_PATTERNS[0], text, re.IGNORECASE)
        if match:
            gender = match.group(1)
            return gender, 0.6  # Lower confidence for unlabeled mentions
        
        return None, 0.0
    
    def _standardize_gender(self, gender: str) -> str:
        """
        Standardize gender format
        
        Args:
            gender: Raw gender value
            
        Returns:
            Standardized gender ('Male', 'Female', 'Unknown')
        """
        gender = gender.upper()
        
        if gender in ['M', 'MALE']:
            return 'Male'
        elif gender in ['F', 'FEMALE']:
            return 'Female'
        else:
            return 'Unknown'
    
    def _extract_age(self, text: str) -> Tuple[Optional[int], float]:
        """
        Extract age from text
        
        Args:
            text: Input text
            
        Returns:
            Tuple of (age, confidence)
        """
        for i, pattern in enumerate(self.AGE_PATTERNS):
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                try:
                    age = int(match.group(1))
                    # Validate age range
                    if 0 <= age <= 120:
                        confidence = 0.9 - (i * 0.1)
                        return age, confidence
                except (ValueError, IndexError):
                    continue
        
        return None, 0.0
    
    def extract_patient_section(self, text: str) -> Optional[str]:
        """
        Extract the patient information section from document
        
        Args:
            text: Full document text
            
        Returns:
            Patient section text if found
        """
        # Look for patient header
        patient_section_pattern = r'(Patient:.*?)(?=\n\n[A-Z]:|\n\n[A-Z][a-z]+:|\Z)'
        match = re.search(patient_section_pattern, text, re.DOTALL)
        
        if match:
            return match.group(1).strip()
        
        # Alternative: first few lines
        lines = text.split('\n')
        if len(lines) > 0 and 'patient' in lines[0].lower():
            return '\n'.join(lines[:5])
        
        return None


def normalize_patient_data(text: str) -> Dict:
    """
    Convenience function to normalize patient data
    
    Args:
        text: Medical document text
        
    Returns:
        Dictionary with normalized patient information
    """
    normalizer = PatientNormalizer()
    patient_info = normalizer.normalize_patient_info(text)
    
    return {
        'patient_id': patient_info.patient_id,
        'patient_id_confidence': patient_info.patient_id_confidence,
        'name': patient_info.name,
        'name_confidence': patient_info.name_confidence,
        'gender': patient_info.gender,
        'gender_confidence': patient_info.gender_confidence,
        'age': patient_info.age,
        'age_confidence': patient_info.age_confidence,
    }
