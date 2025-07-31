import { rest } from 'msw';

const API_BASE = 'http://localhost:8000';

export const handlers = [
  // Health check
  rest.get(`${API_BASE}/health`, (req, res, ctx) => {
    return res(
      ctx.json({
        status: 'healthy',
        timestamp: '2023-12-01T10:00:00Z'
      })
    );
  }),

  // Scan endpoint
  rest.post(`${API_BASE}/scan`, (req, res, ctx) => {
    return res(
      ctx.json({
        total_found: 5,
        new_photos: [
          {
            id: 'test-asset-1',
            originalFileName: 'photo1.jpg',
            originalPath: '/photos/photo1.jpg',
            type: 'IMAGE',
            fileCreatedAt: '2023-12-01T10:00:00Z',
            fileModifiedAt: '2023-12-01T10:00:00Z',
            fileSize: 5000000
          },
          {
            id: 'test-asset-2',
            originalFileName: 'video1.mp4',
            originalPath: '/photos/video1.mp4',
            type: 'VIDEO',
            fileCreatedAt: '2023-12-01T11:00:00Z',
            fileModifiedAt: '2023-12-01T11:00:00Z',
            fileSize: 15000000
          }
        ],
        already_processed: 2,
        filtered_by_size: 1
      })
    );
  }),

  // Upload endpoint
  rest.post(`${API_BASE}/upload`, (req, res, ctx) => {
    return res(
      ctx.json({
        success: ['test-asset-1'],
        failed: []
      })
    );
  }),

  // Mark processed endpoint
  rest.post(`${API_BASE}/mark-processed`, (req, res, ctx) => {
    return res(
      ctx.json({
        message: 'Marked 1 photos as processed'
      })
    );
  }),

  // Stats endpoint
  rest.get(`${API_BASE}/stats`, (req, res, ctx) => {
    return res(
      ctx.json({
        total_processed: 100,
        uploaded_to_google: 75,
        marked_only: 25,
        pending: 10
      })
    );
  }),

  // Google auth endpoints
  rest.get(`${API_BASE}/auth/google`, (req, res, ctx) => {
    return res(
      ctx.json({
        auth_url: 'https://accounts.google.com/oauth/authorize?...'
      })
    );
  }),

  rest.get(`${API_BASE}/auth/google/status`, (req, res, ctx) => {
    return res(
      ctx.json({
        authenticated: true
      })
    );
  }),

  rest.post(`${API_BASE}/auth/google/callback`, (req, res, ctx) => {
    return res(
      ctx.json({
        message: 'Authentication successful'
      })
    );
  }),

  rest.delete(`${API_BASE}/auth/google`, (req, res, ctx) => {
    return res(
      ctx.json({
        message: 'Authentication revoked'
      })
    );
  }),

  // Job management endpoints
  rest.get(`${API_BASE}/jobs/status`, (req, res, ctx) => {
    return res(
      ctx.json({
        jobs: [
          {
            id: 'auto_scan',
            name: 'Automatic Photo Scan',
            next_run: '2023-12-02T10:00:00Z',
            trigger: 'interval[24:00:00]'
          }
        ],
        auto_scan_enabled: true,
        auto_upload_enabled: false,
        scan_interval_hours: 24
      })
    );
  }),

  rest.post(`${API_BASE}/jobs/:jobId/pause`, (req, res, ctx) => {
    const { jobId } = req.params;
    return res(
      ctx.json({
        message: `Job ${jobId} paused`
      })
    );
  }),

  rest.post(`${API_BASE}/jobs/:jobId/resume`, (req, res, ctx) => {
    const { jobId } = req.params;
    return res(
      ctx.json({
        message: `Job ${jobId} resumed`
      })
    );
  }),

  rest.post(`${API_BASE}/jobs/run-scan`, (req, res, ctx) => {
    return res(
      ctx.json({
        message: 'Manual scan completed successfully'
      })
    );
  }),

  rest.post(`${API_BASE}/jobs/run-upload`, (req, res, ctx) => {
    return res(
      ctx.json({
        message: 'Manual upload completed successfully'
      })
    );
  }),

  // Logs endpoint
  rest.get(`${API_BASE}/logs`, (req, res, ctx) => {
    return res(
      ctx.json({
        logs: [
          '2023-12-01 10:00:00 | INFO | Application started',
          '2023-12-01 10:01:00 | INFO | Scanning for new photos',
          '2023-12-01 10:02:00 | INFO | Found 5 new photos'
        ],
        total_lines: 100,
        returned_lines: 3
      })
    );
  })
]; 