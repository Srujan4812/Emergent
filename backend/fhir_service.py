from typing import Dict, List, Any, Optional
from datetime import datetime
import uuid
from models import NAMASTECode, ICD11Code, FHIRBundle

class FHIRService:
    """Service for creating and managing FHIR R4 bundles for healthcare interoperability"""
    
    def create_namaste_condition_resource(self, namaste_code: NAMASTECode) -> Dict[str, Any]:
        """Create a FHIR Condition resource from NAMASTE code"""
        
        # Create coding for NAMASTE system
        coding = [{
            "system": "http://namaste.gov.in/ayush",
            "code": namaste_code.code,
            "display": namaste_code.disorder_name,
            "version": "3.0"
        }]
        
        # Add Sanskrit term if available
        if namaste_code.sanskrit_term:
            coding.append({
                "system": "http://namaste.gov.in/ayush/sanskrit",
                "code": namaste_code.code,
                "display": namaste_code.sanskrit_term,
                "version": "3.0"
            })
        
        condition = {
            "resourceType": "Condition",
            "id": f"namaste-{namaste_code.code}",
            "meta": {
                "versionId": "1",
                "lastUpdated": datetime.utcnow().isoformat() + "Z",
                "profile": ["http://hl7.org/fhir/StructureDefinition/Condition"]
            },
            "identifier": [{
                "use": "official",
                "system": "http://namaste.gov.in/ayush",
                "value": namaste_code.code
            }],
            "category": [{
                "coding": [{
                    "system": "http://terminology.hl7.org/CodeSystem/condition-category",
                    "code": "encounter-diagnosis",
                    "display": "Encounter Diagnosis"
                }],
                "text": "Traditional Medicine Classification"
            }],
            "code": {
                "coding": coding,
                "text": namaste_code.disorder_name
            },
            "subject": {
                "reference": "Patient/example",
                "display": "Patient"
            },
            "recordedDate": datetime.utcnow().isoformat() + "Z",
            "note": [{
                "text": f"Description: {namaste_code.description}"
            }],
            "extension": [
                {
                    "url": "http://namaste.gov.in/fhir/extension/category",
                    "valueString": namaste_code.category
                },
                {
                    "url": "http://namaste.gov.in/fhir/extension/system",
                    "valueString": namaste_code.system
                }
            ]
        }
        
        # Add optional fields
        if namaste_code.age_group:
            condition["extension"].append({
                "url": "http://namaste.gov.in/fhir/extension/age-group",
                "valueString": namaste_code.age_group
            })
        
        if namaste_code.gender:
            condition["extension"].append({
                "url": "http://namaste.gov.in/fhir/extension/gender",
                "valueString": namaste_code.gender
            })
        
        if namaste_code.prevalence:
            condition["extension"].append({
                "url": "http://namaste.gov.in/fhir/extension/prevalence",
                "valueString": namaste_code.prevalence
            })
        
        if namaste_code.treatment_priority:
            condition["extension"].append({
                "url": "http://namaste.gov.in/fhir/extension/treatment-priority",
                "valueString": namaste_code.treatment_priority
            })
        
        return condition
    
    def create_icd11_condition_resource(self, icd11_code: ICD11Code) -> Dict[str, Any]:
        """Create a FHIR Condition resource from ICD-11 code"""
        
        coding = [{
            "system": "http://id.who.int/icd/release/11/mms",
            "code": icd11_code.code if icd11_code.code else icd11_code.id.split('/')[-1],
            "display": icd11_code.title,
            "version": "2024-01"
        }]
        
        condition = {
            "resourceType": "Condition",
            "id": f"icd11-{icd11_code.code if icd11_code.code else icd11_code.id.split('/')[-1]}",
            "meta": {
                "versionId": "1",
                "lastUpdated": datetime.utcnow().isoformat() + "Z",
                "profile": ["http://hl7.org/fhir/StructureDefinition/Condition"]
            },
            "identifier": [{
                "use": "official",
                "system": "http://id.who.int/icd/release/11/mms",
                "value": icd11_code.code if icd11_code.code else icd11_code.id
            }],
            "category": [{
                "coding": [{
                    "system": "http://terminology.hl7.org/CodeSystem/condition-category",
                    "code": "encounter-diagnosis",
                    "display": "Encounter Diagnosis"
                }],
                "text": "ICD-11 Classification"
            }],
            "code": {
                "coding": coding,
                "text": icd11_code.title
            },
            "subject": {
                "reference": "Patient/example",
                "display": "Patient"
            },
            "recordedDate": datetime.utcnow().isoformat() + "Z"
        }
        
        # Add definition if available
        if icd11_code.definition:
            condition["note"] = [{
                "text": f"Definition: {icd11_code.definition}"
            }]
        
        # Add synonyms as additional codings
        if icd11_code.synonyms:
            for synonym in icd11_code.synonyms[:5]:  # Limit to 5 synonyms
                condition["code"]["coding"].append({
                    "system": "http://id.who.int/icd/release/11/mms/synonyms",
                    "display": synonym
                })
        
        return condition
    
    def create_concept_map_resource(self, namaste_code: str, icd11_code: str, mapping_id: str) -> Dict[str, Any]:
        """Create a FHIR ConceptMap resource for the mapping relationship"""
        
        concept_map = {
            "resourceType": "ConceptMap",
            "id": f"mapping-{mapping_id}",
            "meta": {
                "versionId": "1",
                "lastUpdated": datetime.utcnow().isoformat() + "Z",
                "profile": ["http://hl7.org/fhir/StructureDefinition/ConceptMap"]
            },
            "url": f"http://namaste.gov.in/fhir/ConceptMap/namaste-icd11-{mapping_id}",
            "identifier": [{
                "system": "http://namaste.gov.in/fhir/mapping",
                "value": mapping_id
            }],
            "version": "1.0",
            "name": "NAMASTEToICD11Mapping",
            "title": "NAMASTE to ICD-11 Concept Mapping",
            "status": "active",
            "experimental": False,
            "date": datetime.utcnow().isoformat() + "Z",
            "publisher": "NAMASTE Interoperability System",
            "description": "Mapping between NAMASTE (AYUSH) codes and ICD-11 codes for healthcare interoperability",
            "sourceUri": "http://namaste.gov.in/ayush",
            "targetUri": "http://id.who.int/icd/release/11/mms",
            "group": [{
                "source": "http://namaste.gov.in/ayush",
                "target": "http://id.who.int/icd/release/11/mms",
                "element": [{
                    "code": namaste_code,
                    "target": [{
                        "code": icd11_code,
                        "equivalence": "equivalent",
                        "comment": "Mapped through NAMASTE interoperability bridge"
                    }]
                }]
            }]
        }
        
        return concept_map
    
    def create_linked_bundle(
        self, 
        namaste_code: NAMASTECode, 
        icd11_code: ICD11Code, 
        mapping_id: str
    ) -> FHIRBundle:
        """Create a FHIR Bundle linking NAMASTE and ICD-11 condition resources"""
        
        bundle_id = str(uuid.uuid4())
        
        # Create individual resources
        namaste_condition = self.create_namaste_condition_resource(namaste_code)
        icd11_condition = self.create_icd11_condition_resource(icd11_code)
        concept_map = self.create_concept_map_resource(
            namaste_code.code, 
            icd11_code.code if icd11_code.code else icd11_code.id.split('/')[-1], 
            mapping_id
        )
        
        # Create bundle entries
        entries = [
            {
                "fullUrl": f"urn:uuid:{namaste_condition['id']}",
                "resource": namaste_condition
            },
            {
                "fullUrl": f"urn:uuid:{icd11_condition['id']}",
                "resource": icd11_condition
            },
            {
                "fullUrl": f"urn:uuid:{concept_map['id']}",
                "resource": concept_map
            }
        ]
        
        bundle = {
            "resourceType": "Bundle",
            "id": bundle_id,
            "meta": {
                "versionId": "1",
                "lastUpdated": datetime.utcnow().isoformat() + "Z",
                "profile": ["http://hl7.org/fhir/StructureDefinition/Bundle"]
            },
            "identifier": {
                "system": "http://namaste.gov.in/fhir/bundle",
                "value": bundle_id
            },
            "type": "collection",
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "total": len(entries),
            "entry": entries
        }
        
        return FHIRBundle(
            id=bundle_id,
            resource_type="Bundle",
            type="collection",
            entry=entries,
            linked_codes={
                "namaste": namaste_code.code,
                "icd11": icd11_code.code if icd11_code.code else icd11_code.id.split('/')[-1]
            }
        )
    
    def validate_fhir_bundle(self, bundle: Dict[str, Any]) -> Dict[str, Any]:
        """Validate FHIR bundle structure and content"""
        
        validation_result = {
            "valid": True,
            "errors": [],
            "warnings": []
        }
        
        # Basic structure validation
        required_fields = ["resourceType", "id", "type", "entry"]
        for field in required_fields:
            if field not in bundle:
                validation_result["valid"] = False
                validation_result["errors"].append(f"Missing required field: {field}")
        
        # Validate resource type
        if bundle.get("resourceType") != "Bundle":
            validation_result["valid"] = False
            validation_result["errors"].append("Invalid resourceType, expected 'Bundle'")
        
        # Validate entries
        if "entry" in bundle:
            for i, entry in enumerate(bundle["entry"]):
                if "resource" not in entry:
                    validation_result["valid"] = False
                    validation_result["errors"].append(f"Entry {i} missing 'resource' field")
                
                if "fullUrl" not in entry:
                    validation_result["warnings"].append(f"Entry {i} missing 'fullUrl' field")
        
        return validation_result