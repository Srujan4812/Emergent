import React from 'react';
import { Link, useLocation } from 'react-router-dom';
import { Activity, Search, BarChart3, Stethoscope } from 'lucide-react';

const Navigation = ({ stats }) => {
  const location = useLocation();

  return (
    <nav className="glass-strong border-b border-emerald-100 sticky top-0 z-50">
      <div className="container mx-auto px-4">
        <div className="flex items-center justify-between h-16">
          {/* Logo and Title */}
          <div className="flex items-center space-x-3">
            <div className="p-2 bg-gradient-to-br from-emerald-500 to-blue-500 rounded-xl">
              <Stethoscope className="h-6 w-6 text-white" />
            </div>
            <div>
              <h1 className="text-xl font-bold text-gradient">
                Healthcare Bridge
              </h1>
              <p className="text-xs text-gray-600">
                NAMASTE → ICD-11 → FHIR Interoperability
              </p>
            </div>
          </div>

          {/* Navigation Links */}
          <div className="flex items-center space-x-1">
            <Link
              to="/"
              className={`flex items-center space-x-2 px-4 py-2 rounded-lg transition-all ${
                location.pathname === '/'
                  ? 'bg-emerald-100 text-emerald-700 shadow-sm'
                  : 'text-gray-600 hover:bg-emerald-50 hover:text-emerald-600'
              }`}
            >
              <Search className="h-4 w-4" />
              <span className="font-medium">Search & Map</span>
            </Link>
            
            <Link
              to="/dashboard"
              className={`flex items-center space-x-2 px-4 py-2 rounded-lg transition-all ${
                location.pathname === '/dashboard'
                  ? 'bg-blue-100 text-blue-700 shadow-sm'
                  : 'text-gray-600 hover:bg-blue-50 hover:text-blue-600'
              }`}
            >
              <BarChart3 className="h-4 w-4" />
              <span className="font-medium">Dashboard</span>
            </Link>
          </div>

          {/* System Stats */}
          {stats && (
            <div className="hidden md:flex items-center space-x-6">
              <div className="flex items-center space-x-2">
                <div className="status-dot status-active"></div>
                <div className="text-right">
                  <p className="text-sm font-semibold text-gray-800">
                    {stats.namaste_codes?.toLocaleString() || '0'}
                  </p>
                  <p className="text-xs text-gray-500">NAMASTE Codes</p>
                </div>
              </div>
              
              <div className="flex items-center space-x-2">
                <Activity className="h-4 w-4 text-emerald-600" />
                <div className="text-right">
                  <p className="text-sm font-semibold text-gray-800">
                    {stats.mappings?.toLocaleString() || '0'}
                  </p>
                  <p className="text-xs text-gray-500">Mappings</p>
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </nav>
  );
};

export default Navigation;