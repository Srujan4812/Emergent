from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime
import uuid

class NAMASTECode(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    code: str
    disorder_name: str
    description: str
    category: str
    system: str
    sanskrit_term: Optional[str] = None
    age_group: Optional[str] = None
    gender: Optional[str] = None
    clinical_usage: Optional[str] = None
    prevalence: Optional[str] = None
    treatment_priority: Optional[str] = None
    existing_icd11_mapping: Optional[str] = None
    created_date: datetime = Field(default_factory=lambda: datetime.utcnow())

class NAMASTECodeCreate(BaseModel):
    code: str
    disorder_name: str
    description: str
    category: str
    system: str
    sanskrit_term: Optional[str] = None
    age_group: Optional[str] = None
    gender: Optional[str] = None
    clinical_usage: Optional[str] = None
    prevalence: Optional[str] = None
    treatment_priority: Optional[str] = None

class ICD11Code(BaseModel):
    id: str
    title: str
    code: Optional[str] = None
    definition: Optional[str] = None
    synonyms: List[str] = []
    parent: Optional[str] = None
    children: List[str] = []

class ICD11SearchResponse(BaseModel):
    search_id: str
    query: str
    results: List[ICD11Code]
    total_results: int

class FHIRBundle(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    resource_type: str = "Bundle"
    type: str = "collection"
    timestamp: datetime = Field(default_factory=lambda: datetime.utcnow())
    entry: List[Dict[str, Any]]
    linked_codes: Dict[str, str]

class HealthcareMapping(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    namaste_code: str
    icd11_code: str
    icd11_title: str
    status: str = "mapped"
    fhir_bundle_id: str
    created_at: datetime = Field(default_factory=lambda: datetime.utcnow())
    mapped_by: Optional[str] = None

class MappingRequest(BaseModel):
    namaste_code: str
    icd11_code: str
    icd11_title: str

class SearchSuggestion(BaseModel):
    code: str
    disorder_name: str
    description: str
    relevance_score: float = 1.0

class MultilingualSearch(BaseModel):
    query: str
    language: str = "en"  # en, hi, kn, sa
    limit: int = 10