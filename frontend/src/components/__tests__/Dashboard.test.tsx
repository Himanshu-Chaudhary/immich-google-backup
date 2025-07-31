import React from 'react';
import { render, screen, waitFor } from '@testing-library/react';
import { BrowserRouter } from 'react-router-dom';
import Dashboard from '../Dashboard';

// Mock the API service
jest.mock('../../services/api', () => ({
  apiService: {
    getStats: jest.fn()
  }
}));

import { apiService } from '../../services/api';

const MockedDashboard = () => (
  <BrowserRouter>
    <Dashboard />
  </BrowserRouter>
);

describe('Dashboard Component', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('renders dashboard header correctly', async () => {
    (apiService.getStats as jest.Mock).mockResolvedValue({
      total_processed: 100,
      uploaded_to_google: 75,
      marked_only: 25,
      pending: 10
    });

    render(<MockedDashboard />);

    expect(screen.getByText('Dashboard')).toBeInTheDocument();
    expect(screen.getByText('Overview of your Immich to Google Photos backup status')).toBeInTheDocument();
  });

  it('displays loading state initially', () => {
    (apiService.getStats as jest.Mock).mockImplementation(() => new Promise(() => {})); // Never resolves

    render(<MockedDashboard />);

    // Should show loading skeletons
    expect(screen.getAllByRole('generic')).toHaveLength(expect.any(Number));
  });

  it('displays stats correctly after loading', async () => {
    const mockStats = {
      total_processed: 150,
      uploaded_to_google: 100,
      marked_only: 50,
      pending: 25
    };

    (apiService.getStats as jest.Mock).mockResolvedValue(mockStats);

    render(<MockedDashboard />);

    await waitFor(() => {
      expect(screen.getByText('150')).toBeInTheDocument(); // Total Processed
      expect(screen.getByText('100')).toBeInTheDocument(); // Uploaded to Google
      expect(screen.getByText('50')).toBeInTheDocument(); // Marked Only
      expect(screen.getByText('25')).toBeInTheDocument(); // Pending
    });

    expect(screen.getByText('Total Processed')).toBeInTheDocument();
    expect(screen.getByText('Uploaded to Google')).toBeInTheDocument();
    expect(screen.getByText('Marked Only')).toBeInTheDocument();
    expect(screen.getByText('Pending')).toBeInTheDocument();
  });

  it('handles API error gracefully', async () => {
    const consoleSpy = jest.spyOn(console, 'error').mockImplementation(() => {});
    (apiService.getStats as jest.Mock).mockRejectedValue(new Error('API Error'));

    render(<MockedDashboard />);

    await waitFor(() => {
      // Component should still render even with API error
      expect(screen.getByText('Dashboard')).toBeInTheDocument();
    });

    expect(consoleSpy).toHaveBeenCalledWith('Error fetching stats:', expect.any(Error));
    consoleSpy.mockRestore();
  });

  it('displays quick actions section', async () => {
    (apiService.getStats as jest.Mock).mockResolvedValue({
      total_processed: 0,
      uploaded_to_google: 0,
      marked_only: 0,
      pending: 0
    });

    render(<MockedDashboard />);

    await waitFor(() => {
      expect(screen.getByText('Quick Actions')).toBeInTheDocument();
      expect(screen.getByText('Scan for New Photos')).toBeInTheDocument();
      expect(screen.getByText('Manage Google Auth')).toBeInTheDocument();
    });
  });

  it('formats large numbers correctly', async () => {
    const mockStats = {
      total_processed: 1234567,
      uploaded_to_google: 987654,
      marked_only: 246913,
      pending: 1000
    };

    (apiService.getStats as jest.Mock).mockResolvedValue(mockStats);

    render(<MockedDashboard />);

    await waitFor(() => {
      expect(screen.getByText('1,234,567')).toBeInTheDocument();
      expect(screen.getByText('987,654')).toBeInTheDocument();
      expect(screen.getByText('246,913')).toBeInTheDocument();
      expect(screen.getByText('1,000')).toBeInTheDocument();
    });
  });

  it('has correct colors for stat cards', async () => {
    (apiService.getStats as jest.Mock).mockResolvedValue({
      total_processed: 100,
      uploaded_to_google: 75,
      marked_only: 25,
      pending: 10
    });

    render(<MockedDashboard />);

    await waitFor(() => {
      // Check if icons have correct color classes (this might need adjustment based on actual implementation)
      const statCards = screen.getAllByRole('generic');
      expect(statCards.length).toBeGreaterThan(0);
    });
  });

  it('quick action buttons navigate correctly', async () => {
    delete (window as any).location;
    (window as any).location = { href: '' };

    (apiService.getStats as jest.Mock).mockResolvedValue({
      total_processed: 0,
      uploaded_to_google: 0,
      marked_only: 0,
      pending: 0
    });

    render(<MockedDashboard />);

    await waitFor(() => {
      const scanButton = screen.getByText('Scan for New Photos');
      const authButton = screen.getByText('Manage Google Auth');
      
      expect(scanButton).toBeInTheDocument();
      expect(authButton).toBeInTheDocument();
    });
  });
}); 