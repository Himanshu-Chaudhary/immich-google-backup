import React, { useState, useEffect } from 'react';
import { 
  PlayIcon, 
  PauseIcon, 
  ClockIcon,
  DocumentTextIcon,
  CogIcon
} from '@heroicons/react/24/outline';
import { apiService } from '../services/api';

interface Job {
  id: string;
  name: string;
  next_run: string | null;
  trigger: string;
}

interface JobStatus {
  jobs: Job[];
  auto_scan_enabled: boolean;
  auto_upload_enabled: boolean;
  scan_interval_hours: number;
}

interface LogResponse {
  logs: string[];
  total_lines: number;
  returned_lines: number;
}

const JobManager: React.FC = () => {
  const [jobStatus, setJobStatus] = useState<JobStatus | null>(null);
  const [logs, setLogs] = useState<LogResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [actionLoading, setActionLoading] = useState<string | null>(null);

  useEffect(() => {
    fetchJobStatus();
    fetchLogs();
  }, []);

  const fetchJobStatus = async () => {
    try {
      const data = await apiService.getJobStatus();
      setJobStatus(data);
    } catch (error) {
      console.error('Error fetching job status:', error);
    } finally {
      setLoading(false);
    }
  };

  const fetchLogs = async () => {
    try {
      const data = await apiService.getLogs();
      setLogs(data);
    } catch (error) {
      console.error('Error fetching logs:', error);
    }
  };

  const handleJobAction = async (jobId: string, action: 'pause' | 'resume') => {
    setActionLoading(jobId);
    try {
      if (action === 'pause') {
        await apiService.pauseJob(jobId);
      } else {
        await apiService.resumeJob(jobId);
      }
      await fetchJobStatus();
      alert(`Job ${action}d successfully`);
    } catch (error) {
      console.error(`Error ${action}ing job:`, error);
      alert(`Error ${action}ing job. Please try again.`);
    } finally {
      setActionLoading(null);
    }
  };

  const handleManualRun = async (type: 'scan' | 'upload') => {
    setActionLoading(`manual-${type}`);
    try {
      if (type === 'scan') {
        await apiService.runManualScan();
        alert('Manual scan completed successfully');
      } else {
        await apiService.runManualUpload();
        alert('Manual upload completed successfully');
      }
      await fetchJobStatus();
    } catch (error) {
      console.error(`Error running manual ${type}:`, error);
      alert(`Error running manual ${type}. Please try again.`);
    } finally {
      setActionLoading(null);
    }
  };

  const formatNextRun = (nextRun: string | null) => {
    if (!nextRun) return 'Not scheduled';
    try {
      const date = new Date(nextRun);
      return date.toLocaleString();
    } catch {
      return 'Invalid date';
    }
  };

  if (loading) {
    return (
      <div className="animate-pulse">
        <div className="grid grid-cols-1 gap-6">
          {[...Array(3)].map((_, i) => (
            <div key={i} className="bg-white shadow rounded-lg p-6">
              <div className="h-4 bg-gray-300 rounded w-1/3 mb-4"></div>
              <div className="h-3 bg-gray-300 rounded w-full mb-2"></div>
              <div className="h-3 bg-gray-300 rounded w-2/3"></div>
            </div>
          ))}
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
            Job Manager
          </h2>
          <p className="mt-1 text-sm text-gray-500">
            Manage automatic jobs and view system logs
          </p>
        </div>
        <div className="mt-4 flex space-x-3 md:mt-0 md:ml-4">
          <button
            onClick={() => fetchJobStatus()}
            className="inline-flex items-center px-3 py-2 border border-gray-300 rounded-md shadow-sm text-sm font-medium text-gray-700 bg-white hover:bg-gray-50"
          >
            <CogIcon className="h-4 w-4 mr-2" />
            Refresh
          </button>
        </div>
      </div>

      {/* Job Configuration Overview */}
      <div className="bg-white shadow rounded-lg mb-6">
        <div className="px-4 py-5 sm:p-6">
          <h3 className="text-lg font-medium text-gray-900 mb-4">Configuration</h3>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
            <div className="text-center">
              <div className={`text-2xl font-bold ${jobStatus?.auto_scan_enabled ? 'text-green-600' : 'text-gray-400'}`}>
                {jobStatus?.auto_scan_enabled ? 'Enabled' : 'Disabled'}
              </div>
              <div className="text-sm text-gray-500">Auto Scan</div>
            </div>
            <div className="text-center">
              <div className={`text-2xl font-bold ${jobStatus?.auto_upload_enabled ? 'text-green-600' : 'text-gray-400'}`}>
                {jobStatus?.auto_upload_enabled ? 'Enabled' : 'Disabled'}
              </div>
              <div className="text-sm text-gray-500">Auto Upload</div>
            </div>
            <div className="text-center">
              <div className="text-2xl font-bold text-blue-600">
                {jobStatus?.scan_interval_hours || 0}h
              </div>
              <div className="text-sm text-gray-500">Interval</div>
            </div>
          </div>
        </div>
      </div>

      {/* Manual Actions */}
      <div className="bg-white shadow rounded-lg mb-6">
        <div className="px-4 py-5 sm:p-6">
          <h3 className="text-lg font-medium text-gray-900 mb-4">Manual Actions</h3>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <button
              onClick={() => handleManualRun('scan')}
              disabled={actionLoading === 'manual-scan'}
              className="inline-flex items-center justify-center px-4 py-2 border border-transparent rounded-md shadow-sm text-sm font-medium text-white bg-blue-600 hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500 disabled:opacity-50"
            >
              <PlayIcon className="h-4 w-4 mr-2" />
              {actionLoading === 'manual-scan' ? 'Running...' : 'Run Manual Scan'}
            </button>
            <button
              onClick={() => handleManualRun('upload')}
              disabled={actionLoading === 'manual-upload'}
              className="inline-flex items-center justify-center px-4 py-2 border border-transparent rounded-md shadow-sm text-sm font-medium text-white bg-green-600 hover:bg-green-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-green-500 disabled:opacity-50"
            >
              <PlayIcon className="h-4 w-4 mr-2" />
              {actionLoading === 'manual-upload' ? 'Running...' : 'Run Manual Upload'}
            </button>
          </div>
        </div>
      </div>

      {/* Scheduled Jobs */}
      {jobStatus && jobStatus.jobs.length > 0 && (
        <div className="bg-white shadow rounded-lg mb-6">
          <div className="px-4 py-5 sm:p-6">
            <h3 className="text-lg font-medium text-gray-900 mb-4">Scheduled Jobs</h3>
            <div className="space-y-4">
              {jobStatus.jobs.map((job) => (
                <div key={job.id} className="flex items-center justify-between p-4 border rounded-lg">
                  <div className="flex-1">
                    <h4 className="text-sm font-medium text-gray-900">{job.name}</h4>
                    <div className="flex items-center mt-1 text-sm text-gray-500">
                      <ClockIcon className="h-4 w-4 mr-1" />
                      Next run: {formatNextRun(job.next_run)}
                    </div>
                    <div className="text-xs text-gray-400 mt-1">
                      Trigger: {job.trigger}
                    </div>
                  </div>
                  <div className="flex space-x-2">
                    <button
                      onClick={() => handleJobAction(job.id, 'pause')}
                      disabled={actionLoading === job.id}
                      className="inline-flex items-center px-3 py-1 border border-gray-300 rounded text-xs font-medium text-gray-700 bg-white hover:bg-gray-50 disabled:opacity-50"
                    >
                      <PauseIcon className="h-3 w-3 mr-1" />
                      Pause
                    </button>
                    <button
                      onClick={() => handleJobAction(job.id, 'resume')}
                      disabled={actionLoading === job.id}
                      className="inline-flex items-center px-3 py-1 border border-gray-300 rounded text-xs font-medium text-gray-700 bg-white hover:bg-gray-50 disabled:opacity-50"
                    >
                      <PlayIcon className="h-3 w-3 mr-1" />
                      Resume
                    </button>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Logs */}
      <div className="bg-white shadow rounded-lg">
        <div className="px-4 py-5 sm:p-6">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-lg font-medium text-gray-900">Recent Logs</h3>
            <button
              onClick={fetchLogs}
              className="inline-flex items-center px-3 py-2 border border-gray-300 rounded-md shadow-sm text-sm font-medium text-gray-700 bg-white hover:bg-gray-50"
            >
              <DocumentTextIcon className="h-4 w-4 mr-2" />
              Refresh Logs
            </button>
          </div>
          
          {logs && (
            <div className="mb-4 text-sm text-gray-500">
              Showing {logs.returned_lines} of {logs.total_lines} log lines
            </div>
          )}
          
          <div className="bg-gray-900 rounded-lg p-4 h-96 overflow-y-auto">
            <pre className="text-sm text-green-400 font-mono whitespace-pre-wrap">
              {logs?.logs.join('\n') || 'No logs available'}
            </pre>
          </div>
        </div>
      </div>
    </div>
  );
};

export default JobManager; 