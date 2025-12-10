"""
Clinical data parsing utilities for medical documents
"""
import re
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass, field


@dataclass
class VitalSign:
    """Single vital sign measurement"""
    value: Any
    unit: Optional[str] = None
    confidence: float = 0.0
    raw_text: Optional[str] = None


@dataclass
class Diagnosis:
    """Diagnosis information"""
    text: str
    is_provisional: bool = False
    confidence: float = 0.0
    section: Optional[str] = None


@dataclass
class Medication:
    """Medication information"""
    name: str
    dosage: Optional[str] = None
    frequency: Optional[str] = None
    route: Optional[str] = None
    confidence: float = 0.0
    is_vague: bool = False


@dataclass
class ClinicalData:
    """Complete clinical data extraction"""
    vitals: Dict[str, VitalSign] = field(default_factory=dict)
    diagnoses: List[Diagnosis] = field(default_factory=list)
    medications: List[Medication] = field(default_factory=list)


class ClinicalParser:
    """Parses clinical information from medical documents"""
    
    # Vital signs patterns
    VITAL_PATTERNS = {
        'blood_pressure': [
            r'BP:\s*(\d{2,3})/(\d{2,3})\s*(?:mmHg)?',
            r'Blood\s+Pressure:\s*(\d{2,3})/(\d{2,3})\s*(?:mmHg)?',
            r'B\.P\.:\s*(\d{2,3})/(\d{2,3})\s*(?:mmHg)?',
        ],
        'heart_rate': [
            r'HR:\s*(\d{2,3})\s*(?:bpm)?',
            r'Heart\s+Rate:\s*(\d{2,3})\s*(?:bpm)?',
            r'Pulse:\s*(\d{2,3})\s*(?:bpm)?',
        ],
        'temperature': [
            r'Temp(?:erature)?:\s*(\d{2,3}\.?\d*)\s*°?([FC])',
            r'T:\s*(\d{2,3}\.?\d*)\s*°?([FC])',
        ],
        'respiratory_rate': [
            r'RR:\s*(\d{1,2})\s*(?:breaths?/min)?',
            r'Respiratory\s+Rate:\s*(\d{1,2})\s*(?:breaths?/min)?',
            r'Resp:\s*(\d{1,2})\s*(?:breaths?/min)?',
        ],
        'weight': [
            r'(?:Weight|Wt):\s*(\d{2,3}\.?\d*)\s*(lbs?|kg)',
            r'(\d{2,3}\.?\d*)\s*(lbs?|kg)(?:\s+weight)?',
        ],
        'height': [
            r'(?:Height|Ht):\s*(\d)\'\s*(\d{1,2})"?',  # 5'10"
            r'(?:Height|Ht):\s*(\d{2,3})\s*(cm|in)',
        ],
        'bmi': [
            r'BMI:\s*(\d{2}\.?\d*)',
            r'Body\s+Mass\s+Index:\s*(\d{2}\.?\d*)',
        ],
        'oxygen_saturation': [
            r'O2\s+Sat:\s*(\d{2,3})%?',
            r'SpO2:\s*(\d{2,3})%?',
            r'Oxygen\s+Saturation:\s*(\d{2,3})%?',
        ],
    }
    
    # Provisional diagnosis indicators
    PROVISIONAL_INDICATORS = [
        'possible', 'probable', 'suspected', 'rule out', 'r/o',
        'differential', 'consider', 'likely', 'may be', 'could be',
        'pending', 'to be determined', 'tbd', 'uncertain',
    ]
    
    # Vague medication terms
    VAGUE_MEDICATION_TERMS = [
        'pain medication', 'pain medicine', 'antibiotic',
        'as needed', 'prn', 'over-the-counter', 'otc',
        'home medications', 'current medications',
    ]
    
    def __init__(self):
        """Initialize clinical parser"""
        pass
    
    def parse_clinical_data(self, text: str) -> ClinicalData:
        """
        Extract all clinical data from text
        
        Args:
            text: Medical document text
            
        Returns:
            ClinicalData object with extracted information
        """
        clinical_data = ClinicalData()
        
        # Extract vitals
        clinical_data.vitals = self._extract_vitals(text)
        
        # Extract diagnoses
        clinical_data.diagnoses = self._extract_diagnoses(text)
        
        # Extract medications
        clinical_data.medications = self._extract_medications(text)
        
        return clinical_data
    
    def _extract_vitals(self, text: str) -> Dict[str, VitalSign]:
        """
        Extract vital signs from text
        
        Args:
            text: Input text
            
        Returns:
            Dictionary of vital signs
        """
        vitals = {}
        
        # Blood Pressure
        bp = self._extract_blood_pressure(text)
        if bp:
            vitals['blood_pressure'] = bp
        
        # Heart Rate
        hr = self._extract_heart_rate(text)
        if hr:
            vitals['heart_rate'] = hr
        
        # Temperature
        temp = self._extract_temperature(text)
        if temp:
            vitals['temperature'] = temp
        
        # Respiratory Rate
        rr = self._extract_respiratory_rate(text)
        if rr:
            vitals['respiratory_rate'] = rr
        
        # Weight
        weight = self._extract_weight(text)
        if weight:
            vitals['weight'] = weight
        
        # Height
        height = self._extract_height(text)
        if height:
            vitals['height'] = height
        
        # BMI
        bmi = self._extract_bmi(text)
        if bmi:
            vitals['bmi'] = bmi
        
        # Oxygen Saturation
        o2_sat = self._extract_oxygen_saturation(text)
        if o2_sat:
            vitals['oxygen_saturation'] = o2_sat
        
        return vitals
    
    def _extract_blood_pressure(self, text: str) -> Optional[VitalSign]:
        """Extract blood pressure"""
        for pattern in self.VITAL_PATTERNS['blood_pressure']:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                systolic = int(match.group(1))
                diastolic = int(match.group(2))
                
                # Validate range
                if 50 <= systolic <= 250 and 30 <= diastolic <= 150:
                    return VitalSign(
                        value={'systolic': systolic, 'diastolic': diastolic},
                        unit='mmHg',
                        confidence=0.95,
                        raw_text=match.group(0)
                    )
        return None
    
    def _extract_heart_rate(self, text: str) -> Optional[VitalSign]:
        """Extract heart rate"""
        for pattern in self.VITAL_PATTERNS['heart_rate']:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                hr = int(match.group(1))
                
                # Validate range
                if 30 <= hr <= 250:
                    return VitalSign(
                        value=hr,
                        unit='bpm',
                        confidence=0.95,
                        raw_text=match.group(0)
                    )
        return None
    
    def _extract_temperature(self, text: str) -> Optional[VitalSign]:
        """Extract temperature"""
        for pattern in self.VITAL_PATTERNS['temperature']:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                temp = float(match.group(1))
                unit = match.group(2).upper()
                
                # Validate range based on unit
                if unit == 'F' and 95.0 <= temp <= 110.0:
                    return VitalSign(
                        value=temp,
                        unit='°F',
                        confidence=0.95,
                        raw_text=match.group(0)
                    )
                elif unit == 'C' and 35.0 <= temp <= 43.0:
                    return VitalSign(
                        value=temp,
                        unit='°C',
                        confidence=0.95,
                        raw_text=match.group(0)
                    )
        return None
    
    def _extract_respiratory_rate(self, text: str) -> Optional[VitalSign]:
        """Extract respiratory rate"""
        for pattern in self.VITAL_PATTERNS['respiratory_rate']:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                rr = int(match.group(1))
                
                # Validate range
                if 8 <= rr <= 40:
                    return VitalSign(
                        value=rr,
                        unit='breaths/min',
                        confidence=0.90,
                        raw_text=match.group(0)
                    )
        return None
    
    def _extract_weight(self, text: str) -> Optional[VitalSign]:
        """Extract weight"""
        for pattern in self.VITAL_PATTERNS['weight']:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                weight = float(match.group(1))
                unit = match.group(2).lower()
                
                # Validate range
                if unit in ['lb', 'lbs'] and 50 <= weight <= 500:
                    return VitalSign(
                        value=weight,
                        unit='lbs',
                        confidence=0.90,
                        raw_text=match.group(0)
                    )
                elif unit == 'kg' and 20 <= weight <= 250:
                    return VitalSign(
                        value=weight,
                        unit='kg',
                        confidence=0.90,
                        raw_text=match.group(0)
                    )
        return None
    
    def _extract_height(self, text: str) -> Optional[VitalSign]:
        """Extract height"""
        # Try feet/inches format first
        pattern = self.VITAL_PATTERNS['height'][0]
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            feet = int(match.group(1))
            inches = int(match.group(2))
            
            if 3 <= feet <= 8 and 0 <= inches <= 11:
                total_inches = feet * 12 + inches
                return VitalSign(
                    value={'feet': feet, 'inches': inches, 'total_inches': total_inches},
                    unit='ft/in',
                    confidence=0.95,
                    raw_text=match.group(0)
                )
        
        # Try cm/in format
        pattern = self.VITAL_PATTERNS['height'][1]
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            height = float(match.group(1))
            unit = match.group(2).lower()
            
            if unit == 'cm' and 100 <= height <= 250:
                return VitalSign(
                    value=height,
                    unit='cm',
                    confidence=0.90,
                    raw_text=match.group(0)
                )
            elif unit == 'in' and 36 <= height <= 96:
                return VitalSign(
                    value=height,
                    unit='in',
                    confidence=0.90,
                    raw_text=match.group(0)
                )
        
        return None
    
    def _extract_bmi(self, text: str) -> Optional[VitalSign]:
        """Extract BMI"""
        for pattern in self.VITAL_PATTERNS['bmi']:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                bmi = float(match.group(1))
                
                # Validate range
                if 10.0 <= bmi <= 70.0:
                    return VitalSign(
                        value=bmi,
                        unit=None,
                        confidence=0.95,
                        raw_text=match.group(0)
                    )
        return None
    
    def _extract_oxygen_saturation(self, text: str) -> Optional[VitalSign]:
        """Extract oxygen saturation"""
        for pattern in self.VITAL_PATTERNS['oxygen_saturation']:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                o2_sat = int(match.group(1))
                
                # Validate range
                if 70 <= o2_sat <= 100:
                    return VitalSign(
                        value=o2_sat,
                        unit='%',
                        confidence=0.95,
                        raw_text=match.group(0)
                    )
        return None
    
    def _extract_diagnoses(self, text: str) -> List[Diagnosis]:
        """
        Extract diagnoses from Assessment section
        
        Args:
            text: Input text
            
        Returns:
            List of diagnoses
        """
        diagnoses = []
        
        # Find Assessment section
        assessment_section = self._extract_section(text, 'A')
        if not assessment_section:
            return diagnoses
        
        # Split by line or numbered list
        lines = re.split(r'\n|(?:\d+\.)', assessment_section)
        
        for line in lines:
            line = line.strip()
            if not line or len(line) < 5:
                continue
            
            # Skip common headers
            if line.lower().startswith(('assessment', 'a:', 'diagnosis')):
                continue
            
            # Determine if provisional
            is_provisional = self._is_provisional_diagnosis(line)
            
            # Calculate confidence
            confidence = 0.7 if is_provisional else 0.9
            
            diagnoses.append(Diagnosis(
                text=line,
                is_provisional=is_provisional,
                confidence=confidence,
                section='Assessment'
            ))
        
        return diagnoses
    
    def _is_provisional_diagnosis(self, text: str) -> bool:
        """Check if diagnosis is provisional"""
        text_lower = text.lower()
        return any(indicator in text_lower for indicator in self.PROVISIONAL_INDICATORS)
    
    def _extract_medications(self, text: str) -> List[Medication]:
        """
        Extract medications from Plan section
        
        Args:
            text: Input text
            
        Returns:
            List of medications
        """
        medications = []
        
        # Find Plan section
        plan_section = self._extract_section(text, 'P')
        if not plan_section:
            return medications
        
        # Look for medication patterns
        med_patterns = [
            r'(?:Start|Continue|Rx:?)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)\s+(\d+\s*mg)?\s*(.*?)(?:\n|$)',
            r'([A-Z][a-z]+(?:ine|ol|in|ate))\s+(\d+\s*mg)?\s*(.*?)(?:\n|$)',
            r'(?:Prescribed?|Recommend)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)',
        ]
        
        for pattern in med_patterns:
            matches = re.finditer(pattern, plan_section, re.IGNORECASE)
            for match in matches:
                name = match.group(1).strip()
                dosage = match.group(2).strip() if len(match.groups()) > 1 and match.group(2) else None
                additional = match.group(3).strip() if len(match.groups()) > 2 and match.group(3) else None
                
                # Check if vague
                is_vague = self._is_vague_medication(name)
                
                # Parse frequency and route from additional text
                frequency = None
                route = None
                if additional:
                    frequency = self._extract_frequency(additional)
                    route = self._extract_route(additional)
                
                confidence = 0.6 if is_vague else 0.85
                
                medications.append(Medication(
                    name=name,
                    dosage=dosage,
                    frequency=frequency,
                    route=route,
                    confidence=confidence,
                    is_vague=is_vague
                ))
        
        return medications
    
    def _is_vague_medication(self, name: str) -> bool:
        """Check if medication name is vague"""
        name_lower = name.lower()
        return any(term in name_lower for term in self.VAGUE_MEDICATION_TERMS)
    
    def _extract_frequency(self, text: str) -> Optional[str]:
        """Extract medication frequency"""
        freq_patterns = [
            r'(once|twice|three times|four times)\s+(?:a\s+)?day',
            r'(q\d+h)',  # q6h, q8h
            r'(qd|bid|tid|qid)',
            r'(daily|weekly|monthly)',
            r'(as needed|prn)',
        ]
        
        for pattern in freq_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group(1)
        
        return None
    
    def _extract_route(self, text: str) -> Optional[str]:
        """Extract medication route"""
        route_patterns = [
            r'\b(oral|po|by mouth)\b',
            r'\b(iv|intravenous)\b',
            r'\b(im|intramuscular)\b',
            r'\b(topical)\b',
            r'\b(sublingual)\b',
        ]
        
        for pattern in route_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group(1)
        
        return None
    
    def _extract_section(self, text: str, section_key: str) -> Optional[str]:
        """
        Extract specific SOAP section
        
        Args:
            text: Full document text
            section_key: Section key (S, O, A, P)
            
        Returns:
            Section text if found
        """
        # Try finding section with key
        pattern = rf'^{section_key}:(.+?)(?=^[SOAP]:|$)'
        match = re.search(pattern, text, re.MULTILINE | re.DOTALL)
        
        if match:
            return match.group(1).strip()
        
        # Try alternative patterns
        section_names = {
            'S': ['Subjective', 'Chief Complaint'],
            'O': ['Objective', 'Physical Exam', 'Examination'],
            'A': ['Assessment', 'Diagnosis'],
            'P': ['Plan', 'Treatment Plan'],
        }
        
        for alt_name in section_names.get(section_key, []):
            pattern = rf'{alt_name}:(.+?)(?=\n\n[A-Z]|$)'
            match = re.search(pattern, text, re.IGNORECASE | re.DOTALL)
            if match:
                return match.group(1).strip()
        
        return None


def parse_clinical_information(text: str) -> Dict[str, Any]:
    """
    Convenience function to parse clinical information
    
    Args:
        text: Medical document text
        
    Returns:
        Dictionary with parsed clinical data
    """
    parser = ClinicalParser()
    clinical_data = parser.parse_clinical_data(text)
    
    # Convert to dict for JSON serialization
    return {
        'vitals': {
            key: {
                'value': vital.value,
                'unit': vital.unit,
                'confidence': vital.confidence,
            }
            for key, vital in clinical_data.vitals.items()
        },
        'diagnoses': [
            {
                'text': dx.text,
                'is_provisional': dx.is_provisional,
                'confidence': dx.confidence,
            }
            for dx in clinical_data.diagnoses
        ],
        'medications': [
            {
                'name': med.name,
                'dosage': med.dosage,
                'frequency': med.frequency,
                'route': med.route,
                'confidence': med.confidence,
                'is_vague': med.is_vague,
            }
            for med in clinical_data.medications
        ],
    }
