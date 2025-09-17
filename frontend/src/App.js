import React, { useState, useEffect } from 'react';
import { BrowserRouter, Routes, Route } from 'react-router-dom';
import axios from 'axios';
import './App.css';

// Components
import SearchInterface from './components/SearchInterface';
import MappingDashboard from './components/MappingDashboard';
import Navigation from './components/Navigation';
import { Toaster } from './components/ui/sonner';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

// Create axios instance with default config
const api = axios.create({
  baseURL: API,
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json'
  }
});

// Axios interceptor for error handling
api.interceptors.response.use(
  response => response,
  error => {
    console.error('API Error:', error);
    return Promise.reject(error);
  }
);

export { api };

const App = () => {
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);

  // Load system statistics
  useEffect(() => {
    const loadStats = async () => {
      try {
        const response = await api.get('/stats');
        setStats(response.data);
      } catch (error) {
        console.error('Failed to load stats:', error);
      } finally {
        setLoading(false);
      }
    };

    loadStats();
  }, []);

  if (loading) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-emerald-50 via-white to-blue-50 flex items-center justify-center">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-emerald-600 mx-auto mb-4"></div>
          <p className="text-gray-600 font-medium">Loading Healthcare Interoperability System...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="App">
      <BrowserRouter>
        <div className="min-h-screen bg-gradient-to-br from-emerald-50 via-white to-blue-50">
          <Navigation stats={stats} />
          
          <main className="container mx-auto px-4 py-8">
            <Routes>
              <Route 
                path="/" 
                element={<SearchInterface stats={stats} />} 
              />
              <Route 
                path="/dashboard" 
                element={<MappingDashboard />} 
              />
            </Routes>
          </main>
          
          <Toaster 
            position="top-right"
            expand={true}
            richColors
            closeButton
          />
        </div>
      </BrowserRouter>
    </div>
  );
};

export default App;