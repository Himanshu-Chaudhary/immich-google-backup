import React, { useState, useEffect } from 'react';
import { 
  ShieldCheckIcon, 
  ShieldExclamationIcon,
  ArrowTopRightOnSquareIcon 
} from '@heroicons/react/24/outline';
import { apiService, AuthStatus as AuthStatusType } from '../services/api';

const AuthStatus: React.FC = () => {
  const [authStatus, setAuthStatus] = useState<AuthStatusType | null>(null);
  const [loading, setLoading] = useState(true);
  const [actionLoading, setActionLoading] = useState(false);

  useEffect(() => {
    fetchAuthStatus();
  }, []);

  const fetchAuthStatus = async () => {
    try {
      const status = await apiService.getAuthStatus();
      setAuthStatus(status);
    } catch (error) {
      console.error('Error fetching auth status:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleAuthenticate = async () => {
    setActionLoading(true);
    try {
      const response = await apiService.getGoogleAuthUrl();
      window.open(response.auth_url, '_blank', 'width=500,height=600');
      
      // Poll for authentication status
      const pollInterval = setInterval(async () => {
        try {
          const status = await apiService.getAuthStatus();
          if (status.authenticated) {
            setAuthStatus(status);
            clearInterval(pollInterval);
            setActionLoading(false);
          }
        } catch (error) {
          console.error('Error polling auth status:', error);
        }
      }, 2000);

      // Stop polling after 2 minutes
      setTimeout(() => {
        clearInterval(pollInterval);
        setActionLoading(false);
      }, 120000);
      
    } catch (error) {
      console.error('Error getting auth URL:', error);
      alert('Error initiating authentication. Please try again.');
      setActionLoading(false);
    }
  };

  const handleRevoke = async () => {
    if (!window.confirm('Are you sure you want to revoke Google Photos authentication?')) {
      return;
    }

    setActionLoading(true);
    try {
      await apiService.revokeAuth();
      setAuthStatus({ authenticated: false });
      alert('Authentication revoked successfully.');
    } catch (error) {
      console.error('Error revoking auth:', error);
      alert('Error revoking authentication. Please try again.');
    } finally {
      setActionLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="animate-pulse">
        <div className="bg-white shadow rounded-lg">
          <div className="px-4 py-5 sm:p-6">
            <div className="h-6 bg-gray-300 rounded w-48 mb-4"></div>
            <div className="h-4 bg-gray-300 rounded w-full mb-2"></div>
            <div className="h-4 bg-gray-300 rounded w-3/4"></div>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div>
      {/* Header */}
      <div className="md:flex md:items-center md:justify-between mb-8">
        <div className="flex-1 min-w-0">
          <h2 className="text-2xl font-bold leading-7 text-gray-900 sm:text-3xl sm:truncate">
            Authentication Settings
          </h2>
          <p className="mt-1 text-sm text-gray-500">
            Manage Google Photos authentication for uploading photos
          </p>
        </div>
      </div>

      {/* Authentication Status */}
      <div className="bg-white shadow rounded-lg mb-6">
        <div className="px-4 py-5 sm:p-6">
          <div className="flex items-center mb-4">
            {authStatus?.authenticated ? (
              <ShieldCheckIcon className="h-8 w-8 text-green-500 mr-3" />
            ) : (
              <ShieldExclamationIcon className="h-8 w-8 text-red-500 mr-3" />
            )}
            <div>
              <h3 className="text-lg font-medium text-gray-900">
                Google Photos Authentication
              </h3>
              <p className="text-sm text-gray-500">
                {authStatus?.authenticated 
                  ? 'You are authenticated and can upload photos to Google Photos'
                  : 'You need to authenticate with Google Photos to upload photos'
                }
              </p>
            </div>
          </div>

          <div className="flex space-x-4">
            {authStatus?.authenticated ? (
              <button
                onClick={handleRevoke}
                disabled={actionLoading}
                className="inline-flex items-center px-4 py-2 border border-red-300 rounded-md shadow-sm text-sm font-medium text-red-700 bg-white hover:bg-red-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-red-500 disabled:opacity-50"
              >
                <ShieldExclamationIcon className="h-4 w-4 mr-2" />
                {actionLoading ? 'Revoking...' : 'Revoke Authentication'}
              </button>
            ) : (
              <button
                onClick={handleAuthenticate}
                disabled={actionLoading}
                className="inline-flex items-center px-4 py-2 border border-transparent rounded-md shadow-sm text-sm font-medium text-white bg-primary-600 hover:bg-primary-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-primary-500 disabled:opacity-50"
              >
                <ArrowTopRightOnSquareIcon className="h-4 w-4 mr-2" />
                {actionLoading ? 'Authenticating...' : 'Authenticate with Google Photos'}
              </button>
            )}
          </div>
        </div>
      </div>

      {/* Setup Instructions */}
      <div className="bg-white shadow rounded-lg">
        <div className="px-4 py-5 sm:p-6">
          <h3 className="text-lg font-medium text-gray-900 mb-4">Setup Instructions</h3>
          <div className="prose text-sm text-gray-600">
            <p className="mb-4">
              To use this service, you need to set up Google Photos API credentials:
            </p>
            <ol className="space-y-2 ml-4">
              <li>1. Go to the <a href="https://console.cloud.google.com/" target="_blank" rel="noopener noreferrer" className="text-primary-600 hover:text-primary-500">Google Cloud Console</a></li>
              <li>2. Create a new project or select an existing one</li>
              <li>3. Enable the Photos Library API</li>
              <li>4. Create OAuth 2.0 credentials (Web application)</li>
              <li>5. Add your domain to authorized redirect URIs</li>
              <li>6. Copy the Client ID and Client Secret to your environment variables</li>
            </ol>
            <div className="mt-4 p-4 bg-gray-50 rounded-md">
              <h4 className="font-medium text-gray-900 mb-2">Required Environment Variables:</h4>
              <ul className="text-xs font-mono space-y-1">
                <li>GOOGLE_PHOTOS_CLIENT_ID=your_client_id</li>
                <li>GOOGLE_PHOTOS_CLIENT_SECRET=your_client_secret</li>
              </ul>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default AuthStatus; 