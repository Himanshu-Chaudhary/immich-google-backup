import React, { useState } from 'react';
import { PhotoIcon, VideoCameraIcon, ChevronLeftIcon, ChevronRightIcon } from '@heroicons/react/24/solid';
import { apiService, ImmichAsset, ScanResponse } from '../services/api';

const PhotoCard: React.FC<{ photo: ImmichAsset; onSelect: (id: string) => void; isSelected: boolean }> = ({ photo, onSelect, isSelected }) => {
  return (
    <div 
      className={`bg-white rounded-lg shadow-md hover:shadow-lg transition-all duration-200 cursor-pointer transform hover:scale-105 ${
        isSelected ? 'ring-2 ring-blue-500' : ''
      }`} 
      onClick={() => onSelect(photo.id)}
    >
      <div className="aspect-square overflow-hidden rounded-t-lg">
        <img 
          src={photo.thumbnailUrl} 
          alt={photo.originalFileName} 
          className="w-full h-full object-cover"
          onError={(e) => {
            const target = e.target as HTMLImageElement;
            target.src = 'data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMjAwIiBoZWlnaHQ9IjIwMCIgdmlld0JveD0iMCAwIDIwMCAyMDAiIGZpbGw9Im5vbmUiIHhtbG5zPSJodHRwOi8vd3d3LnczLm9yZy8yMDAwL3N2ZyI+CjxyZWN0IHdpZHRoPSIyMDAiIGhlaWdodD0iMjAwIiBmaWxsPSIjRjNGNEY2Ii8+CjxwYXRoIGQ9Ik0xMDAgNzBWMTMwTTcwIDEwMEgxMzAiIHN0cm9rZT0iIzlDQTNBRiIgc3Ryb2tlLXdpZHRoPSI0IiBzdHJva2UtbGluZWNhcD0icm91bmQiLz4KPC9zdmc+';
          }}
        />
      </div>
      <div className="p-3">
        <h3 className="text-sm font-medium text-gray-900 truncate mb-1">{photo.originalFileName}</h3>
        <div className="flex items-center justify-between text-xs text-gray-500">
          <span>{photo.fileSize ? `${(photo.fileSize / 1024 / 1024).toFixed(2)} MB` : 'Size unknown'}</span>
          <span className="capitalize">{photo.type}</span>
        </div>
      </div>
    </div>
  );
};

const PhotoScanner: React.FC = () => {
  const [selectedPhotos, setSelectedPhotos] = useState<Set<string>>(new Set());
  const [assets, setAssets] = useState<ImmichAsset[]>([]);
  const [currentPage, setCurrentPage] = useState(0);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [summary, setSummary] = useState<{
    total_found: number;
    already_processed: number;
    filtered_by_size: number;
  } | null>(null);
  
  const pageSize = 20;
  const totalPages = Math.ceil((summary?.total_found || 0) / pageSize);

  const handleScanPhotos = async () => {
    setLoading(true);
    setError(null);
    try {
      const response = await apiService.scanPaginated(0, pageSize);
      setAssets(response.new_photos);
      setSummary({
        total_found: response.total_found,
        already_processed: response.already_processed,
        filtered_by_size: response.filtered_by_size,
      });
      setCurrentPage(0);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to scan photos');
    } finally {
      setLoading(false);
    }
  };

  const loadPage = async (page: number) => {
    setLoading(true);
    setError(null);
    try {
      const skip = page * pageSize;
      const response = await apiService.scanPaginated(skip, pageSize);
      setAssets(response.new_photos);
      setCurrentPage(page);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load page');
    } finally {
      setLoading(false);
    }
  };

  const handleSelectPhoto = (id: string) => {
    setSelectedPhotos(prev => {
      const newSelection = new Set(prev);
      if (newSelection.has(id)) {
        newSelection.delete(id);
      } else {
        newSelection.add(id);
      }
      return newSelection;
    });
  };

  const handlePreviousPage = () => {
    if (currentPage > 0) {
      loadPage(currentPage - 1);
    }
  };

  const handleNextPage = () => {
    if (currentPage < totalPages - 1) {
      loadPage(currentPage + 1);
    }
  };

  return (
    <div className="min-h-screen bg-gray-50 p-6">
      <div className="max-w-7xl mx-auto">
        <div className="mb-8">
          <h1 className="text-3xl font-bold text-gray-900 mb-4">Photo Scanner</h1>
          
          {/* Scan Button */}
          <button
            onClick={handleScanPhotos}
            disabled={loading}
            className="bg-blue-600 hover:bg-blue-700 disabled:bg-blue-400 text-white font-semibold py-3 px-6 rounded-lg shadow-md hover:shadow-lg transition-all duration-200 flex items-center space-x-2"
          >
            <PhotoIcon className="w-5 h-5" />
            <span>{loading ? 'Scanning...' : 'Scan for Photos'}</span>
          </button>
        </div>

        {/* Summary Panel */}
        {summary && (
          <div className="bg-white rounded-lg shadow-md p-6 mb-8">
            <h2 className="text-lg font-semibold text-gray-900 mb-4">Scan Summary</h2>
            <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
              <div className="bg-blue-50 rounded-lg p-4 text-center">
                <div className="text-2xl font-bold text-blue-600">{summary.total_found}</div>
                <div className="text-sm text-blue-800">Total Found</div>
              </div>
              <div className="bg-green-50 rounded-lg p-4 text-center">
                <div className="text-2xl font-bold text-green-600">{assets.length}</div>
                <div className="text-sm text-green-800">New Photos</div>
              </div>
              <div className="bg-yellow-50 rounded-lg p-4 text-center">
                <div className="text-2xl font-bold text-yellow-600">{summary.already_processed}</div>
                <div className="text-sm text-yellow-800">Already Processed</div>
              </div>
              <div className="bg-gray-50 rounded-lg p-4 text-center">
                <div className="text-2xl font-bold text-gray-600">{summary.filtered_by_size}</div>
                <div className="text-sm text-gray-800">Filtered by Size</div>
              </div>
            </div>
          </div>
        )}
        
        {/* Error Message */}
        {error && (
          <div className="bg-red-50 border border-red-200 rounded-lg p-4 mb-6">
            <div className="text-red-800">Error: {error}</div>
          </div>
        )}
        
        {/* Loading State */}
        {loading && (
          <div className="text-center py-8">
            <div className="inline-block animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"></div>
            <div className="mt-2 text-gray-600">Loading...</div>
          </div>
        )}

        {/* Photo Grid */}
        {assets.length > 0 && (
          <>
            <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4 xl:grid-cols-5 gap-6 mb-8">
              {assets.map((photo) => (
                <PhotoCard 
                  key={photo.id} 
                  photo={photo} 
                  onSelect={handleSelectPhoto} 
                  isSelected={selectedPhotos.has(photo.id)} 
                />
              ))}
            </div>

            {/* Pagination Controls */}
            {totalPages > 1 && (
              <div className="flex items-center justify-between bg-white rounded-lg shadow-md p-4">
                <button
                  onClick={handlePreviousPage}
                  disabled={currentPage === 0 || loading}
                  className="flex items-center space-x-2 px-4 py-2 bg-gray-100 hover:bg-gray-200 disabled:bg-gray-50 disabled:text-gray-400 text-gray-700 rounded-lg transition-colors duration-200"
                >
                  <ChevronLeftIcon className="w-4 h-4" />
                  <span>Previous</span>
                </button>
                
                <div className="flex items-center space-x-2">
                  <span className="text-sm text-gray-600">
                    Page {currentPage + 1} of {totalPages}
                  </span>
                  <span className="text-xs text-gray-500">
                    ({currentPage * pageSize + 1}-{Math.min((currentPage + 1) * pageSize, summary?.total_found || 0)} of {summary?.total_found || 0})
                  </span>
                </div>
                
                <button
                  onClick={handleNextPage}
                  disabled={currentPage >= totalPages - 1 || loading}
                  className="flex items-center space-x-2 px-4 py-2 bg-gray-100 hover:bg-gray-200 disabled:bg-gray-50 disabled:text-gray-400 text-gray-700 rounded-lg transition-colors duration-200"
                >
                  <span>Next</span>
                  <ChevronRightIcon className="w-4 h-4" />
                </button>
              </div>
            )}
          </>
        )}

        {/* Selected Photos Actions */}
        {selectedPhotos.size > 0 && (
          <div className="fixed bottom-6 right-6 bg-white rounded-lg shadow-lg p-4">
            <div className="text-sm text-gray-600 mb-2">
              {selectedPhotos.size} photo{selectedPhotos.size !== 1 ? 's' : ''} selected
            </div>
            <div className="flex space-x-2">
              <button className="px-3 py-1 bg-green-600 hover:bg-green-700 text-white text-sm rounded transition-colors duration-200">
                Upload
              </button>
              <button className="px-3 py-1 bg-blue-600 hover:bg-blue-700 text-white text-sm rounded transition-colors duration-200">
                Mark Processed
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

export default PhotoScanner; 