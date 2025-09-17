from fastapi import FastAPI, APIRouter, HTTPException, Depends, Query
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from typing import List, Optional, Dict, Any
import asyncio

# Import our models and services
from models import (
    NAMASTECode, ICD11Code, ICD11SearchResponse, HealthcareMapping, 
    MappingRequest, SearchSuggestion, MultilingualSearch, FHIRBundle
)
from icd11_service import ICD11Service
from fhir_service import FHIRService
from search_service import SearchService

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Initialize services
icd11_service = ICD11Service()
fhir_service = FHIRService()

# Create the main app
app = FastAPI(
    title="Healthcare Interoperability API",
    description="NAMASTE to ICD-11 to FHIR mapping system for healthcare interoperability",
    version="1.0.0"
)

# Create router with /api prefix
api_router = APIRouter(prefix="/api")

# Dependency to get search service
async def get_search_service():
    return SearchService(db)

# Health check endpoint
@api_router.get("/health")
async def health_check():
    """Health check endpoint"""
    try:
        # Test database connection
        await db.command("ping")
        
        # Test ICD-11 API connection
        await icd11_service.get_access_token()
        
        return {
            "status": "healthy",
            "database": "connected",
            "icd11_api": "connected",
            "timestamp": "2025-01-21T12:00:00Z"
        }
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Service unhealthy: {str(e)}")

# NAMASTE Code Search Endpoints
@api_router.get("/search", response_model=List[SearchSuggestion])
async def search_namaste_codes(
    query: str = Query(..., min_length=1, description="Search query for NAMASTE codes"),
    language: str = Query("en", description="Language code (en, hi, kn, sa)"),
    limit: int = Query(10, ge=1, le=50, description="Maximum number of results"),
    search_service: SearchService = Depends(get_search_service)
):
    """Search NAMASTE codes with multilingual support"""
    
    search_request = MultilingualSearch(
        query=query,
        language=language,
        limit=limit
    )
    
    try:
        results = await search_service.search_namaste_codes(search_request)
        return results
    except Exception as e:
        logging.error(f"Search error: {e}")
        raise HTTPException(status_code=500, detail="Search failed")

@api_router.get("/autocomplete")
async def autocomplete_search(
    q: str = Query(..., min_length=2, description="Partial query for autocomplete"),
    limit: int = Query(10, ge=1, le=20, description="Maximum suggestions"),
    search_service: SearchService = Depends(get_search_service)
):
    """Get autocomplete suggestions for NAMASTE code search"""
    
    try:
        suggestions = await search_service.autocomplete(q, limit)
        return {"suggestions": suggestions}
    except Exception as e:
        logging.error(f"Autocomplete error: {e}")
        raise HTTPException(status_code=500, detail="Autocomplete failed")

@api_router.get("/namaste/{code}", response_model=NAMASTECode)
async def get_namaste_code(
    code: str,
    search_service: SearchService = Depends(get_search_service)
):
    """Get detailed information about a NAMASTE code"""
    
    try:
        namaste_code = await search_service.get_namaste_code_by_code(code)
        if not namaste_code:
            raise HTTPException(status_code=404, detail=f"NAMASTE code '{code}' not found")
        
        return namaste_code
    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"Error getting NAMASTE code {code}: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve NAMASTE code")

@api_router.get("/categories")
async def get_categories(
    search_service: SearchService = Depends(get_search_service)
):
    """Get all available NAMASTE code categories"""
    
    try:
        categories = await search_service.get_categories()
        return {"categories": categories}
    except Exception as e:
        logging.error(f"Error getting categories: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve categories")

@api_router.get("/category/{category}")
async def get_codes_by_category(
    category: str,
    limit: int = Query(20, ge=1, le=100, description="Maximum number of codes"),
    search_service: SearchService = Depends(get_search_service)
):
    """Get NAMASTE codes by category"""
    
    try:
        codes = await search_service.get_codes_by_category(category, limit)
        return {"category": category, "codes": codes}
    except Exception as e:
        logging.error(f"Error getting codes for category {category}: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve codes by category")

# ICD-11 Integration Endpoints
@api_router.get("/icd11/search", response_model=ICD11SearchResponse)
async def search_icd11_codes(
    query: str = Query(..., min_length=1, description="Search query for ICD-11 codes"),
    language: str = Query("en", description="Language code for ICD-11 search")
):
    """Search ICD-11 codes using WHO API"""
    
    try:
        results = await icd11_service.search_by_keyword(query, language)
        return results
    except Exception as e:
        logging.error(f"ICD-11 search error: {e}")
        raise HTTPException(status_code=500, detail=f"ICD-11 search failed: {str(e)}")

@api_router.get("/icd11/entity/{entity_id:path}", response_model=ICD11Code)
async def get_icd11_entity(
    entity_id: str,
    language: str = Query("en", description="Language code")
):
    """Get detailed ICD-11 entity information"""
    
    try:
        entity = await icd11_service.get_entity_by_id(entity_id, language)
        if not entity:
            raise HTTPException(status_code=404, detail=f"ICD-11 entity not found: {entity_id}")
        
        return entity
    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"Error getting ICD-11 entity {entity_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve ICD-11 entity")

@api_router.get("/icd11/fhir/{entity_id:path}")
async def get_icd11_fhir(
    entity_id: str
):
    """Get FHIR representation of ICD-11 entity"""
    
    try:
        fhir_data = await icd11_service.get_fhir_representation(entity_id)
        if not fhir_data:
            raise HTTPException(status_code=404, detail=f"FHIR representation not found: {entity_id}")
        
        return fhir_data
    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"Error getting FHIR for {entity_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve FHIR representation")

# Mapping and FHIR Bundle Endpoints
@api_router.post("/map", response_model=HealthcareMapping)
async def create_mapping(
    mapping_request: MappingRequest,
    search_service: SearchService = Depends(get_search_service)
):
    """Create a mapping between NAMASTE and ICD-11 codes with FHIR bundle"""
    
    try:
        # Get NAMASTE code details
        namaste_code = await search_service.get_namaste_code_by_code(mapping_request.namaste_code)
        if not namaste_code:
            raise HTTPException(status_code=404, detail=f"NAMASTE code not found: {mapping_request.namaste_code}")
        
        # Create ICD-11 code object
        icd11_code = ICD11Code(
            id=mapping_request.icd11_code,
            title=mapping_request.icd11_title,
            code=mapping_request.icd11_code
        )
        
        # Generate mapping ID
        mapping_id = f"MAP-{namaste_code.code}-{icd11_code.code}-{int(asyncio.get_event_loop().time())}"
        
        # Create FHIR bundle
        fhir_bundle = fhir_service.create_linked_bundle(namaste_code, icd11_code, mapping_id)
        
        # Store FHIR bundle
        await db.fhir_bundles.insert_one({
            'fhir_bundle_id': fhir_bundle.id,
            'bundle': fhir_bundle.entry,
            'linked_codes': fhir_bundle.linked_codes,
            'created_at': fhir_bundle.timestamp
        })
        
        # Create and store mapping
        mapping = HealthcareMapping(
            id=mapping_id,
            namaste_code=mapping_request.namaste_code,
            icd11_code=mapping_request.icd11_code,
            icd11_title=mapping_request.icd11_title,
            fhir_bundle_id=fhir_bundle.id
        )
        
        await db.healthcare_mappings.insert_one(mapping.dict())
        
        logging.info(f"Created mapping: {mapping_id}")
        return mapping
        
    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"Mapping creation error: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to create mapping: {str(e)}")

@api_router.get("/mappings", response_model=List[HealthcareMapping])
async def get_mappings(
    limit: int = Query(50, ge=1, le=200, description="Maximum number of mappings"),
    offset: int = Query(0, ge=0, description="Pagination offset")
):
    """Get all healthcare mappings"""
    
    try:
        mappings = await db.healthcare_mappings.find().skip(offset).limit(limit).sort('created_at', -1).to_list(length=limit)
        
        result = []
        for mapping in mappings:
            result.append(HealthcareMapping(
                id=mapping['id'],
                namaste_code=mapping['namaste_code'],
                icd11_code=mapping['icd11_code'],
                icd11_title=mapping['icd11_title'],
                status=mapping.get('status', 'mapped'),
                fhir_bundle_id=mapping['fhir_bundle_id'],
                created_at=mapping['created_at'],
                mapped_by=mapping.get('mapped_by')
            ))
        
        return result
        
    except Exception as e:
        logging.error(f"Error getting mappings: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve mappings")

@api_router.get("/fhir/bundle/{bundle_id}")
async def get_fhir_bundle(bundle_id: str):
    """Get FHIR bundle by ID"""
    
    try:
        bundle = await db.fhir_bundles.find_one({'fhir_bundle_id': bundle_id})
        if not bundle:
            raise HTTPException(status_code=404, detail=f"FHIR bundle not found: {bundle_id}")
        
        return {
            'resourceType': 'Bundle',
            'id': bundle['fhir_bundle_id'],
            'type': 'collection',
            'timestamp': bundle['created_at'].isoformat() + 'Z',
            'entry': bundle['bundle'],
            'linkedCodes': bundle['linked_codes']
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"Error getting FHIR bundle {bundle_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve FHIR bundle")

@api_router.post("/fhir/validate")
async def validate_fhir_bundle(bundle: Dict[str, Any]):
    """Validate FHIR bundle structure"""
    
    try:
        validation_result = fhir_service.validate_fhir_bundle(bundle)
        return validation_result
    except Exception as e:
        logging.error(f"FHIR validation error: {e}")
        raise HTTPException(status_code=500, detail="FHIR validation failed")

# Statistics endpoint
@api_router.get("/stats")
async def get_statistics():
    """Get system statistics"""
    
    try:
        stats = {
            'namaste_codes': await db.namaste_codes.count_documents({}),
            'mappings': await db.healthcare_mappings.count_documents({}),
            'fhir_bundles': await db.fhir_bundles.count_documents({}),
            'categories': len(await db.namaste_codes.distinct('category'))
        }
        
        # Get top categories
        pipeline = [
            {'$group': {'_id': '$category', 'count': {'$sum': 1}}},
            {'$sort': {'count': -1}},
            {'$limit': 5}
        ]
        top_categories = await db.namaste_codes.aggregate(pipeline).to_list(length=5)
        stats['top_categories'] = [{'category': cat['_id'], 'count': cat['count']} for cat in top_categories]
        
        return stats
        
    except Exception as e:
        logging.error(f"Error getting statistics: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve statistics")

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()