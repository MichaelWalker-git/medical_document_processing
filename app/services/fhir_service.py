"""
FHIR R4 Conversion Service

Converts structured extraction results to FHIR R4 resources and bundles.
Uses the fhir.resources library for FHIR R4 compliance.
"""
import logging
from datetime import datetime
from typing import Dict, Any, List, Optional
from uuid import uuid4

from fhir.resources.bundle import Bundle, BundleEntry
from fhir.resources.patient import Patient
from fhir.resources.humanname import HumanName
from fhir.resources.condition import Condition
from fhir.resources.medicationrequest import MedicationRequest
from fhir.resources.observation import Observation, ObservationComponent
from fhir.resources.encounter import Encounter
from fhir.resources.careplan import CarePlan
from fhir.resources.allergyintolerance import AllergyIntolerance, AllergyIntoleranceReaction
from fhir.resources.codeableconcept import CodeableConcept
from fhir.resources.coding import Coding
from fhir.resources.quantity import Quantity
from fhir.resources.reference import Reference
from fhir.resources.identifier import Identifier
from fhir.resources.period import Period
from fhir.resources.dosage import Dosage

from app.schemas.extraction import ExtractionResultSchema

logger = logging.getLogger(__name__)


class FHIRConversionService:
    """Service for converting extraction results to FHIR R4 resources"""
    
    def __init__(self):
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")
    
    def convert_to_fhir_bundle(
        self,
        extraction: ExtractionResultSchema,
        bundle_type: str = "collection",
        validate: bool = True
    ) -> Dict[str, Any]:
        """
        Convert extraction result to FHIR R4 Bundle
        
        Args:
            extraction: Structured extraction result
            bundle_type: Type of bundle ('collection' or 'transaction')
            validate: Whether to validate resources against FHIR spec
            
        Returns:
            FHIR Bundle as dictionary
        """
        self.logger.info(f"Converting extraction for document {extraction.document_id} to FHIR")
        
        # Generate unique IDs for resources
        patient_id = f"patient-{extraction.document_id}"
        encounter_id = f"encounter-{extraction.document_id}"
        
        # Create resources
        entries: List[BundleEntry] = []
        
        # 1. Patient resource
        if extraction.patient:
            patient = self._create_patient_resource(extraction, patient_id)
            if patient:
                entries.append(BundleEntry(
                    fullUrl=f"urn:uuid:{patient_id}",
                    resource=patient
                ))
        
        # 2. Encounter resource (if we have encounter date)
        encounter_date = getattr(extraction, 'encounter_date', None)
        if encounter_date:
            encounter = self._create_encounter_resource(extraction, encounter_id, patient_id)
            if encounter:
                entries.append(BundleEntry(
                    fullUrl=f"urn:uuid:{encounter_id}",
                    resource=encounter
                ))
        
        # 3. Condition resources (diagnoses)
        for idx, diagnosis in enumerate(extraction.diagnoses):
            condition = self._create_condition_resource(
                diagnosis, 
                f"condition-{extraction.document_id}-{idx}",
                patient_id,
                encounter_id
            )
            if condition:
                entries.append(BundleEntry(
                    fullUrl=f"urn:uuid:condition-{extraction.document_id}-{idx}",
                    resource=condition
                ))
        
        # 4. MedicationRequest resources
        for idx, medication in enumerate(extraction.medications):
            med_request = self._create_medication_request_resource(
                medication,
                f"medication-{extraction.document_id}-{idx}",
                patient_id,
                encounter_id
            )
            if med_request:
                entries.append(BundleEntry(
                    fullUrl=f"urn:uuid:medication-{extraction.document_id}-{idx}",
                    resource=med_request
                ))
        
        # 5. Observation resources (vitals)
        if extraction.vitals:
            vital_observations = self._create_vital_observations(
                extraction.vitals,
                extraction.document_id,
                patient_id,
                encounter_id
            )
            for obs in vital_observations:
                obs_id = f"observation-{extraction.document_id}-{uuid4().hex[:8]}"
                entries.append(BundleEntry(
                    fullUrl=f"urn:uuid:{obs_id}",
                    resource=obs
                ))
        
        # 6. AllergyIntolerance resources (optional field)
        allergies = getattr(extraction, 'allergies', [])
        for idx, allergy in enumerate(allergies):
            allergy_resource = self._create_allergy_resource(
                allergy,
                f"allergy-{extraction.document_id}-{idx}",
                patient_id
            )
            if allergy_resource:
                entries.append(BundleEntry(
                    fullUrl=f"urn:uuid:allergy-{extraction.document_id}-{idx}",
                    resource=allergy_resource
                ))
        
        # 7. CarePlan resource (optional field)
        plan = getattr(extraction, 'plan', None)
        if plan:
            careplan = self._create_careplan_resource(
                plan,
                f"careplan-{extraction.document_id}",
                patient_id,
                encounter_id
            )
            if careplan:
                entries.append(BundleEntry(
                    fullUrl=f"urn:uuid:careplan-{extraction.document_id}",
                    resource=careplan
                ))
        
        # Create Bundle
        bundle = Bundle(
            type=bundle_type,
            entry=entries,
            timestamp=datetime.utcnow().isoformat() + "Z"
        )
        
        # Convert to dict
        bundle_dict = bundle.dict(exclude_none=True)
        
        self.logger.info(f"Created FHIR bundle with {len(entries)} resources")
        return bundle_dict
    
    def _create_patient_resource(
        self,
        extraction: ExtractionResultSchema,
        patient_id: str
    ) -> Optional[Patient]:
        """Create FHIR Patient resource"""
        try:
            patient_data = extraction.patient
            
            # Build name
            names = []
            if patient_data.name:
                names.append(HumanName(
                    text=patient_data.name,
                    family=patient_data.name.split()[-1] if " " in patient_data.name else patient_data.name,
                    given=[patient_data.name.split()[0]] if " " in patient_data.name else []
                ))
            
            # Build identifier
            identifiers = []
            if patient_data.patient_id:
                identifiers.append(Identifier(
                    system="urn:medical:patient:id",
                    value=patient_data.patient_id
                ))
            
            patient = Patient(
                id=patient_id,
                identifier=identifiers if identifiers else None,
                name=names if names else None,
                gender=patient_data.gender.lower() if patient_data.gender else None,
                birthDate=getattr(patient_data, 'date_of_birth', None)
            )
            
            return patient
        except Exception as e:
            self.logger.error(f"Error creating Patient resource: {e}")
            return None
    
    def _create_encounter_resource(
        self,
        extraction: ExtractionResultSchema,
        encounter_id: str,
        patient_id: str
    ) -> Optional[Encounter]:
        """Create FHIR Encounter resource"""
        try:
            encounter = Encounter(
                id=encounter_id,
                status="finished",
                class_fhir=Coding(
                    system="http://terminology.hl7.org/CodeSystem/v3-ActCode",
                    code="AMB",
                    display="ambulatory"
                ),
                subject=Reference(reference=f"urn:uuid:{patient_id}"),
                period=Period(start=extraction.encounter_date) if extraction.encounter_date else None
            )
            
            return encounter
        except Exception as e:
            self.logger.error(f"Error creating Encounter resource: {e}")
            return None
    
    def _create_condition_resource(
        self,
        diagnosis: Dict[str, Any],
        condition_id: str,
        patient_id: str,
        encounter_id: str
    ) -> Optional[Condition]:
        """Create FHIR Condition resource"""
        try:
            # Build code
            codings = []
            if diagnosis.get("icd10_codes"):
                for code_info in diagnosis["icd10_codes"]:
                    codings.append(Coding(
                        system="http://hl7.org/fhir/sid/icd-10",
                        code=code_info.get("code"),
                        display=code_info.get("description")
                    ))
            
            # Fallback to text
            if not codings:
                codings.append(Coding(
                    system="http://snomed.info/sct",
                    display=diagnosis.get("text")
                ))
            
            code = CodeableConcept(
                coding=codings,
                text=diagnosis.get("text")
            )
            
            # Determine verification status
            verification_status = "confirmed"
            if diagnosis.get("is_provisional"):
                verification_status = "provisional"
            
            condition = Condition(
                id=condition_id,
                clinicalStatus=CodeableConcept(
                    coding=[Coding(
                        system="http://terminology.hl7.org/CodeSystem/condition-clinical",
                        code="active"
                    )]
                ),
                verificationStatus=CodeableConcept(
                    coding=[Coding(
                        system="http://terminology.hl7.org/CodeSystem/condition-ver-status",
                        code=verification_status
                    )]
                ),
                code=code,
                subject=Reference(reference=f"urn:uuid:{patient_id}"),
                encounter=Reference(reference=f"urn:uuid:{encounter_id}") if encounter_id else None
            )
            
            return condition
        except Exception as e:
            self.logger.error(f"Error creating Condition resource: {e}")
            return None
    
    def _create_medication_request_resource(
        self,
        medication: Dict[str, Any],
        medication_id: str,
        patient_id: str,
        encounter_id: str
    ) -> Optional[MedicationRequest]:
        """Create FHIR MedicationRequest resource"""
        try:
            # Build medication code
            codings = []
            if medication.get("rxnorm_codes"):
                for code_info in medication["rxnorm_codes"]:
                    codings.append(Coding(
                        system="http://www.nlm.nih.gov/research/umls/rxnorm",
                        code=code_info.get("code"),
                        display=code_info.get("description")
                    ))
            
            if not codings:
                codings.append(Coding(display=medication.get("text")))
            
            medication_code = CodeableConcept(
                coding=codings,
                text=medication.get("text")
            )
            
            # Build dosage instruction
            dosage_instructions = []
            if medication.get("dosage") or medication.get("frequency"):
                dosage = Dosage(
                    text=f"{medication.get('dosage', '')} {medication.get('frequency', '')}".strip(),
                    route=CodeableConcept(text=medication.get("route")) if medication.get("route") else None
                )
                dosage_instructions.append(dosage)
            
            med_request = MedicationRequest(
                id=medication_id,
                status="active",
                intent="order",
                medicationCodeableConcept=medication_code,
                subject=Reference(reference=f"urn:uuid:{patient_id}"),
                encounter=Reference(reference=f"urn:uuid:{encounter_id}") if encounter_id else None,
                dosageInstruction=dosage_instructions if dosage_instructions else None
            )
            
            return med_request
        except Exception as e:
            self.logger.error(f"Error creating MedicationRequest resource: {e}")
            return None
    
    def _create_vital_observations(
        self,
        vitals: Dict[str, Any],
        document_id: int,
        patient_id: str,
        encounter_id: str
    ) -> List[Observation]:
        """Create FHIR Observation resources for vitals"""
        observations = []
        
        # Blood Pressure (special case - has components)
        if vitals.get("blood_pressure"):
            bp = vitals["blood_pressure"]
            try:
                components = []
                if bp.get("value"):
                    # Systolic
                    components.append(ObservationComponent(
                        code=CodeableConcept(
                            coding=[Coding(
                                system="http://loinc.org",
                                code="8480-6",
                                display="Systolic blood pressure"
                            )]
                        ),
                        valueQuantity=Quantity(
                            value=bp["value"]["systolic"],
                            unit="mmHg",
                            system="http://unitsofmeasure.org",
                            code="mm[Hg]"
                        )
                    ))
                    # Diastolic
                    components.append(ObservationComponent(
                        code=CodeableConcept(
                            coding=[Coding(
                                system="http://loinc.org",
                                code="8462-4",
                                display="Diastolic blood pressure"
                            )]
                        ),
                        valueQuantity=Quantity(
                            value=bp["value"]["diastolic"],
                            unit="mmHg",
                            system="http://unitsofmeasure.org",
                            code="mm[Hg]"
                        )
                    ))
                
                bp_obs = Observation(
                    status="final",
                    code=CodeableConcept(
                        coding=[Coding(
                            system="http://loinc.org",
                            code="85354-9",
                            display="Blood pressure"
                        )]
                    ),
                    subject=Reference(reference=f"urn:uuid:{patient_id}"),
                    encounter=Reference(reference=f"urn:uuid:{encounter_id}") if encounter_id else None,
                    component=components if components else None
                )
                observations.append(bp_obs)
            except Exception as e:
                self.logger.error(f"Error creating BP observation: {e}")
        
        # Heart Rate
        if vitals.get("heart_rate"):
            hr = vitals["heart_rate"]
            try:
                hr_obs = Observation(
                    status="final",
                    code=CodeableConcept(
                        coding=[Coding(
                            system="http://loinc.org",
                            code="8867-4",
                            display="Heart rate"
                        )]
                    ),
                    subject=Reference(reference=f"urn:uuid:{patient_id}"),
                    encounter=Reference(reference=f"urn:uuid:{encounter_id}") if encounter_id else None,
                    valueQuantity=Quantity(
                        value=hr.get("value"),
                        unit=hr.get("unit", "bpm"),
                        system="http://unitsofmeasure.org",
                        code="/min"
                    )
                )
                observations.append(hr_obs)
            except Exception as e:
                self.logger.error(f"Error creating HR observation: {e}")
        
        # Temperature
        if vitals.get("temperature"):
            temp = vitals["temperature"]
            try:
                temp_obs = Observation(
                    status="final",
                    code=CodeableConcept(
                        coding=[Coding(
                            system="http://loinc.org",
                            code="8310-5",
                            display="Body temperature"
                        )]
                    ),
                    subject=Reference(reference=f"urn:uuid:{patient_id}"),
                    encounter=Reference(reference=f"urn:uuid:{encounter_id}") if encounter_id else None,
                    valueQuantity=Quantity(
                        value=temp.get("value"),
                        unit=temp.get("unit", "°F"),
                        system="http://unitsofmeasure.org",
                        code="[degF]"
                    )
                )
                observations.append(temp_obs)
            except Exception as e:
                self.logger.error(f"Error creating temp observation: {e}")
        
        # Respiratory Rate
        if vitals.get("respiratory_rate"):
            rr = vitals["respiratory_rate"]
            try:
                rr_obs = Observation(
                    status="final",
                    code=CodeableConcept(
                        coding=[Coding(
                            system="http://loinc.org",
                            code="9279-1",
                            display="Respiratory rate"
                        )]
                    ),
                    subject=Reference(reference=f"urn:uuid:{patient_id}"),
                    encounter=Reference(reference=f"urn:uuid:{encounter_id}") if encounter_id else None,
                    valueQuantity=Quantity(
                        value=rr.get("value"),
                        unit=rr.get("unit", "/min"),
                        system="http://unitsofmeasure.org",
                        code="/min"
                    )
                )
                observations.append(rr_obs)
            except Exception as e:
                self.logger.error(f"Error creating RR observation: {e}")
        
        # Oxygen Saturation
        if vitals.get("oxygen_saturation"):
            o2 = vitals["oxygen_saturation"]
            try:
                o2_obs = Observation(
                    status="final",
                    code=CodeableConcept(
                        coding=[Coding(
                            system="http://loinc.org",
                            code="2708-6",
                            display="Oxygen saturation"
                        )]
                    ),
                    subject=Reference(reference=f"urn:uuid:{patient_id}"),
                    encounter=Reference(reference=f"urn:uuid:{encounter_id}") if encounter_id else None,
                    valueQuantity=Quantity(
                        value=o2.get("value"),
                        unit=o2.get("unit", "%"),
                        system="http://unitsofmeasure.org",
                        code="%"
                    )
                )
                observations.append(o2_obs)
            except Exception as e:
                self.logger.error(f"Error creating O2 observation: {e}")
        
        # Weight
        if vitals.get("weight"):
            weight = vitals["weight"]
            try:
                weight_obs = Observation(
                    status="final",
                    code=CodeableConcept(
                        coding=[Coding(
                            system="http://loinc.org",
                            code="29463-7",
                            display="Body weight"
                        )]
                    ),
                    subject=Reference(reference=f"urn:uuid:{patient_id}"),
                    encounter=Reference(reference=f"urn:uuid:{encounter_id}") if encounter_id else None,
                    valueQuantity=Quantity(
                        value=weight.get("value"),
                        unit=weight.get("unit", "lbs"),
                        system="http://unitsofmeasure.org",
                        code="[lb_av]"
                    )
                )
                observations.append(weight_obs)
            except Exception as e:
                self.logger.error(f"Error creating weight observation: {e}")
        
        return observations
    
    def _create_allergy_resource(
        self,
        allergy: Dict[str, Any],
        allergy_id: str,
        patient_id: str
    ) -> Optional[AllergyIntolerance]:
        """Create FHIR AllergyIntolerance resource"""
        try:
            # Build reaction
            reactions = []
            if allergy.get("reaction"):
                reactions.append(AllergyIntoleranceReaction(
                    manifestation=[CodeableConcept(text=allergy["reaction"])]
                ))
            
            allergy_resource = AllergyIntolerance(
                id=allergy_id,
                clinicalStatus=CodeableConcept(
                    coding=[Coding(
                        system="http://terminology.hl7.org/CodeSystem/allergyintolerance-clinical",
                        code="active"
                    )]
                ),
                verificationStatus=CodeableConcept(
                    coding=[Coding(
                        system="http://terminology.hl7.org/CodeSystem/allergyintolerance-verification",
                        code="confirmed"
                    )]
                ),
                code=CodeableConcept(text=allergy.get("allergen")),
                patient=Reference(reference=f"urn:uuid:{patient_id}"),
                reaction=reactions if reactions else None
            )
            
            return allergy_resource
        except Exception as e:
            self.logger.error(f"Error creating AllergyIntolerance resource: {e}")
            return None
    
    def _create_careplan_resource(
        self,
        plan_items: List[Dict[str, Any]],
        careplan_id: str,
        patient_id: str,
        encounter_id: str
    ) -> Optional[CarePlan]:
        """Create FHIR CarePlan resource"""
        try:
            # Build description from plan items
            description_text = "\n".join([item.get("details", "") for item in plan_items])
            
            careplan = CarePlan(
                id=careplan_id,
                status="active",
                intent="plan",
                subject=Reference(reference=f"urn:uuid:{patient_id}"),
                encounter=Reference(reference=f"urn:uuid:{encounter_id}") if encounter_id else None,
                description=description_text if description_text else None
            )
            
            return careplan
        except Exception as e:
            self.logger.error(f"Error creating CarePlan resource: {e}")
            return None
