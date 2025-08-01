import React, { useState } from 'react';
import { 
  MagnifyingGlassIcon, 
  CloudArrowUpIcon, 
  CheckCircleIcon,
  PhotoIcon,
  VideoCameraIcon
} from '@heroicons/react/24/outline';
import { apiService, ScanResponse, ImmichAsset } from '../services/api';

const PhotoScanner: React.FC = () => {
  const [scanResults, setScanResults] = useState<ScanResponse | null>(null);
  const [selectedPhotos, setSelectedPhotos] = useState<Set<string>>(new Set());
  const [loading, setLoading] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [marking, setMarking] = useState(false);

  const handleScan = async () => {
    setLoading(true);
    try {
      const results = await apiService.scanPhotos();
      setScanResults(results);
      setSelectedPhotos(new Set());
    } catch (error) {
      console.error('Error scanning photos:', error);
      alert('Error scanning photos. Please check your configuration.');
    } finally {
      setLoading(false);
    }
  };

  const handleSelectPhoto = (assetId: string) => {
    const newSelected = new Set(selectedPhotos);
    if (newSelected.has(assetId)) {
      newSelected.delete(assetId);
    } else {
      newSelected.add(assetId);
    }
    setSelectedPhotos(newSelected);
  };

  const handleSelectAll = () => {
    if (!scanResults) return;
    
    if (selectedPhotos.size === scanResults.new_photos.length) {
      setSelectedPhotos(new Set());
    } else {
      setSelectedPhotos(new Set(scanResults.new_photos.map(photo => photo.id)));
    }
  };

  const handleUpload = async () => {
    if (selectedPhotos.size === 0) return;
    
    setUploading(true);
    try {
      const results = await apiService.uploadPhotos(Array.from(selectedPhotos));
      alert(`Upload completed! Success: ${results.success.length}, Failed: ${results.failed.length}`);
      
      // Remove successfully uploaded photos from the scan results
      if (scanResults) {
        const remainingPhotos = scanResults.new_photos.filter(
          photo => !results.success.includes(photo.id)
        );
        setScanResults({
          ...scanResults,
          new_photos: remainingPhotos
        });
      }
      setSelectedPhotos(new Set());
    } catch (error) {
      console.error('Error uploading photos:', error);
      alert('Error uploading photos. Please try again.');
    } finally {
      setUploading(false);
    }
  };

  const handleMarkProcessed = async () => {
    if (selectedPhotos.size === 0) return;
    
    setMarking(true);
    try {
      await apiService.markProcessed(Array.from(selectedPhotos));
      alert(`Marked ${selectedPhotos.size} photos as processed.`);
      
      // Remove marked photos from the scan results
      if (scanResults) {
        const remainingPhotos = scanResults.new_photos.filter(
          photo => !selectedPhotos.has(photo.id)
        );
        setScanResults({
          ...scanResults,
          new_photos: remainingPhotos
        });
      }
      setSelectedPhotos(new Set());
    } catch (error) {
      console.error('Error marking photos:', error);
      alert('Error marking photos. Please try again.');
    } finally {
      setMarking(false);
    }
  };

  const formatFileSize = (bytes: number) => {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
  };

  return (
    <div>
      {/* Header */}
      <div className="md:flex md:items-center md:justify-between mb-8">
        <div className="flex-1 min-w-0">
          <h2 className="text-2xl font-bold leading-7 text-gray-900 sm:text-3xl sm:truncate">
            Photo Scanner
          </h2>
          <p className="mt-1 text-sm text-gray-500">
            Scan for new photos in Immich and backup to Google Photos
          </p>
        </div>
        <div className="mt-4 flex md:mt-0 md:ml-4">
          <button
            onClick={handleScan}
            disabled={loading}
            className="inline-flex items-center px-4 py-2 border border-transparent rounded-md shadow-sm text-sm font-medium text-white bg-primary-600 hover:bg-primary-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-primary-500 disabled:opacity-50"
          >
            <MagnifyingGlassIcon className="h-4 w-4 mr-2" />
            {loading ? 'Scanning...' : 'Scan for Photos'}
          </button>
        </div>
      </div>

      {/* Scan Results Summary */}
      {scanResults && (
        <div className="bg-white shadow rounded-lg mb-6">
          <div className="px-4 py-5 sm:p-6">
            <h3 className="text-lg font-medium text-gray-900 mb-4">Scan Results</h3>
            <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
              <div className="text-center">
                <div className="text-2xl font-bold text-blue-600">{scanResults.total_found}</div>
                <div className="text-sm text-gray-500">Total Found</div>
              </div>
              <div className="text-center">
                <div className="text-2xl font-bold text-green-600">{scanResults.new_photos.length}</div>
                <div className="text-sm text-gray-500">New Photos</div>
              </div>
              <div className="text-center">
                <div className="text-2xl font-bold text-yellow-600">{scanResults.already_processed}</div>
                <div className="text-sm text-gray-500">Already Processed</div>
              </div>
              <div className="text-center">
                <div className="text-2xl font-bold text-red-600">{scanResults.filtered_by_size}</div>
                <div className="text-sm text-gray-500">Filtered by Size</div>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Actions */}
      {scanResults && scanResults.new_photos.length > 0 && (
        <div className="bg-white shadow rounded-lg mb-6">
          <div className="px-4 py-5 sm:p-6">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-lg font-medium text-gray-900">
                Actions ({selectedPhotos.size} selected)
              </h3>
              <button
                onClick={handleSelectAll}
                className="text-sm text-primary-600 hover:text-primary-500"
              >
                {selectedPhotos.size === scanResults.new_photos.length ? 'Deselect All' : 'Select All'}
              </button>
            </div>
            <div className="flex space-x-4">
              <button
                onClick={handleUpload}
                disabled={selectedPhotos.size === 0 || uploading}
                className="inline-flex items-center px-4 py-2 border border-transparent rounded-md shadow-sm text-sm font-medium text-white bg-green-600 hover:bg-green-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-green-500 disabled:opacity-50"
              >
                <CloudArrowUpIcon className="h-4 w-4 mr-2" />
                {uploading ? 'Uploading...' : `Upload to Google Photos (${selectedPhotos.size})`}
              </button>
              <button
                onClick={handleMarkProcessed}
                disabled={selectedPhotos.size === 0 || marking}
                className="inline-flex items-center px-4 py-2 border border-gray-300 rounded-md shadow-sm text-sm font-medium text-gray-700 bg-white hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-primary-500 disabled:opacity-50"
              >
                <CheckCircleIcon className="h-4 w-4 mr-2" />
                {marking ? 'Marking...' : `Mark as Processed (${selectedPhotos.size})`}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Photo Grid */}
      {scanResults && scanResults.new_photos.length > 0 && (
        <div className="bg-white shadow rounded-lg">
          <div className="px-4 py-5 sm:p-6">
            <h3 className="text-lg font-medium text-gray-900 mb-4">New Photos</h3>
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
              {scanResults.new_photos.map((photo) => (
                <div key={photo.id} className="relative group">
                  <div
                    className={`border-2 rounded-lg p-4 cursor-pointer transition-colors ${
                      selectedPhotos.has(photo.id)
                        ? 'border-primary-500 bg-primary-50'
                        : 'border-gray-200 hover:border-gray-300'
                    }`}
                    onClick={() => handleSelectPhoto(photo.id)}
                  >
                    <a href={photo.originalUrl} target="_blank" rel="noopener noreferrer" className="block mb-2">
                      <img
                        src={photo.thumbnailUrl}
                        alt={photo.originalFileName}
                        className="w-full h-40 object-cover rounded"
                      />
                    </a>
                    <div className="flex items-center mb-2">
                      {photo.type.toUpperCase() === 'IMAGE' ? (
                        <PhotoIcon className="h-5 w-5 text-blue-500 mr-2" />
                      ) : (
                        <VideoCameraIcon className="h-5 w-5 text-red-500 mr-2" />
                      )}
                      <a href={photo.originalUrl} target="_blank" rel="noopener noreferrer" className="text-sm font-medium text-gray-900 truncate underline">
                        {photo.originalFileName}
                      </a>
                    </div>
                    <div className="text-xs text-gray-500 space-y-1">
                      <div>Size: {formatFileSize(photo.fileSize)}</div>
                      <div>Type: {photo.type}</div>
                      <div>Created: {new Date(photo.fileCreatedAt).toLocaleDateString()}</div>
                    </div>
                    {selectedPhotos.has(photo.id) && (
                      <div className="absolute top-2 right-2">
                        <CheckCircleIcon className="h-5 w-5 text-primary-600" />
                      </div>
                    )}
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {scanResults && scanResults.new_photos.length === 0 && (
        <div className="text-center py-12">
          <PhotoIcon className="mx-auto h-12 w-12 text-gray-400" />
          <h3 className="mt-2 text-sm font-medium text-gray-900">No new photos found</h3>
          <p className="mt-1 text-sm text-gray-500">
            All photos have been processed or filtered by size limits.
          </p>
        </div>
      )}
    </div>
  );
};

export default PhotoScanner; 