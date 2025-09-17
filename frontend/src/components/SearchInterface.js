import React, { useState, useEffect, useRef } from 'react';
import { Search, Globe, ArrowRight, Loader2, Plus, Check, AlertCircle } from 'lucide-react';
import { Button } from './ui/button';
import { Input } from './ui/input';
import { Badge } from './ui/badge';
import { Card, CardContent, CardHeader, CardTitle } from './ui/card';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger } from './ui/dialog';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from './ui/select';
import { toast } from 'sonner';
import { api } from '../App';

const SearchInterface = ({ stats }) => {
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedLanguage, setSelectedLanguage] = useState('en');
  const [namasteResults, setNamasteResults] = useState([]);
  const [icd11Results, setIcd11Results] = useState([]);
  const [isSearching, setIsSearching] = useState(false);
  const [searchingSugggestion, setSearchSuggestion] = useState([]);
  const [selectedNamaste, setSelectedNamaste] = useState(null);
  const [selectedIcd11, setSelectedIcd11] = useState(null);
  const [isMapping, setIsMapping] = useState(false);
  const [showMappingModal, setShowMappingModal] = useState(false);
  const [categories, setCategories] = useState([]);
  const searchInputRef = useRef(null);

  const languages = [
    { code: 'en', name: 'English', flag: '🇺🇸' },
    { code: 'hi', name: 'हिंदी', flag: '🇮🇳' },
    { code: 'kn', name: 'ಕನ್ನಡ', flag: '🇮🇳' },
    { code: 'sa', name: 'संस्कृत', flag: '🕉️' }
  ];

  // Load categories on component mount
  useEffect(() => {
    const loadCategories = async () => {
      try {
        const response = await api.get('/categories');
        setCategories(response.data.categories);
      } catch (error) {
        console.error('Failed to load categories:', error);
      }
    };

    loadCategories();
  }, []);

  // Auto-complete functionality
  useEffect(() => {
    const timeoutId = setTimeout(async () => {
      if (searchQuery.length >= 2) {
        try {
          const response = await api.get(`/autocomplete?q=${encodeURIComponent(searchQuery)}&limit=5`);
          setSearchSuggestion(response.data.suggestions);
        } catch (error) {
          console.error('Autocomplete error:', error);
          setSearchSuggestion([]);
        }
      } else {
        setSearchSuggestion([]);
      }
    }, 300);

    return () => clearTimeout(timeoutId);
  }, [searchQuery]);

  const handleSearch = async () => {
    if (!searchQuery.trim()) {
      toast.error('Please enter a search term');
      return;
    }

    setIsSearching(true);
    setNamasteResults([]);
    setIcd11Results([]);

    try {
      // Search NAMASTE codes
      const namasteResponse = await api.get(`/search`, {
        params: {
          query: searchQuery,
          language: selectedLanguage,
          limit: 10
        }
      });

      setNamasteResults(namasteResponse.data);

      // If we found NAMASTE results, also search ICD-11
      if (namasteResponse.data.length > 0) {
        try {
          const icd11Response = await api.get(`/icd11/search`, {
            params: {
              query: searchQuery,
              language: selectedLanguage
            }
          });

          setIcd11Results(icd11Response.data.results);
        } catch (icd11Error) {
          console.error('ICD-11 search error:', icd11Error);
          toast.warning('NAMASTE search successful, but ICD-11 search failed');
        }
      }

      if (namasteResponse.data.length === 0) {
        toast.info('No NAMASTE codes found for your search');
      }

    } catch (error) {
      console.error('Search error:', error);
      toast.error('Search failed. Please try again.');
    } finally {
      setIsSearching(false);
    }
  };

  const handleKeyPress = (e) => {
    if (e.key === 'Enter') {
      handleSearch();
    }
  };

  const handleNamasteSelect = (namaste) => {
    setSelectedNamaste(namaste);
    setShowMappingModal(true);
  };

  const handleIcd11Select = (icd11) => {
    setSelectedIcd11(icd11);
  };

  const handleMapping = async () => {
    if (!selectedNamaste || !selectedIcd11) {
      toast.error('Please select both NAMASTE and ICD-11 codes');
      return;
    }

    setIsMapping(true);

    try {
      const mappingRequest = {
        namaste_code: selectedNamaste.code,
        icd11_code: selectedIcd11.code || selectedIcd11.id.split('/').pop(),
        icd11_title: selectedIcd11.title.replace(/<[^>]*>/g, '') // Remove HTML tags
      };

      const response = await api.post('/map', mappingRequest);

      toast.success(
        `Successfully mapped ${selectedNamaste.code} to ${mappingRequest.icd11_code}!`,
        {
          description: `FHIR Bundle created: ${response.data.fhir_bundle_id}`,
          duration: 5000
        }
      );

      // Reset selections
      setSelectedNamaste(null);
      setSelectedIcd11(null);
      setShowMappingModal(false);

    } catch (error) {
      console.error('Mapping error:', error);
      toast.error('Failed to create mapping. Please try again.');
    } finally {
      setIsMapping(false);
    }
  };

  const handleSuggestionClick = (suggestion) => {
    setSearchQuery(suggestion);
    setSearchSuggestion([]);
    searchInputRef.current?.focus();
  };

  return (
    <div className="space-y-8">
      {/* Header Section */}
      <div className="text-center space-y-4">
        <h1 className="text-4xl font-bold text-gradient">
          Healthcare Interoperability Bridge
        </h1>
        <p className="text-lg text-gray-600 max-w-3xl mx-auto">
          Search traditional medicine codes (NAMASTE/AYUSH), find matching ICD-11 classifications, 
          and create FHIR-compliant interoperability mappings for seamless healthcare data exchange.
        </p>
        
        {stats && (
          <div className="flex justify-center items-center space-x-8 text-sm">
            <div className="text-center">
              <p className="text-2xl font-bold text-emerald-600">
                {stats.namaste_codes?.toLocaleString()}
              </p>
              <p className="text-gray-500">NAMASTE Codes</p>
            </div>
            <div className="text-center">
              <p className="text-2xl font-bold text-blue-600">
                {stats.categories}
              </p>
              <p className="text-gray-500">Categories</p>
            </div>
            <div className="text-center">
              <p className="text-2xl font-bold text-purple-600">
                {stats.mappings?.toLocaleString()}
              </p>
              <p className="text-gray-500">Mappings Created</p>
            </div>
          </div>
        )}
      </div>

      {/* Search Section */}
      <Card className="medical-card max-w-4xl mx-auto">
        <CardHeader>
          <CardTitle className="flex items-center space-x-2">
            <Search className="h-5 w-5 text-emerald-600" />
            <span>Search Traditional Medicine Codes</span>
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-6">
          {/* Language Selector */}
          <div className="flex items-center space-x-4">
            <Globe className="h-4 w-4 text-gray-600" />
            <Select value={selectedLanguage} onValueChange={setSelectedLanguage}>
              <SelectTrigger className="w-48">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                {languages.map((lang) => (
                  <SelectItem key={lang.code} value={lang.code}>
                    <span className="flex items-center space-x-2">
                      <span>{lang.flag}</span>
                      <span>{lang.name}</span>
                    </span>
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>

          {/* Search Input */}
          <div className="relative">
            <div className="flex space-x-3">
              <div className="relative flex-1">
                <Input
                  ref={searchInputRef}
                  type="text"
                  placeholder="Search for diseases, symptoms, or codes (e.g., 'jwara', 'kasa', 'fever', 'AAE-001')"
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  onKeyPress={handleKeyPress}
                  className="search-input text-base"
                />
                
                {/* Autocomplete Suggestions */}
                {searchingSugggestion.length > 0 && (
                  <div className="absolute top-full left-0 right-0 mt-2 bg-white border border-gray-200 rounded-lg shadow-lg z-10 max-h-48 overflow-y-auto">
                    {searchingSugggestion.map((suggestion, index) => (
                      <button
                        key={index}
                        className="w-full text-left px-4 py-2 hover:bg-gray-50 transition-colors"
                        onClick={() => handleSuggestionClick(suggestion)}
                      >
                        <span className="text-gray-800">{suggestion}</span>
                      </button>
                    ))}
                  </div>
                )}
              </div>
              
              <Button
                onClick={handleSearch}
                disabled={isSearching || !searchQuery.trim()}
                className="btn-medical px-8"
              >
                {isSearching ? (
                  <>
                    <Loader2 className="h-4 w-4 animate-spin mr-2" />
                    Searching...
                  </>
                ) : (
                  <>
                    <Search className="h-4 w-4 mr-2" />
                    Search
                  </>
                )}
              </Button>
            </div>
          </div>

          {/* Quick Category Filters */}
          {categories.length > 0 && (
            <div className="space-y-2">
              <p className="text-sm font-medium text-gray-700">Quick Categories:</p>
              <div className="flex flex-wrap gap-2">
                {categories.slice(0, 8).map((category) => (
                  <Badge
                    key={category}
                    variant="outline"
                    className="cursor-pointer hover:bg-emerald-50 hover:border-emerald-200 transition-colors"
                    onClick={() => {
                      setSearchQuery(category);
                      handleSearch();
                    }}
                  >
                    {category}
                  </Badge>
                ))}
              </div>
            </div>
          )}
        </CardContent>
      </Card>

      {/* Search Results */}
      {(namasteResults.length > 0 || icd11Results.length > 0) && (
        <div className="grid md:grid-cols-2 gap-8 max-w-7xl mx-auto">
          {/* NAMASTE Results */}
          <Card className="namaste-card">
            <CardHeader>
              <CardTitle className="flex items-center space-x-2">
                <span className="text-2xl">🕉️</span>
                <span>NAMASTE Codes ({namasteResults.length})</span>
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-4 max-h-96 overflow-y-auto">
              {namasteResults.map((result) => (
                <div
                  key={result.code}
                  className="p-4 bg-white/50 rounded-lg border border-amber-200 hover:shadow-md transition-all cursor-pointer"
                  onClick={() => handleNamasteSelect(result)}
                >
                  <div className="flex items-start justify-between">
                    <div className="space-y-2 flex-1">
                      <div className="flex items-center space-x-2">
                        <Badge className="badge-namaste font-mono">
                          {result.code}
                        </Badge>
                        <Badge variant="outline" className="text-xs">
                          Score: {result.relevance_score.toFixed(1)}
                        </Badge>
                      </div>
                      <h3 className="font-semibold text-gray-800">
                        {result.disorder_name}
                      </h3>
                      <p className="text-sm text-gray-600 line-clamp-2">
                        {result.description}
                      </p>
                    </div>
                    <ArrowRight className="h-4 w-4 text-amber-600 ml-2 flex-shrink-0" />
                  </div>
                </div>
              ))}
            </CardContent>
          </Card>

          {/* ICD-11 Results */}
          <Card className="icd11-card">
            <CardHeader>
              <CardTitle className="flex items-center space-x-2">
                <span className="text-2xl">🌍</span>
                <span>ICD-11 Codes ({icd11Results.length})</span>
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-4 max-h-96 overflow-y-auto">
              {icd11Results.map((result) => (
                <div
                  key={result.id}
                  className={`p-4 bg-white/50 rounded-lg border transition-all cursor-pointer ${
                    selectedIcd11?.id === result.id
                      ? 'border-blue-500 bg-blue-50/50 shadow-md'
                      : 'border-blue-200 hover:shadow-md'
                  }`}
                  onClick={() => handleIcd11Select(result)}
                >
                  <div className="space-y-2">
                    <div className="flex items-center space-x-2">
                      {result.code && (
                        <Badge className="badge-icd11 font-mono">
                          {result.code}
                        </Badge>
                      )}
                      {selectedIcd11?.id === result.id && (
                        <Check className="h-4 w-4 text-blue-600" />
                      )}
                    </div>
                    <h3 
                      className="font-semibold text-gray-800"
                      dangerouslySetInnerHTML={{ __html: result.title }}
                    />
                    {result.definition && (
                      <p className="text-sm text-gray-600 line-clamp-2">
                        {result.definition}
                      </p>
                    )}
                  </div>
                </div>
              ))}
            </CardContent>
          </Card>
        </div>
      )}

      {/* Mapping Modal */}
      <Dialog open={showMappingModal} onOpenChange={setShowMappingModal}>
        <DialogContent className="max-w-4xl">
          <DialogHeader>
            <DialogTitle className="flex items-center space-x-2">
              <Plus className="h-5 w-5 text-emerald-600" />
              <span>Create Healthcare Mapping</span>
            </DialogTitle>
          </DialogHeader>
          
          <div className="space-y-6">
            {/* Selected NAMASTE Code */}
            {selectedNamaste && (
              <div className="p-4 bg-gradient-to-r from-amber-50 to-orange-50 rounded-lg border border-amber-200">
                <h3 className="font-semibold text-amber-800 mb-2">Selected NAMASTE Code</h3>
                <div className="space-y-2">
                  <Badge className="badge-namaste font-mono">
                    {selectedNamaste.code}
                  </Badge>
                  <p className="font-medium">{selectedNamaste.disorder_name}</p>
                  <p className="text-sm text-gray-600">{selectedNamaste.description}</p>
                </div>
              </div>
            )}

            {/* ICD-11 Selection */}
            <div className="space-y-4">
              <h3 className="font-semibold text-blue-800">Select ICD-11 Code to Map</h3>
              {icd11Results.length > 0 ? (
                <div className="space-y-2 max-h-64 overflow-y-auto">
                  {icd11Results.map((result) => (
                    <div
                      key={result.id}
                      className={`p-3 rounded-lg border cursor-pointer transition-all ${
                        selectedIcd11?.id === result.id
                          ? 'border-blue-500 bg-blue-50 shadow-md'
                          : 'border-gray-200 hover:border-blue-300 hover:bg-blue-50/50'
                      }`}
                      onClick={() => handleIcd11Select(result)}
                    >
                      <div className="flex items-center space-x-2">
                        {selectedIcd11?.id === result.id && (
                          <Check className="h-4 w-4 text-blue-600" />
                        )}
                        {result.code && (
                          <Badge className="badge-icd11 font-mono">
                            {result.code}
                          </Badge>
                        )}
                        <span 
                          className="flex-1 text-sm"
                          dangerouslySetInnerHTML={{ __html: result.title }}
                        />
                      </div>
                    </div>
                  ))}
                </div>
              ) : (
                <div className="text-center py-8 text-gray-500">
                  <AlertCircle className="h-8 w-8 mx-auto mb-2" />
                  <p>No ICD-11 codes available. Search for codes first.</p>
                </div>
              )}
            </div>

            {/* Mapping Action */}
            <div className="flex justify-end space-x-3 pt-4 border-t">
              <Button
                variant="outline"
                onClick={() => setShowMappingModal(false)}
              >
                Cancel
              </Button>
              <Button
                onClick={handleMapping}
                disabled={!selectedNamaste || !selectedIcd11 || isMapping}
                className="btn-medical"
              >
                {isMapping ? (
                  <>
                    <Loader2 className="h-4 w-4 animate-spin mr-2" />
                    Creating Mapping...
                  </>
                ) : (
                  <>
                    <Plus className="h-4 w-4 mr-2" />
                    Create FHIR Mapping
                  </>
                )}
              </Button>
            </div>
          </div>
        </DialogContent>
      </Dialog>
    </div>
  );
};

export default SearchInterface;