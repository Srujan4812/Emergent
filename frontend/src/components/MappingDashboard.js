import React, { useState, useEffect } from 'react';
import { 
  BarChart3, 
  Eye, 
  Download, 
  Filter, 
  Calendar,
  ArrowUpRight,
  FileCode,
  Activity,
  TrendingUp,
  Users,
  Database
} from 'lucide-react';
import { Button } from './ui/button';
import { Card, CardContent, CardHeader, CardTitle } from './ui/card';
import { Badge } from './ui/badge';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger } from './ui/dialog';
import { Input } from './ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from './ui/select';
import { toast } from 'sonner';
import { api } from '../App';

const MappingDashboard = () => {
  const [mappings, setMappings] = useState([]);
  const [filteredMappings, setFilteredMappings] = useState([]);
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [selectedMapping, setSelectedMapping] = useState(null);
  const [fhirBundle, setFhirBundle] = useState(null);
  const [searchTerm, setSearchTerm] = useState('');
  const [statusFilter, setStatusFilter] = useState('all');
  const [sortBy, setSortBy] = useState('created_at');

  // Load mappings and stats
  useEffect(() => {
    loadData();
  }, []);

  // Filter and sort mappings
  useEffect(() => {
    let filtered = mappings;

    // Apply search filter
    if (searchTerm) {
      filtered = filtered.filter(mapping =>
        mapping.namaste_code.toLowerCase().includes(searchTerm.toLowerCase()) ||
        mapping.icd11_code.toLowerCase().includes(searchTerm.toLowerCase()) ||
        mapping.icd11_title.toLowerCase().includes(searchTerm.toLowerCase())
      );
    }

    // Apply status filter
    if (statusFilter !== 'all') {
      filtered = filtered.filter(mapping => mapping.status === statusFilter);
    }

    // Apply sorting
    filtered.sort((a, b) => {
      switch (sortBy) {
        case 'created_at':
          return new Date(b.created_at) - new Date(a.created_at);
        case 'namaste_code':
          return a.namaste_code.localeCompare(b.namaste_code);
        case 'icd11_code':
          return a.icd11_code.localeCompare(b.icd11_code);
        default:
          return 0;
      }
    });

    setFilteredMappings(filtered);
  }, [mappings, searchTerm, statusFilter, sortBy]);

  const loadData = async () => {
    setLoading(true);
    try {
      // Load mappings and stats in parallel
      const [mappingsResponse, statsResponse] = await Promise.all([
        api.get('/mappings?limit=100'),
        api.get('/stats')
      ]);

      setMappings(mappingsResponse.data);
      setStats(statsResponse.data);
    } catch (error) {
      console.error('Failed to load dashboard data:', error);
      toast.error('Failed to load dashboard data');
    } finally {
      setLoading(false);
    }
  };

  const loadFhirBundle = async (bundleId) => {
    try {
      const response = await api.get(`/fhir/bundle/${bundleId}`);
      setFhirBundle(response.data);
    } catch (error) {
      console.error('Failed to load FHIR bundle:', error);
      toast.error('Failed to load FHIR bundle');
    }
  };

  const handleViewMapping = (mapping) => {
    setSelectedMapping(mapping);
    loadFhirBundle(mapping.fhir_bundle_id);
  };

  const exportMappings = () => {
    const csvContent = [
      ['NAMASTE Code', 'ICD-11 Code', 'ICD-11 Title', 'Status', 'Created Date', 'FHIR Bundle ID'],
      ...filteredMappings.map(mapping => [
        mapping.namaste_code,
        mapping.icd11_code,
        mapping.icd11_title,
        mapping.status,
        new Date(mapping.created_at).toLocaleDateString(),
        mapping.fhir_bundle_id
      ])
    ].map(row => row.join(',')).join('\n');

    const blob = new Blob([csvContent], { type: 'text/csv' });
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `healthcare-mappings-${new Date().toISOString().split('T')[0]}.csv`;
    a.click();
    window.URL.revokeObjectURL(url);
    
    toast.success('Mappings exported successfully');
  };

  const formatDate = (dateString) => {
    return new Date(dateString).toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    });
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-emerald-600"></div>
      </div>
    );
  }

  return (
    <div className="space-y-8">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold text-gradient">Mapping Dashboard</h1>
          <p className="text-gray-600 mt-1">
            Monitor and manage healthcare interoperability mappings
          </p>
        </div>
        <Button onClick={exportMappings} className="btn-secondary">
          <Download className="h-4 w-4 mr-2" />
          Export Mappings
        </Button>
      </div>

      {/* Statistics Cards */}
      {stats && (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
          <Card className="medical-card">
            <CardContent className="p-6">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm font-medium text-gray-600">Total Mappings</p>
                  <p className="text-3xl font-bold text-emerald-600">
                    {stats.mappings?.toLocaleString() || '0'}
                  </p>
                </div>
                <Activity className="h-8 w-8 text-emerald-600" />
              </div>
            </CardContent>
          </Card>

          <Card className="medical-card">
            <CardContent className="p-6">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm font-medium text-gray-600">NAMASTE Codes</p>
                  <p className="text-3xl font-bold text-amber-600">
                    {stats.namaste_codes?.toLocaleString() || '0'}
                  </p>
                </div>
                <Database className="h-8 w-8 text-amber-600" />
              </div>
            </CardContent>
          </Card>

          <Card className="medical-card">
            <CardContent className="p-6">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm font-medium text-gray-600">FHIR Bundles</p>
                  <p className="text-3xl font-bold text-blue-600">
                    {stats.fhir_bundles?.toLocaleString() || '0'}
                  </p>
                </div>
                <FileCode className="h-8 w-8 text-blue-600" />
              </div>
            </CardContent>
          </Card>

          <Card className="medical-card">
            <CardContent className="p-6">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm font-medium text-gray-600">Categories</p>
                  <p className="text-3xl font-bold text-purple-600">
                    {stats.categories || '0'}
                  </p>
                </div>
                <TrendingUp className="h-8 w-8 text-purple-600" />
              </div>
            </CardContent>
          </Card>
        </div>
      )}

      {/* Top Categories */}
      {stats?.top_categories && (
        <Card className="medical-card">
          <CardHeader>
            <CardTitle className="flex items-center space-x-2">
              <BarChart3 className="h-5 w-5" />
              <span>Top Categories</span>
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {stats.top_categories.map((category, index) => (
                <div key={category.category} className="flex items-center space-x-3 p-3 bg-gray-50 rounded-lg">
                  <div className="text-2xl font-bold text-emerald-600">
                    #{index + 1}
                  </div>
                  <div className="flex-1">
                    <p className="font-medium text-gray-800">{category.category}</p>
                    <p className="text-sm text-gray-600">{category.count} codes</p>
                  </div>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      )}

      {/* Filters and Search */}
      <Card className="medical-card">
        <CardContent className="p-6">
          <div className="flex flex-col md:flex-row gap-4">
            <div className="flex-1">
              <Input
                placeholder="Search mappings by code or title..."
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                className="w-full"
              />
            </div>
            
            <Select value={statusFilter} onValueChange={setStatusFilter}>
              <SelectTrigger className="w-48">
                <SelectValue placeholder="Filter by status" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All Status</SelectItem>
                <SelectItem value="mapped">Mapped</SelectItem>
                <SelectItem value="pending">Pending</SelectItem>
                <SelectItem value="error">Error</SelectItem>
              </SelectContent>
            </Select>

            <Select value={sortBy} onValueChange={setSortBy}>
              <SelectTrigger className="w-48">
                <SelectValue placeholder="Sort by" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="created_at">Created Date</SelectItem>
                <SelectItem value="namaste_code">NAMASTE Code</SelectItem>
                <SelectItem value="icd11_code">ICD-11 Code</SelectItem>
              </SelectContent>
            </Select>
          </div>
        </CardContent>
      </Card>

      {/* Mappings Table */}
      <Card className="medical-card">
        <CardHeader>
          <CardTitle className="flex items-center justify-between">
            <span>Healthcare Mappings ({filteredMappings.length})</span>
            <Badge variant="outline">
              {filteredMappings.length} of {mappings.length}
            </Badge>
          </CardTitle>
        </CardHeader>
        <CardContent>
          {filteredMappings.length > 0 ? (
            <div className="space-y-4">
              {filteredMappings.map((mapping) => (
                <div
                  key={mapping.id}
                  className="p-4 border border-gray-200 rounded-lg hover:shadow-md transition-all"
                >
                  <div className="flex items-center justify-between">
                    <div className="flex-1 space-y-2">
                      <div className="flex items-center space-x-3">
                        <Badge className="badge-namaste font-mono">
                          {mapping.namaste_code}
                        </Badge>
                        <ArrowUpRight className="h-4 w-4 text-gray-400" />
                        <Badge className="badge-icd11 font-mono">
                          {mapping.icd11_code}
                        </Badge>
                        <Badge 
                          className={`${
                            mapping.status === 'mapped' ? 'badge-mapped' : 
                            mapping.status === 'pending' ? 'badge-pending' : 
                            'badge-error'
                          }`}
                        >
                          {mapping.status}
                        </Badge>
                      </div>
                      
                      <p className="font-medium text-gray-800 line-clamp-1">
                        {mapping.icd11_title}
                      </p>
                      
                      <div className="flex items-center space-x-4 text-sm text-gray-600">
                        <span className="flex items-center space-x-1">
                          <Calendar className="h-3 w-3" />
                          <span>{formatDate(mapping.created_at)}</span>
                        </span>
                        <span className="flex items-center space-x-1">
                          <FileCode className="h-3 w-3" />
                          <span>Bundle: {mapping.fhir_bundle_id.split('-')[0]}...</span>
                        </span>
                      </div>
                    </div>
                    
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => handleViewMapping(mapping)}
                    >
                      <Eye className="h-4 w-4 mr-1" />
                      View
                    </Button>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="text-center py-12 text-gray-500">
              <Database className="h-12 w-12 mx-auto mb-4" />
              <p className="text-lg font-medium">No mappings found</p>
              <p>Create some mappings from the search interface to see them here.</p>
            </div>
          )}
        </CardContent>
      </Card>

      {/* FHIR Bundle Viewer Modal */}
      <Dialog open={!!selectedMapping} onOpenChange={() => {
        setSelectedMapping(null);
        setFhirBundle(null);
      }}>
        <DialogContent className="max-w-4xl max-h-[80vh] overflow-y-auto">
          <DialogHeader>
            <DialogTitle className="flex items-center space-x-2">
              <FileCode className="h-5 w-5 text-purple-600" />
              <span>FHIR Bundle Details</span>
            </DialogTitle>
          </DialogHeader>
          
          {selectedMapping && (
            <div className="space-y-6">
              {/* Mapping Summary */}
              <div className="p-4 bg-gradient-to-r from-emerald-50 to-blue-50 rounded-lg">
                <h3 className="font-semibold text-gray-800 mb-2">Mapping Summary</h3>
                <div className="flex items-center space-x-4">
                  <Badge className="badge-namaste font-mono">
                    {selectedMapping.namaste_code}
                  </Badge>
                  <ArrowUpRight className="h-4 w-4 text-gray-400" />
                  <Badge className="badge-icd11 font-mono">
                    {selectedMapping.icd11_code}
                  </Badge>
                </div>
                <p className="text-sm text-gray-600 mt-2">
                  {selectedMapping.icd11_title}
                </p>
                <p className="text-xs text-gray-500 mt-1">
                  Created: {formatDate(selectedMapping.created_at)}
                </p>
              </div>

              {/* FHIR Bundle */}
              {fhirBundle ? (
                <div className="space-y-4">
                  <h3 className="font-semibold text-purple-800">FHIR Bundle (R4)</h3>
                  <div className="bg-gray-900 text-gray-100 p-4 rounded-lg overflow-x-auto">
                    <pre className="text-sm whitespace-pre-wrap">
                      {JSON.stringify(fhirBundle, null, 2)}
                    </pre>
                  </div>
                  
                  <div className="flex justify-end space-x-2">
                    <Button
                      variant="outline"
                      onClick={() => {
                        navigator.clipboard.writeText(JSON.stringify(fhirBundle, null, 2));
                        toast.success('FHIR bundle copied to clipboard');
                      }}
                    >
                      Copy Bundle
                    </Button>
                    <Button
                      onClick={() => {
                        const blob = new Blob([JSON.stringify(fhirBundle, null, 2)], { 
                          type: 'application/json' 
                        });
                        const url = window.URL.createObjectURL(blob);
                        const a = document.createElement('a');
                        a.href = url;
                        a.download = `fhir-bundle-${selectedMapping.fhir_bundle_id}.json`;
                        a.click();
                        window.URL.revokeObjectURL(url);
                        toast.success('FHIR bundle downloaded');
                      }}
                    >
                      <Download className="h-4 w-4 mr-2" />
                      Download
                    </Button>
                  </div>
                </div>
              ) : (
                <div className="flex items-center justify-center h-32">
                  <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-purple-600"></div>
                </div>
              )}
            </div>
          )}
        </DialogContent>
      </Dialog>
    </div>
  );
};

export default MappingDashboard;