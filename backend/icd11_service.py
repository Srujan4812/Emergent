import os
import base64
import requests
import json
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
import logging
from models import ICD11Code, ICD11SearchResponse

logger = logging.getLogger(__name__)

class ICD11Service:
    def __init__(self):
        self.client_id = os.getenv('ICD11_CLIENT_ID')
        self.client_secret = os.getenv('ICD11_CLIENT_SECRET')
        self.token_url = os.getenv('ICD11_TOKEN_URL')
        self.api_base_url = os.getenv('ICD11_API_BASE_URL')
        self.access_token = None
        self.token_expires_at = None
        
        if not all([self.client_id, self.client_secret, self.token_url, self.api_base_url]):
            raise ValueError("Missing required ICD-11 API configuration")
    
    async def get_access_token(self) -> str:
        """Get or refresh access token for ICD-11 API"""
        if self.access_token and self.token_expires_at and datetime.now() < self.token_expires_at:
            return self.access_token
        
        # Prepare authentication
        auth_string = f"{self.client_id}:{self.client_secret}"
        auth_bytes = auth_string.encode('ascii')
        auth_b64 = base64.b64encode(auth_bytes).decode('ascii')
        
        headers = {
            'Authorization': f'Basic {auth_b64}',
            'Content-Type': 'application/x-www-form-urlencoded'
        }
        
        data = {
            'grant_type': 'client_credentials',
            'scope': 'icdapi_access'
        }
        
        try:
            response = requests.post(self.token_url, headers=headers, data=data, timeout=30)
            response.raise_for_status()
            
            token_data = response.json()
            self.access_token = token_data['access_token']
            expires_in = token_data.get('expires_in', 3600)  # Default 1 hour
            self.token_expires_at = datetime.now() + timedelta(seconds=expires_in - 300)  # 5 min buffer
            
            logger.info("ICD-11 access token obtained successfully")
            return self.access_token
            
        except requests.RequestException as e:
            logger.error(f"Failed to obtain ICD-11 access token: {e}")
            raise Exception(f"Authentication failed: {e}")
    
    async def search_by_keyword(self, query: str, language: str = "en") -> ICD11SearchResponse:
        """Search ICD-11 codes by keyword"""
        token = await self.get_access_token()
        
        headers = {
            'Authorization': f'Bearer {token}',
            'Accept': 'application/json',
            'Accept-Language': language,
            'API-Version': 'v2'
        }
        
        # Search in MMS (Mortality and Morbidity Statistics) linearization
        search_url = f"{self.api_base_url}/icd/release/11/2024-01/mms/search"
        params = {
            'q': query,
            'flatResults': 'false',
            'maxResults': 20
        }
        
        try:
            response = requests.get(search_url, headers=headers, params=params, timeout=30)
            response.raise_for_status()
            
            data = response.json()
            results = []
            
            if 'destinationEntities' in data:
                for entity in data['destinationEntities']:
                    icd_code = ICD11Code(
                        id=entity.get('id', ''),
                        title=entity.get('title', ''),
                        code=entity.get('theCode', ''),
                        definition=entity.get('definition', {}).get('@value', '') if entity.get('definition') else None,
                        synonyms=self._extract_synonyms(entity),
                        parent=entity.get('parent', [None])[0] if entity.get('parent') else None,
                        children=entity.get('child', [])
                    )
                    results.append(icd_code)
            
            return ICD11SearchResponse(
                search_id=str(datetime.now().timestamp()),
                query=query,
                results=results,
                total_results=len(results)
            )
            
        except requests.RequestException as e:
            logger.error(f"ICD-11 search failed for query '{query}': {e}")
            raise Exception(f"Search failed: {e}")
    
    async def get_entity_by_id(self, entity_id: str, language: str = "en") -> Optional[ICD11Code]:
        """Get detailed information about an ICD-11 entity"""
        token = await self.get_access_token()
        
        headers = {
            'Authorization': f'Bearer {token}',
            'Accept': 'application/json',
            'Accept-Language': language,
            'API-Version': 'v2'
        }
        
        try:
            response = requests.get(entity_id, headers=headers, timeout=30)
            response.raise_for_status()
            
            entity = response.json()
            
            return ICD11Code(
                id=entity.get('id', ''),
                title=entity.get('title', ''),
                code=entity.get('theCode', ''),
                definition=entity.get('definition', {}).get('@value', '') if entity.get('definition') else None,
                synonyms=self._extract_synonyms(entity),
                parent=entity.get('parent', [None])[0] if entity.get('parent') else None,
                children=entity.get('child', [])
            )
            
        except requests.RequestException as e:
            logger.error(f"Failed to get ICD-11 entity {entity_id}: {e}")
            return None
    
    async def get_fhir_representation(self, entity_id: str) -> Optional[Dict[str, Any]]:
        """Get FHIR representation of an ICD-11 entity"""
        token = await self.get_access_token()
        
        headers = {
            'Authorization': f'Bearer {token}',
            'Accept': 'application/fhir+json',
            'API-Version': 'v2'
        }
        
        try:
            # Use FHIR endpoint
            fhir_url = f"{entity_id}?format=fhir"
            response = requests.get(fhir_url, headers=headers, timeout=30)
            response.raise_for_status()
            
            return response.json()
            
        except requests.RequestException as e:
            logger.error(f"Failed to get FHIR representation for {entity_id}: {e}")
            return None
    
    def _extract_synonyms(self, entity: Dict[str, Any]) -> List[str]:
        """Extract synonyms from ICD-11 entity data"""
        synonyms = []
        
        # Extract from various synonym fields
        if 'synonym' in entity:
            for synonym in entity['synonym']:
                if isinstance(synonym, dict) and 'label' in synonym:
                    if isinstance(synonym['label'], dict) and '@value' in synonym['label']:
                        synonyms.append(synonym['label']['@value'])
                    elif isinstance(synonym['label'], str):
                        synonyms.append(synonym['label'])
        
        # Extract from inclusion terms
        if 'inclusion' in entity:
            for inclusion in entity['inclusion']:
                if isinstance(inclusion, dict) and 'label' in inclusion:
                    if isinstance(inclusion['label'], dict) and '@value' in inclusion['label']:
                        synonyms.append(inclusion['label']['@value'])
                    elif isinstance(inclusion['label'], str):
                        synonyms.append(inclusion['label'])
        
        return list(set(synonyms))  # Remove duplicates