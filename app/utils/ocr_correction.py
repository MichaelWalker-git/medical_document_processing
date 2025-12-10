"""
OCR error correction utilities for medical documents
"""
import re
from typing import Dict, List, Tuple


class OCRCorrector:
    """Corrects common OCR errors in medical documents"""
    
    # Common OCR character substitutions
    CHAR_SUBSTITUTIONS = {
        # Numbers often misread as letters
        'O': '0',  # Letter O → Number 0 in numeric contexts
        'l': '1',  # Lowercase L → Number 1 in numeric contexts
        'I': '1',  # Capital I → Number 1 in numeric contexts
        'S': '5',  # S → 5 in some contexts
        'B': '8',  # B → 8 in some contexts
    }
    
    # Medical abbreviation standardization
    MEDICAL_ABBREV = {
        'pt': 'patient',
        'pts': 'patients',
        'hx': 'history',
        'pmh': 'past medical history',
        'fx': 'fracture',
        'tx': 'treatment',
        'dx': 'diagnosis',
        'sx': 'symptoms',
        'rx': 'prescription',
        'c/o': 'complains of',
        'w/': 'with',
        'w/o': 'without',
        's/p': 'status post',
        'sob': 'shortness of breath',
        'ha': 'headache',
        'cp': 'chest pain',
        'nv': 'nausea/vomiting',
        'n/v': 'nausea/vomiting',
        'etoh': 'alcohol',
        'nad': 'no acute distress',
        'nt': 'non-tender',
        'nd': 'non-distended',
        'rom': 'range of motion',
        'wt': 'weight',
        'ht': 'height',
        'temp': 'temperature',
        'hr': 'heart rate',
        'rr': 'respiratory rate',
        'bp': 'blood pressure',
        'cta': 'clear to auscultation',
        'rr': 'respiratory rate',
        'wnl': 'within normal limits',
    }
    
    # Common medical term corrections
    COMMON_TYPOS = {
        'pateint': 'patient',
        'patinet': 'patient',
        'paitent': 'patient',
        'hsitory': 'history',
        'hosiptal': 'hospital',
        'prescirption': 'prescription',
        'diagnoiss': 'diagnosis',
        'medicaiton': 'medication',
        'treatmnet': 'treatment',
        'examiniation': 'examination',
        'physicla': 'physical',
    }
    
    def __init__(self):
        """Initialize OCR corrector"""
        self.corrections_made: List[Tuple[str, str]] = []
    
    def correct_document(self, text: str) -> str:
        """
        Apply all OCR corrections to document text
        
        Args:
            text: Raw document text
            
        Returns:
            Corrected text
        """
        self.corrections_made = []
        
        # Apply corrections in order
        text = self._fix_numeric_patterns(text)
        text = self._fix_whitespace(text)
        text = self._fix_common_typos(text)
        text = self._standardize_abbreviations(text)
        text = self._fix_vital_signs(text)
        
        return text
    
    def _fix_numeric_patterns(self, text: str) -> str:
        """
        Fix OCR errors in numeric patterns (BP, dates, measurements)
        
        Args:
            text: Input text
            
        Returns:
            Text with corrected numeric patterns
        """
        # Fix blood pressure readings: "12O/8O" → "120/80"
        # Match pattern like "12O/8O" where O should be 0
        bp_pattern = r'\b(\d+)[OIl]/(\d*)[OIl]\b'
        
        def fix_bp(match):
            systolic = match.group(1).replace('O', '0').replace('I', '1').replace('l', '1')
            diastolic = match.group(2).replace('O', '0').replace('I', '1').replace('l', '1')
            old_value = match.group(0)
            new_value = f"{systolic}/{diastolic}"
            if old_value != new_value:
                self.corrections_made.append((old_value, new_value))
            return new_value
        
        text = re.sub(bp_pattern, fix_bp, text)
        
        # Fix temperature readings: "98.2F" ensure proper format
        temp_pattern = r'\b(\d+)[Oo]\.(\d+)\s*[fF]\b'
        
        def fix_temp(match):
            temp_val = match.group(1).replace('O', '0').replace('o', '0') + '.' + match.group(2)
            old_value = match.group(0)
            new_value = f"{temp_val}°F"
            if old_value != new_value:
                self.corrections_made.append((old_value, new_value))
            return new_value
        
        text = re.sub(temp_pattern, fix_temp, text)
        
        # Fix heart rate: "7O bpm" → "70 bpm"
        hr_pattern = r'\b(\d*)[OIl](\d*)\s*bpm\b'
        
        def fix_hr(match):
            hr_val = match.group(1).replace('O', '0').replace('I', '1').replace('l', '1') + \
                     match.group(2).replace('O', '0').replace('I', '1').replace('l', '1')
            old_value = match.group(0)
            new_value = f"{hr_val} bpm"
            if old_value != new_value:
                self.corrections_made.append((old_value, new_value))
            return new_value
        
        text = re.sub(hr_pattern, fix_hr, text, flags=re.IGNORECASE)
        
        return text
    
    def _fix_whitespace(self, text: str) -> str:
        """
        Normalize whitespace issues
        
        Args:
            text: Input text
            
        Returns:
            Text with normalized whitespace
        """
        # Remove multiple spaces
        text = re.sub(r' +', ' ', text)
        
        # Remove spaces before punctuation
        text = re.sub(r' +([.,;:])', r'\1', text)
        
        # Ensure space after punctuation (except in abbreviations)
        text = re.sub(r'([.,;:])([A-Z])', r'\1 \2', text)
        
        # Normalize line endings
        text = re.sub(r'\r\n', '\n', text)
        text = re.sub(r'\n{3,}', '\n\n', text)
        
        return text.strip()
    
    def _fix_common_typos(self, text: str) -> str:
        """
        Fix common medical term typos
        
        Args:
            text: Input text
            
        Returns:
            Text with corrected typos
        """
        for typo, correction in self.COMMON_TYPOS.items():
            pattern = r'\b' + re.escape(typo) + r'\b'
            if re.search(pattern, text, re.IGNORECASE):
                self.corrections_made.append((typo, correction))
                text = re.sub(pattern, correction, text, flags=re.IGNORECASE)
        
        return text
    
    def _standardize_abbreviations(self, text: str) -> str:
        """
        Standardize common medical abbreviations (optional - may want to keep abbreviated)
        
        Args:
            text: Input text
            
        Returns:
            Text with standardized abbreviations
        """
        # For now, we'll keep abbreviations as-is but normalize their format
        # This method can be expanded to expand abbreviations if needed
        
        # Standardize BP format
        text = re.sub(r'\bB\.?P\.?\s*:', 'BP:', text, flags=re.IGNORECASE)
        
        # Standardize HR format  
        text = re.sub(r'\bH\.?R\.?\s*:', 'HR:', text, flags=re.IGNORECASE)
        
        # Standardize Temp format
        text = re.sub(r'\bTemp\.?\s*:', 'Temp:', text, flags=re.IGNORECASE)
        
        return text
    
    def _fix_vital_signs(self, text: str) -> str:
        """
        Ensure vital signs are in consistent format
        
        Args:
            text: Input text
            
        Returns:
            Text with corrected vital signs format
        """
        # Ensure BP has proper format "120/80 mmHg"
        bp_pattern = r'BP:\s*(\d+)/(\d+)(?!\s*mmHg)'
        text = re.sub(bp_pattern, r'BP: \1/\2 mmHg', text)
        
        # Ensure HR has proper format "72 bpm"
        hr_pattern = r'HR:\s*(\d+)(?!\s*bpm)'
        text = re.sub(hr_pattern, r'HR: \1 bpm', text)
        
        # Ensure Temp has proper format "98.6°F" or "98.6 F"
        temp_pattern = r'Temp:\s*(\d+\.?\d*)\s*[fF](?!°)'
        text = re.sub(temp_pattern, r'Temp: \1°F', text)
        
        return text
    
    def get_corrections_summary(self) -> Dict[str, int]:
        """
        Get summary of corrections made
        
        Returns:
            Dictionary with correction type counts
        """
        summary = {
            'total_corrections': len(self.corrections_made),
            'unique_corrections': len(set(self.corrections_made)),
        }
        return summary


def correct_ocr_errors(text: str) -> Tuple[str, List[Tuple[str, str]]]:
    """
    Convenience function to correct OCR errors in text
    
    Args:
        text: Input text with potential OCR errors
        
    Returns:
        Tuple of (corrected_text, list of corrections made)
    """
    corrector = OCRCorrector()
    corrected_text = corrector.correct_document(text)
    return corrected_text, corrector.corrections_made
