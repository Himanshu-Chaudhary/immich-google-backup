import axios from 'axios';

// Determine backend API base URL:
// 1. Use REACT_APP_API_URL if provided at build time.
// 2. Fallback to current hostname with backend port mapping (8456 by default).
//    This makes the frontend work out-of-the-box when the backend is exposed on a
//    custom port via docker-compose (e.g. 0.0.0.0:8456->8000).

const fallbackPort = '8456';

const API_BASE_URL =
  process.env.REACT_APP_API_URL ||
  `${window.location.protocol}//${window.location.hostname}:${fallbackPort}`;

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

export interface ImmichAsset {
  id: string;
  originalFileName: string;
  originalPath: string;
  type: string;
  fileCreatedAt: string;
  fileModifiedAt: string;
  fileSize: number;
  thumbnailUrl: string;
  originalUrl: string;
  exifInfo?: any;
}

export interface ScanResponse {
  total_found: number;
  new_photos: ImmichAsset[];
  already_processed: number;
  filtered_by_size: number;
}

export interface UploadResponse {
  success: string[];
  failed: Array<{ asset_id: string; error: string }>;
}

export interface Stats {
  total_processed: number;
  uploaded_to_google: number;
  marked_only: number;
  pending: number;
}

export interface GoogleAuthResponse {
  auth_url: string;
}

export interface AuthStatus {
  authenticated: boolean;
}

export const apiService = {
  // Health check
  async healthCheck() {
    const response = await api.get('/health');
    return response.data;
  },

  // Scan for new photos
  async scanPhotos(): Promise<ScanResponse> {
    const response = await api.post('/scan');
    return response.data;
  },

  // Scan for photos with pagination
  async scanPaginated(skip: number = 0, take: number = 20): Promise<ScanResponse> {
    const response = await api.post(`/scan?skip=${skip}&take=${take}`);
    return response.data;
  },

  // Upload photos to Google Photos
  async uploadPhotos(assetIds: string[]): Promise<UploadResponse> {
    const response = await api.post('/upload', { asset_ids: assetIds });
    return response.data;
  },

  // Mark photos as processed
  async markProcessed(assetIds: string[]) {
    const response = await api.post('/mark-processed', { asset_ids: assetIds });
    return response.data;
  },

  // Get statistics
  async getStats(): Promise<Stats> {
    const response = await api.get('/stats');
    return response.data;
  },

  // Google Auth
  async getGoogleAuthUrl(): Promise<GoogleAuthResponse> {
    const response = await api.get('/auth/google');
    return response.data;
  },

  async handleGoogleCallback(code: string) {
    const response = await api.post('/auth/google/callback', { code });
    return response.data;
  },

  async getAuthStatus(): Promise<AuthStatus> {
    const response = await api.get('/auth/google/status');
    return response.data;
  },

  async revokeAuth() {
    const response = await api.delete('/auth/google');
    return response.data;
  },

  // Get processed photos
  async getProcessedPhotos(limit: number = 100, offset: number = 0) {
    const response = await api.get('/processed-photos', { 
      params: { limit, offset } 
    });
    return response.data;
  },

  // Job Management
  async getJobStatus() {
    const response = await api.get('/jobs/status');
    return response.data;
  },

  async pauseJob(jobId: string) {
    const response = await api.post(`/jobs/${jobId}/pause`);
    return response.data;
  },

  async resumeJob(jobId: string) {
    const response = await api.post(`/jobs/${jobId}/resume`);
    return response.data;
  },

  async runManualScan() {
    const response = await api.post('/jobs/run-scan');
    return response.data;
  },

  async runManualUpload() {
    const response = await api.post('/jobs/run-upload');
    return response.data;
  },

  // Logs
  async getLogs(lines: number = 100) {
    const response = await api.get('/logs', { 
      params: { lines } 
    });
    return response.data;
  },
};

export const fetchPaginatedAssets = async (skip: number, take: number): Promise<ScanResponse> => {
  const response = await api.post(`/scan?skip=${skip}&take=${take}`);
  return response.data;
};

export const getAssetCount = async (): Promise<{ total: number }> => {
  const response = await api.get(`/assets/count`);
  return response.data;
};

export const uploadPhotos = async (assetIds: string[]): Promise<any> => {
  // This is a placeholder for the actual upload implementation
  console.log('Uploading photos:', assetIds);
  return Promise.resolve({ success: [], failed: [] });
};

export const markPhotosAsProcessed = async (assetIds: string[]): Promise<void> => {
  // This is a placeholder for the actual mark as processed implementation
  console.log('Marking photos as processed:', assetIds);
  return Promise.resolve();
}; 