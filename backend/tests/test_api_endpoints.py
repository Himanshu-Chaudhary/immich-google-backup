import pytest
from unittest.mock import Mock, patch, AsyncMock
import json
from models import ProcessedPhoto, GooglePhotosAuth


class TestBasicEndpoints:
    """Test basic API endpoints"""
    
    def test_root_endpoint(self, client):
        """Test root endpoint"""
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert data["message"] == "Immich Google Photos Backup Service"
        assert data["version"] == "1.0.0"
    
    def test_health_endpoint(self, client):
        """Test health check endpoint"""
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "timestamp" in data


class TestScanEndpoints:
    """Test photo scanning endpoints"""
    
    @patch('main.ImmichService')
    def test_scan_success(self, mock_immich_service, client, sample_immich_asset):
        """Test successful photo scan"""
        # Mock ImmichService
        mock_service_instance = mock_immich_service.return_value
        mock_service_instance.get_all_assets = AsyncMock(return_value=[sample_immich_asset])
        mock_service_instance.filter_assets_by_size = Mock(return_value=([sample_immich_asset], 0))
        
        response = client.post("/scan")
        assert response.status_code == 200
        
        data = response.json()
        assert data["total_found"] == 1
        assert len(data["new_photos"]) == 1
        assert data["already_processed"] == 0
        assert data["filtered_by_size"] == 0
        assert data["new_photos"][0]["id"] == sample_immich_asset["id"]
    
    @patch('main.ImmichService')  
    def test_scan_with_existing_photos(self, mock_immich_service, client, sample_immich_asset, sample_processed_photo):
        """Test scan with existing processed photos"""
        # Use same asset ID as existing processed photo
        sample_immich_asset["id"] = sample_processed_photo.immich_asset_id
        
        mock_service_instance = mock_immich_service.return_value
        mock_service_instance.get_all_assets = AsyncMock(return_value=[sample_immich_asset])
        mock_service_instance.filter_assets_by_size = Mock(return_value=([sample_immich_asset], 0))
        
        response = client.post("/scan")
        assert response.status_code == 200
        
        data = response.json()
        assert data["total_found"] == 1
        assert len(data["new_photos"]) == 0  # Should be filtered out
        assert data["already_processed"] == 1
    
    @patch('main.ImmichService')
    def test_scan_error(self, mock_immich_service, client):
        """Test scan with service error"""
        mock_service_instance = mock_immich_service.return_value
        mock_service_instance.get_all_assets = AsyncMock(side_effect=Exception("Immich connection failed"))
        
        response = client.post("/scan")
        assert response.status_code == 500
        assert "Error scanning for photos" in response.json()["detail"]


class TestUploadEndpoints:
    """Test photo upload endpoints"""
    
    @patch('main.GooglePhotosService')
    @patch('main.ImmichService')
    def test_upload_success(self, mock_immich_service, mock_google_service, client, sample_immich_asset):
        """Test successful photo upload"""
        # Mock services
        mock_google_instance = mock_google_service.return_value
        mock_google_instance.is_authenticated.return_value = True
        mock_google_instance.upload_media = AsyncMock(return_value={
            'success': True,
            'id': 'google-123', 
            'url': 'https://photos.google.com/123'
        })
        
        mock_immich_instance = mock_immich_service.return_value
        mock_immich_instance.get_asset_by_id = AsyncMock(return_value=sample_immich_asset)
        mock_immich_instance.download_asset = AsyncMock(return_value=b"fake image data")
        
        response = client.post("/upload", json={"asset_ids": ["test-asset-123"]})
        assert response.status_code == 200
        
        data = response.json()
        assert len(data["success"]) == 1
        assert data["success"][0] == "test-asset-123"
        assert len(data["failed"]) == 0
    
    @patch('main.GooglePhotosService')
    def test_upload_not_authenticated(self, mock_google_service, client):
        """Test upload when not authenticated"""
        mock_google_instance = mock_google_service.return_value
        mock_google_instance.is_authenticated.return_value = False
        
        response = client.post("/upload", json={"asset_ids": ["test-asset-123"]})
        assert response.status_code == 401
        assert "Not authenticated with Google Photos" in response.json()["detail"]
    
    @patch('main.GooglePhotosService')
    @patch('main.ImmichService')
    def test_upload_asset_not_found(self, mock_immich_service, mock_google_service, client):
        """Test upload when asset not found in Immich"""
        mock_google_instance = mock_google_service.return_value
        mock_google_instance.is_authenticated.return_value = True
        
        mock_immich_instance = mock_immich_service.return_value
        mock_immich_instance.get_asset_by_id = AsyncMock(return_value=None)
        
        response = client.post("/upload", json={"asset_ids": ["nonexistent-asset"]})
        assert response.status_code == 200
        
        data = response.json()
        assert len(data["success"]) == 0
        assert len(data["failed"]) == 1
        assert data["failed"][0]["asset_id"] == "nonexistent-asset"
        assert "not found" in data["failed"][0]["error"]
    
    @patch('main.GooglePhotosService')
    @patch('main.ImmichService')
    def test_upload_google_photos_error(self, mock_immich_service, mock_google_service, client, sample_immich_asset):
        """Test upload with Google Photos API error"""
        mock_google_instance = mock_google_service.return_value
        mock_google_instance.is_authenticated.return_value = True
        mock_google_instance.upload_media = AsyncMock(return_value={
            'success': False,
            'error': 'Quota exceeded'
        })
        
        mock_immich_instance = mock_immich_service.return_value
        mock_immich_instance.get_asset_by_id = AsyncMock(return_value=sample_immich_asset)
        mock_immich_instance.download_asset = AsyncMock(return_value=b"fake image data")
        
        response = client.post("/upload", json={"asset_ids": ["test-asset-123"]})
        assert response.status_code == 200
        
        data = response.json()
        assert len(data["success"]) == 0
        assert len(data["failed"]) == 1
        assert data["failed"][0]["error"] == "Quota exceeded"


class TestMarkProcessedEndpoints:
    """Test mark as processed endpoints"""
    
    @patch('main.ImmichService')
    def test_mark_processed_success(self, mock_immich_service, client, sample_immich_asset):
        """Test successfully marking photos as processed"""
        mock_immich_instance = mock_immich_service.return_value  
        mock_immich_instance.get_asset_by_id = AsyncMock(return_value=sample_immich_asset)
        
        response = client.post("/mark-processed", json={"asset_ids": ["test-asset-123"]})
        assert response.status_code == 200
        
        data = response.json()
        assert "Marked 1 photos as processed" in data["message"]
    
    @patch('main.ImmichService')
    def test_mark_processed_existing_photo(self, mock_immich_service, client, sample_processed_photo):
        """Test marking already processed photo"""
        sample_asset = Mock()
        sample_asset.id = sample_processed_photo.immich_asset_id
        sample_asset.originalFileName = sample_processed_photo.immich_filename
        sample_asset.originalPath = sample_processed_photo.immich_filepath
        sample_asset.fileSize = sample_processed_photo.file_size_bytes
        sample_asset.type = "IMAGE"
        
        mock_immich_instance = mock_immich_service.return_value
        mock_immich_instance.get_asset_by_id = AsyncMock(return_value=sample_asset)
        
        response = client.post("/mark-processed", json={"asset_ids": [sample_processed_photo.immich_asset_id]})
        assert response.status_code == 200
        
        data = response.json()
        assert "Marked 0 photos as processed" in data["message"]  # Should skip existing
    
    @patch('main.ImmichService')
    def test_mark_processed_asset_not_found(self, mock_immich_service, client):
        """Test marking non-existent asset as processed"""
        mock_immich_instance = mock_immich_service.return_value
        mock_immich_instance.get_asset_by_id = AsyncMock(return_value=None)
        
        response = client.post("/mark-processed", json={"asset_ids": ["nonexistent"]})
        assert response.status_code == 200
        
        data = response.json()
        assert "Marked 0 photos as processed" in data["message"]


class TestStatsEndpoints:
    """Test statistics endpoints"""
    
    def test_get_stats(self, client, sample_processed_photo):
        """Test getting processing statistics"""
        response = client.get("/stats")
        assert response.status_code == 200
        
        data = response.json()
        assert "total_processed" in data
        assert "uploaded_to_google" in data
        assert "marked_only" in data
        assert "pending" in data
        assert data["total_processed"] >= 1  # At least our sample photo
    
    def test_get_processed_photos(self, client, sample_processed_photo):  
        """Test getting processed photos list"""
        response = client.get("/processed-photos")
        assert response.status_code == 200
        
        data = response.json()
        assert isinstance(data, list)
        assert len(data) >= 1
        
        # Check first item structure
        photo = data[0]
        assert "immich_asset_id" in photo
        assert "immich_filename" in photo
        assert "is_uploaded_to_google" in photo
    
    def test_get_processed_photos_pagination(self, client):
        """Test processed photos pagination"""
        response = client.get("/processed-photos?limit=5&offset=0")
        assert response.status_code == 200
        
        data = response.json()
        assert isinstance(data, list) 
        assert len(data) <= 5


class TestGoogleAuthEndpoints:
    """Test Google Photos authentication endpoints"""
    
    @patch('main.GooglePhotosService')
    def test_get_auth_url(self, mock_google_service, client):
        """Test getting Google OAuth URL"""
        mock_google_instance = mock_google_service.return_value
        mock_google_instance.get_auth_url.return_value = "https://accounts.google.com/oauth/authorize?..."
        
        response = client.get("/auth/google")
        assert response.status_code == 200
        
        data = response.json()
        assert "auth_url" in data
        assert "accounts.google.com" in data["auth_url"]
    
    @patch('main.GooglePhotosService')
    def test_auth_callback_success(self, mock_google_service, client):
        """Test successful OAuth callback"""
        mock_google_instance = mock_google_service.return_value
        mock_google_instance.handle_oauth_callback = AsyncMock(return_value=True)
        
        response = client.post("/auth/google/callback", json={"code": "auth-code-123"})
        assert response.status_code == 200
        
        data = response.json()
        assert data["message"] == "Authentication successful"
    
    @patch('main.GooglePhotosService')
    def test_auth_callback_failure(self, mock_google_service, client):
        """Test failed OAuth callback"""
        mock_google_instance = mock_google_service.return_value
        mock_google_instance.handle_oauth_callback = AsyncMock(return_value=False)
        
        response = client.post("/auth/google/callback", json={"code": "invalid-code"})
        assert response.status_code == 400
        assert "Authentication failed" in response.json()["detail"]
    
    @patch('main.GooglePhotosService')
    def test_auth_status_authenticated(self, mock_google_service, client):
        """Test auth status when authenticated"""
        mock_google_instance = mock_google_service.return_value
        mock_google_instance.is_authenticated.return_value = True
        
        response = client.get("/auth/google/status")
        assert response.status_code == 200
        
        data = response.json()
        assert data["authenticated"] is True
    
    @patch('main.GooglePhotosService')
    def test_auth_status_not_authenticated(self, mock_google_service, client):
        """Test auth status when not authenticated"""
        mock_google_instance = mock_google_service.return_value
        mock_google_instance.is_authenticated.return_value = False
        
        response = client.get("/auth/google/status")
        assert response.status_code == 200
        
        data = response.json()
        assert data["authenticated"] is False
    
    @patch('main.GooglePhotosService')
    def test_revoke_auth_success(self, mock_google_service, client):
        """Test successful authentication revocation"""
        mock_google_instance = mock_google_service.return_value
        mock_google_instance.revoke_authentication.return_value = True
        
        response = client.delete("/auth/google")
        assert response.status_code == 200
        
        data = response.json()
        assert data["message"] == "Authentication revoked"
    
    @patch('main.GooglePhotosService')
    def test_revoke_auth_failure(self, mock_google_service, client):
        """Test failed authentication revocation"""
        mock_google_instance = mock_google_service.return_value
        mock_google_instance.revoke_authentication.return_value = False
        
        response = client.delete("/auth/google")
        assert response.status_code == 500
        assert "Failed to revoke authentication" in response.json()["detail"]


class TestJobManagementEndpoints:
    """Test job management endpoints"""
    
    def test_get_job_status_no_scheduler(self, client):
        """Test job status when scheduler not available"""
        # Test without scheduler service initialized
        response = client.get("/jobs/status")
        # This might return 503 or work depending on initialization
        assert response.status_code in [200, 503]
    
    def test_pause_job_no_scheduler(self, client):
        """Test pausing job when scheduler not available"""
        response = client.post("/jobs/test-job/pause")
        assert response.status_code == 503
        assert "Scheduler service not available" in response.json()["detail"]
    
    def test_resume_job_no_scheduler(self, client):
        """Test resuming job when scheduler not available"""
        response = client.post("/jobs/test-job/resume")
        assert response.status_code == 503
        assert "Scheduler service not available" in response.json()["detail"]
    
    def test_manual_scan_no_scheduler(self, client):
        """Test manual scan when scheduler not available"""
        response = client.post("/jobs/run-scan")
        assert response.status_code == 503
        assert "Scheduler service not available" in response.json()["detail"]
    
    def test_manual_upload_no_scheduler(self, client):
        """Test manual upload when scheduler not available"""
        response = client.post("/jobs/run-upload")
        assert response.status_code == 503
        assert "Scheduler service not available" in response.json()["detail"]


class TestLogsEndpoints:
    """Test logs endpoints"""
    
    def test_get_logs_no_file(self, client):
        """Test getting logs when log file doesn't exist"""
        with patch('os.path.exists', return_value=False):
            response = client.get("/logs")
            assert response.status_code == 200
            
            data = response.json()
            assert data["logs"] == []
            assert "Log file not found" in data["message"]
    
    def test_get_logs_success(self, client, temp_log_file):
        """Test successful log retrieval"""
        # Write test logs
        with open(temp_log_file, 'w') as f:
            f.write("2023-01-01 10:00:00 | INFO | Test log line 1\n")
            f.write("2023-01-01 10:01:00 | ERROR | Test log line 2\n")
            f.write("2023-01-01 10:02:00 | DEBUG | Test log line 3\n")
        
        with patch.dict('os.environ', {'LOG_FILE_PATH': temp_log_file}):
            response = client.get("/logs?lines=2")
            assert response.status_code == 200
            
            data = response.json()
            assert len(data["logs"]) == 2  # Should return last 2 lines
            assert data["total_lines"] == 3
            assert data["returned_lines"] == 2
            assert "Test log line 2" in data["logs"][-2]
            assert "Test log line 3" in data["logs"][-1]
    
    def test_get_logs_error(self, client):
        """Test log retrieval with file read error"""
        with patch('builtins.open', side_effect=PermissionError("Access denied")):
            response = client.get("/logs")
            assert response.status_code == 500
            assert "Error reading logs" in response.json()["detail"]


class TestRequestValidation:
    """Test request validation"""
    
    def test_upload_invalid_request(self, client):
        """Test upload with invalid request body"""
        response = client.post("/upload", json={"invalid_field": "value"})
        assert response.status_code == 422  # Validation error
    
    def test_mark_processed_invalid_request(self, client):
        """Test mark processed with invalid request body"""
        response = client.post("/mark-processed", json={"wrong_field": []})
        assert response.status_code == 422  # Validation error
    
    def test_auth_callback_invalid_request(self, client):
        """Test auth callback with invalid request body"""
        response = client.post("/auth/google/callback", json={"invalid": "data"})
        assert response.status_code == 422  # Validation error
    
    def test_upload_empty_asset_ids(self, client):
        """Test upload with empty asset IDs"""
        response = client.post("/upload", json={"asset_ids": []})
        assert response.status_code == 200  # Should succeed but do nothing
        
        data = response.json()
        assert len(data["success"]) == 0
        assert len(data["failed"]) == 0 