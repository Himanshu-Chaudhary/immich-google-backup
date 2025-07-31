import pytest
from unittest.mock import Mock, patch, AsyncMock
import httpx
from services.immich_service import ImmichService
from schemas import ImmichAsset


class TestImmichService:
    """Test ImmichService functionality"""
    
    def test_init_service(self):
        """Test ImmichService initialization"""
        with patch.dict('os.environ', {
            'IMMICH_API_URL': 'http://test:2283/api',
            'IMMICH_API_KEY': 'test-key'
        }):
            service = ImmichService()
            assert service.api_url == 'http://test:2283/api'
            assert service.api_key == 'test-key'
            assert service.max_photo_size == 10 * 1024 * 1024  # 10MB
            assert service.max_video_size == 25 * 1024 * 1024  # 25MB
    
    def test_init_service_missing_env(self):
        """Test ImmichService initialization with missing environment variables"""
        with patch.dict('os.environ', {}, clear=True):
            with pytest.raises(ValueError, match="IMMICH_API_URL and IMMICH_API_KEY must be set"):
                ImmichService()
    
    def test_get_headers(self):
        """Test header generation"""
        with patch.dict('os.environ', {
            'IMMICH_API_URL': 'http://test:2283/api',
            'IMMICH_API_KEY': 'test-key'
        }):
            service = ImmichService()
            headers = service._get_headers()
            
            assert headers['X-API-Key'] == 'test-key'
            assert headers['Content-Type'] == 'application/json'
    
    @pytest.mark.asyncio
    async def test_get_all_assets_success(self, sample_immich_asset):
        """Test successful asset retrieval"""
        mock_response = Mock()
        mock_response.json.return_value = [sample_immich_asset]
        mock_response.raise_for_status.return_value = None
        
        mock_client = AsyncMock()
        mock_client.__aenter__.return_value.get.return_value = mock_response
        
        with patch.dict('os.environ', {
            'IMMICH_API_URL': 'http://test:2283/api',
            'IMMICH_API_KEY': 'test-key'
        }), patch('httpx.AsyncClient', return_value=mock_client):
            service = ImmichService()
            assets = await service.get_all_assets()
            
            assert len(assets) == 1
            assert assets[0].id == sample_immich_asset['id']
            assert assets[0].originalFileName == sample_immich_asset['originalFileName']
            assert assets[0].fileSize == sample_immich_asset['fileSize']
    
    @pytest.mark.asyncio
    async def test_get_all_assets_http_error(self):
        """Test asset retrieval with HTTP error"""
        mock_client = AsyncMock()
        mock_client.__aenter__.return_value.get.side_effect = httpx.HTTPError("Connection failed")
        
        with patch.dict('os.environ', {
            'IMMICH_API_URL': 'http://test:2283/api',
            'IMMICH_API_KEY': 'test-key'
        }), patch('httpx.AsyncClient', return_value=mock_client):
            service = ImmichService()
            
            with pytest.raises(Exception, match="Error fetching assets from Immich"):
                await service.get_all_assets()
    
    @pytest.mark.asyncio
    async def test_get_asset_by_id_success(self, sample_immich_asset):
        """Test successful single asset retrieval"""
        mock_response = Mock()
        mock_response.json.return_value = sample_immich_asset
        mock_response.raise_for_status.return_value = None
        
        mock_client = AsyncMock()
        mock_client.__aenter__.return_value.get.return_value = mock_response
        
        with patch.dict('os.environ', {
            'IMMICH_API_URL': 'http://test:2283/api',
            'IMMICH_API_KEY': 'test-key'
        }), patch('httpx.AsyncClient', return_value=mock_client):
            service = ImmichService()
            asset = await service.get_asset_by_id("test-asset-123")
            
            assert asset.id == sample_immich_asset['id']
            assert asset.originalFileName == sample_immich_asset['originalFileName']
    
    @pytest.mark.asyncio
    async def test_get_asset_by_id_not_found(self):
        """Test asset retrieval when asset not found"""
        mock_response = Mock()
        mock_response.status_code = 404
        
        mock_client = AsyncMock()
        mock_client.__aenter__.return_value.get.side_effect = httpx.HTTPError("Not found", response=mock_response)
        
        with patch.dict('os.environ', {
            'IMMICH_API_URL': 'http://test:2283/api',
            'IMMICH_API_KEY': 'test-key'
        }), patch('httpx.AsyncClient', return_value=mock_client):
            service = ImmichService()
            asset = await service.get_asset_by_id("nonexistent-asset")
            
            assert asset is None
    
    @pytest.mark.asyncio
    async def test_download_asset_success(self):
        """Test successful asset download"""
        test_data = b"fake image data"
        mock_response = Mock()
        mock_response.content = test_data
        mock_response.raise_for_status.return_value = None
        
        mock_client = AsyncMock()
        mock_client.__aenter__.return_value.get.return_value = mock_response
        
        with patch.dict('os.environ', {
            'IMMICH_API_URL': 'http://test:2283/api',
            'IMMICH_API_KEY': 'test-key'
        }), patch('httpx.AsyncClient', return_value=mock_client):
            service = ImmichService()
            data = await service.download_asset("test-asset-123")
            
            assert data == test_data
    
    @pytest.mark.asyncio
    async def test_download_asset_error(self):
        """Test asset download with error"""
        mock_client = AsyncMock()
        mock_client.__aenter__.return_value.get.side_effect = httpx.HTTPError("Download failed")
        
        with patch.dict('os.environ', {
            'IMMICH_API_URL': 'http://test:2283/api',
            'IMMICH_API_KEY': 'test-key'
        }), patch('httpx.AsyncClient', return_value=mock_client):
            service = ImmichService()
            
            with pytest.raises(Exception, match="Error downloading asset"):
                await service.download_asset("test-asset-123")
    
    def test_filter_assets_by_size(self):
        """Test asset filtering by size limits"""
        with patch.dict('os.environ', {
            'IMMICH_API_URL': 'http://test:2283/api',
            'IMMICH_API_KEY': 'test-key',
            'MAX_PHOTO_SIZE_MB': '5',
            'MAX_VIDEO_SIZE_MB': '10'
        }):
            service = ImmichService()
            
            # Create test assets
            assets = [
                ImmichAsset(
                    id="small-photo",
                    originalFileName="small.jpg",
                    originalPath="/small.jpg",
                    type="IMAGE",
                    fileCreatedAt="2023-01-01T00:00:00Z",
                    fileModifiedAt="2023-01-01T00:00:00Z",
                    fileSize=3 * 1024 * 1024  # 3MB - should pass
                ),
                ImmichAsset(
                    id="large-photo",
                    originalFileName="large.jpg",
                    originalPath="/large.jpg",
                    type="IMAGE",
                    fileCreatedAt="2023-01-01T00:00:00Z",
                    fileModifiedAt="2023-01-01T00:00:00Z",
                    fileSize=8 * 1024 * 1024  # 8MB - should be filtered
                ),
                ImmichAsset(
                    id="small-video",
                    originalFileName="small.mp4",
                    originalPath="/small.mp4",
                    type="VIDEO",
                    fileCreatedAt="2023-01-01T00:00:00Z",
                    fileModifiedAt="2023-01-01T00:00:00Z",
                    fileSize=7 * 1024 * 1024  # 7MB - should pass
                ),
                ImmichAsset(
                    id="large-video",
                    originalFileName="large.mp4",
                    originalPath="/large.mp4",
                    type="VIDEO",
                    fileCreatedAt="2023-01-01T00:00:00Z",
                    fileModifiedAt="2023-01-01T00:00:00Z",
                    fileSize=15 * 1024 * 1024  # 15MB - should be filtered
                )
            ]
            
            filtered_assets, filtered_count = service.filter_assets_by_size(assets)
            
            assert len(filtered_assets) == 2
            assert filtered_count == 2
            assert filtered_assets[0].id == "small-photo"
            assert filtered_assets[1].id == "small-video"
    
    def test_filter_assets_edge_cases(self):
        """Test edge cases in asset filtering"""
        with patch.dict('os.environ', {
            'IMMICH_API_URL': 'http://test:2283/api',
            'IMMICH_API_KEY': 'test-key',
            'MAX_PHOTO_SIZE_MB': '10',
            'MAX_VIDEO_SIZE_MB': '25'
        }):
            service = ImmichService()
            
            # Empty list
            filtered_assets, filtered_count = service.filter_assets_by_size([])
            assert len(filtered_assets) == 0
            assert filtered_count == 0
            
            # Asset exactly at limit
            assets = [
                ImmichAsset(
                    id="exact-limit",
                    originalFileName="exact.jpg",
                    originalPath="/exact.jpg",
                    type="IMAGE",
                    fileCreatedAt="2023-01-01T00:00:00Z",
                    fileModifiedAt="2023-01-01T00:00:00Z",
                    fileSize=10 * 1024 * 1024  # Exactly 10MB
                )
            ]
            
            filtered_assets, filtered_count = service.filter_assets_by_size(assets)
            assert len(filtered_assets) == 1  # Should include asset at exact limit
            assert filtered_count == 0 