from typing import List, Dict, Any, Optional
from motor.motor_asyncio import AsyncIOMotorDatabase
import re
from models import SearchSuggestion, NAMASTECode, MultilingualSearch
import logging

logger = logging.getLogger(__name__)

class SearchService:
    """Service for multilingual search functionality across NAMASTE codes"""
    
    def __init__(self, db: AsyncIOMotorDatabase):
        self.db = db
        
        # Multilingual keyword mappings for common medical terms
        self.medical_keywords = {
            'en': {
                'fever': ['jwara', 'ज्वर', 'fever', 'temperature'],
                'cough': ['kasa', 'कास', 'cough', 'tussis'],
                'cold': ['pratishyaya', 'प्रतिश्याय', 'cold', 'rhinitis'],
                'pain': ['shula', 'शूल', 'pain', 'ache'],
                'diarrhea': ['atisara', 'अतिसार', 'diarrhea', 'loose motions'],
                'vomiting': ['chardi', 'छर्दि', 'vomiting', 'nausea'],
                'headache': ['shirahshula', 'शिरःशूल', 'headache', 'cephalgia'],
                'stomach': ['amashaya', 'आमाशय', 'stomach', 'gastric'],
                'respiratory': ['pranavayu', 'प्राणवायु', 'respiratory', 'breathing']
            },
            'hi': {
                'बुखार': ['jwara', 'ज्वर', 'fever'],
                'खांसी': ['kasa', 'कास', 'cough'],
                'सर्दी': ['pratishyaya', 'प्रतिश्याय', 'cold'],
                'दर्द': ['shula', 'शूल', 'pain'],
                'दस्त': ['atisara', 'अतिसार', 'diarrhea'],
                'उल्टी': ['chardi', 'छर्दि', 'vomiting'],
                'सिरदर्द': ['shirahshula', 'शिरःशूल', 'headache'],
                'पेट': ['amashaya', 'आमाशय', 'stomach']
            },
            'sa': {
                'ज्वर': ['jwara', 'fever', 'temperature'],
                'कास': ['kasa', 'cough', 'tussis'],
                'प्रतिश्याय': ['pratishyaya', 'cold', 'rhinitis'],
                'शूल': ['shula', 'pain', 'ache'],
                'अतिसार': ['atisara', 'diarrhea'],
                'छर्दि': ['chardi', 'vomiting'],
                'शिरःशूल': ['shirahshula', 'headache'],
                'आमाशय': ['amashaya', 'stomach']
            }
        }
    
    async def search_namaste_codes(self, search_request: MultilingualSearch) -> List[SearchSuggestion]:
        """Search NAMASTE codes with multilingual support"""
        
        query = search_request.query.strip().lower()
        language = search_request.language
        limit = min(search_request.limit, 50)  # Cap at 50 results
        
        if not query:
            return []
        
        try:
            # Expand query with multilingual keywords
            expanded_terms = self._expand_search_terms(query, language)
            
            # Build MongoDB query
            search_conditions = []
            
            # Text search on indexed fields
            search_conditions.append({
                '$text': {'$search': query}
            })
            
            # Regex search on key fields for expanded terms
            regex_conditions = []
            for term in expanded_terms:
                regex_pattern = re.escape(term)
                regex_conditions.extend([
                    {'disorder_name': {'$regex': regex_pattern, '$options': 'i'}},
                    {'description': {'$regex': regex_pattern, '$options': 'i'}},
                    {'sanskrit_term': {'$regex': regex_pattern, '$options': 'i'}},
                    {'code': {'$regex': regex_pattern, '$options': 'i'}}
                ])
            
            if regex_conditions:
                search_conditions.append({'$or': regex_conditions})
            
            # Execute search
            pipeline = [
                {'$match': {'$or': search_conditions}},
                {'$addFields': {
                    'relevance_score': {
                        '$add': [
                            # Exact code match gets highest score
                            {'$cond': [{'$eq': ['$code', query.upper()]}, 100, 0]},
                            # Disorder name match
                            {'$cond': [{'$regexMatch': {'input': '$disorder_name', 'regex': re.escape(query), 'options': 'i'}}, 50, 0]},
                            # Description match
                            {'$cond': [{'$regexMatch': {'input': '$description', 'regex': re.escape(query), 'options': 'i'}}, 30, 0]},
                            # Sanskrit term match
                            {'$cond': [{'$regexMatch': {'input': '$sanskrit_term', 'regex': re.escape(query), 'options': 'i'}}, 40, 0]},
                            # Text search score
                            {'$ifNull': [{'$meta': 'textScore'}, 0]}
                        ]
                    }
                }},
                {'$sort': {'relevance_score': -1, 'disorder_name': 1}},
                {'$limit': limit}
            ]
            
            results = await self.db.namaste_codes.aggregate(pipeline).to_list(length=limit)
            
            # Convert to SearchSuggestion objects
            suggestions = []
            for result in results:
                suggestion = SearchSuggestion(
                    code=result['code'],
                    disorder_name=result['disorder_name'],
                    description=result['description'],
                    relevance_score=result.get('relevance_score', 1.0)
                )
                suggestions.append(suggestion)
            
            logger.info(f"Search for '{query}' returned {len(suggestions)} results")
            return suggestions
            
        except Exception as e:
            logger.error(f"Search error for query '{query}': {e}")
            return []
    
    async def get_namaste_code_by_code(self, code: str) -> Optional[NAMASTECode]:
        """Get NAMASTE code details by code"""
        
        try:
            result = await self.db.namaste_codes.find_one({'code': code.upper()})
            
            if result:
                return NAMASTECode(
                    id=str(result.get('_id', '')),
                    code=result['code'],
                    disorder_name=result['disorder_name'],
                    description=result['description'],
                    category=result['category'],
                    system=result['system'],
                    sanskrit_term=result.get('sanskrit_term', ''),
                    age_group=result.get('age_group', 'All'),
                    gender=result.get('gender', 'All'),
                    clinical_usage=result.get('clinical_usage', ''),
                    prevalence=result.get('prevalence', ''),
                    treatment_priority=result.get('treatment_priority', ''),
                    existing_icd11_mapping=result.get('existing_icd11_mapping', ''),
                    created_date=result.get('created_date')
                )
            
            return None
            
        except Exception as e:
            logger.error(f"Error getting NAMASTE code '{code}': {e}")
            return None
    
    async def get_codes_by_category(self, category: str, limit: int = 20) -> List[SearchSuggestion]:
        """Get NAMASTE codes by category"""
        
        try:
            results = await self.db.namaste_codes.find(
                {'category': category}
            ).sort('disorder_name', 1).limit(limit).to_list(length=limit)
            
            suggestions = []
            for result in results:
                suggestion = SearchSuggestion(
                    code=result['code'],
                    disorder_name=result['disorder_name'],
                    description=result['description'],
                    relevance_score=1.0
                )
                suggestions.append(suggestion)
            
            return suggestions
            
        except Exception as e:
            logger.error(f"Error getting codes by category '{category}': {e}")
            return []
    
    async def get_categories(self) -> List[str]:
        """Get all available NAMASTE code categories"""
        
        try:
            categories = await self.db.namaste_codes.distinct('category')
            return sorted(categories)
        except Exception as e:
            logger.error(f"Error getting categories: {e}")
            return []
    
    def _expand_search_terms(self, query: str, language: str) -> List[str]:
        """Expand search terms with multilingual keywords"""
        
        expanded_terms = [query]
        
        # Get keywords for the specified language
        if language in self.medical_keywords:
            keywords = self.medical_keywords[language]
            
            for keyword, synonyms in keywords.items():
                if keyword in query.lower():
                    expanded_terms.extend(synonyms)
                
                for synonym in synonyms:
                    if synonym in query.lower():
                        expanded_terms.extend([keyword] + [s for s in synonyms if s != synonym])
        
        # Also check other languages for cross-language search
        for lang_code, keywords in self.medical_keywords.items():
            if lang_code != language:
                for keyword, synonyms in keywords.items():
                    if keyword in query.lower():
                        expanded_terms.extend(synonyms)
                    
                    for synonym in synonyms:
                        if synonym in query.lower():
                            expanded_terms.extend([keyword] + [s for s in synonyms if s != synonym])
        
        # Remove duplicates and empty strings
        expanded_terms = list(set([term.strip() for term in expanded_terms if term.strip()]))
        
        return expanded_terms
    
    async def autocomplete(self, partial_query: str, limit: int = 10) -> List[str]:
        """Provide autocomplete suggestions"""
        
        if len(partial_query) < 2:
            return []
        
        try:
            # Search for disorder names and codes that start with the partial query
            regex_pattern = f"^{re.escape(partial_query)}"
            
            pipeline = [
                {'$match': {
                    '$or': [
                        {'disorder_name': {'$regex': regex_pattern, '$options': 'i'}},
                        {'code': {'$regex': regex_pattern, '$options': 'i'}},
                        {'sanskrit_term': {'$regex': regex_pattern, '$options': 'i'}}
                    ]
                }},
                {'$project': {
                    'suggestions': [
                        '$disorder_name',
                        '$code',
                        '$sanskrit_term'
                    ]
                }},
                {'$unwind': '$suggestions'},
                {'$match': {
                    'suggestions': {'$regex': regex_pattern, '$options': 'i'}
                }},
                {'$group': {'_id': '$suggestions'}},
                {'$sort': {'_id': 1}},
                {'$limit': limit}
            ]
            
            results = await self.db.namaste_codes.aggregate(pipeline).to_list(length=limit)
            
            return [result['_id'] for result in results if result['_id'].strip()]
            
        except Exception as e:
            logger.error(f"Autocomplete error for '{partial_query}': {e}")
            return []