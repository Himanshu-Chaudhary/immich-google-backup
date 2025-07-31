import pytest
from unittest.mock import Mock, patch, AsyncMock
from datetime import datetime, timedelta
from services.google_photos_service import GooglePhotosService
from models import GooglePhotosAuth


class TestGooglePhotosService:
    """Test GooglePhotosService functionality"""
    
    def test_init_service(self, db_session):
        """Test GooglePhotosService initialization"""
        with patch.dict('os.environ', {
            'GOOGLE_PHOTOS_CLIENT_ID': 'test-client-id',
            'GOOGLE_PHOTOS_CLIENT_SECRET': 'test-client-secret'
        }):
            service = GooglePhotosService(db_session)
            assert service.client_id == 'test-client-id'
            assert service.client_secret == 'test-client-secret'
            assert service.redirect_uri == 'http://localhost:8000/auth/google/callback'
            assert 'https://www.googleapis.com/auth/photoslibrary' in service.scopes
    
    def test_init_service_missing_env(self, db_session):
        """Test GooglePhotosService initialization with missing credentials"""
        with patch.dict('os.environ', {}, clear=True):
            with pytest.raises(ValueError, match="GOOGLE_PHOTOS_CLIENT_ID and GOOGLE_PHOTOS_CLIENT_SECRET must be set"):
                GooglePhotosService(db_session)
    
    def test_get_auth_url(self, db_session):
        """Test OAuth authorization URL generation"""
        with patch.dict('os.environ', {
            'GOOGLE_PHOTOS_CLIENT_ID': 'test-client-id',
            'GOOGLE_PHOTOS_CLIENT_SECRET': 'test-client-secret'
        }):
            service = GooglePhotosService(db_session)
            auth_url = service.get_auth_url()
            
            assert 'accounts.google.com/o/oauth2/auth' in auth_url
            assert 'test-client-id' in auth_url
            assert 'photoslibrary' in auth_url
    
    @pytest.mark.asyncio
    async def test_handle_oauth_callback_success(self, db_session):
        """Test successful OAuth callback handling"""
        mock_credentials = Mock()
        mock_credentials.token = 'access-token-123'
        mock_credentials.refresh_token = 'refresh-token-456'
        mock_credentials.expiry = datetime.utcnow() + timedelta(hours=1)
        
        mock_flow = Mock()
        mock_flow.fetch_token.return_value = None
        mock_flow.credentials = mock_credentials
        
        with patch.dict('os.environ', {
            'GOOGLE_PHOTOS_CLIENT_ID': 'test-client-id',
            'GOOGLE_PHOTOS_CLIENT_SECRET': 'test-client-secret'
        }), patch('services.google_photos_service.Flow.from_client_config', return_value=mock_flow):
            service = GooglePhotosService(db_session)
            success = await service.handle_oauth_callback('auth-code-123')
            
            assert success is True
            
            # Check database record was created
            auth_record = db_session.query(GooglePhotosAuth).first()
            assert auth_record is not None
            assert auth_record.access_token == 'access-token-123'
            assert auth_record.refresh_token == 'refresh-token-456'
    
    @pytest.mark.asyncio
    async def test_handle_oauth_callback_update_existing(self, db_session, sample_google_auth):
        """Test OAuth callback updating existing auth record"""
        mock_credentials = Mock()
        mock_credentials.token = 'new-access-token'
        mock_credentials.refresh_token = 'new-refresh-token'
        mock_credentials.expiry = datetime.utcnow() + timedelta(hours=2)
        
        mock_flow = Mock()
        mock_flow.fetch_token.return_value = None
        mock_flow.credentials = mock_credentials
        
        with patch.dict('os.environ', {
            'GOOGLE_PHOTOS_CLIENT_ID': 'test-client-id',
            'GOOGLE_PHOTOS_CLIENT_SECRET': 'test-client-secret'
        }), patch('services.google_photos_service.Flow.from_client_config', return_value=mock_flow):
            service = GooglePhotosService(db_session)
            success = await service.handle_oauth_callback('new-auth-code')
            
            assert success is True
            
            # Check existing record was updated
            auth_record = db_session.query(GooglePhotosAuth).first()
            assert auth_record.access_token == 'new-access-token'
            assert auth_record.refresh_token == 'new-refresh-token'
    
    @pytest.mark.asyncio
    async def test_handle_oauth_callback_error(self, db_session):
        """Test OAuth callback with error"""
        mock_flow = Mock()
        mock_flow.fetch_token.side_effect = Exception("OAuth error")
        
        with patch.dict('os.environ', {
            'GOOGLE_PHOTOS_CLIENT_ID': 'test-client-id',
            'GOOGLE_PHOTOS_CLIENT_SECRET': 'test-client-secret'
        }), patch('services.google_photos_service.Flow.from_client_config', return_value=mock_flow):
            service = GooglePhotosService(db_session)
            success = await service.handle_oauth_callback('invalid-code')
            
            assert success is False
    
    def test_get_valid_credentials_success(self, db_session, sample_google_auth):
        """Test getting valid credentials"""
        with patch.dict('os.environ', {
            'GOOGLE_PHOTOS_CLIENT_ID': 'test-client-id',
            'GOOGLE_PHOTOS_CLIENT_SECRET': 'test-client-secret'
        }):
            service = GooglePhotosService(db_session)
            credentials = service._get_valid_credentials()
            
            assert credentials is not None
            assert credentials.token == sample_google_auth.access_token
    
    def test_get_valid_credentials_no_auth(self, db_session):
        """Test getting credentials when no auth exists"""
        with patch.dict('os.environ', {
            'GOOGLE_PHOTOS_CLIENT_ID': 'test-client-id',
            'GOOGLE_PHOTOS_CLIENT_SECRET': 'test-client-secret'
        }):
            service = GooglePhotosService(db_session)
            credentials = service._get_valid_credentials()
            
            assert credentials is None
    
    def test_get_valid_credentials_expired_token(self, db_session):
        """Test getting credentials with expired token"""
        # Create expired auth record
        expired_auth = GooglePhotosAuth(
            access_token="expired-token",
            refresh_token="refresh-token",
            token_expires_at=datetime.utcnow() - timedelta(hours=1)  # Expired
        )
        db_session.add(expired_auth)
        db_session.commit()
        
        mock_credentials = Mock()
        mock_credentials.token = "new-token"
        mock_credentials.refresh.return_value = None
        
        with patch.dict('os.environ', {
            'GOOGLE_PHOTOS_CLIENT_ID': 'test-client-id',
            'GOOGLE_PHOTOS_CLIENT_SECRET': 'test-client-secret'
        }), patch('google.oauth2.credentials.Credentials', return_value=mock_credentials):
            service = GooglePhotosService(db_session)
            credentials = service._get_valid_credentials()
            
            # Should attempt to refresh
            mock_credentials.refresh.assert_called_once()
    
    def test_is_authenticated_true(self, db_session, sample_google_auth):
        """Test authentication check when authenticated"""
        with patch.dict('os.environ', {
            'GOOGLE_PHOTOS_CLIENT_ID': 'test-client-id',
            'GOOGLE_PHOTOS_CLIENT_SECRET': 'test-client-secret'
        }):
            service = GooglePhotosService(db_session)
            assert service.is_authenticated() is True
    
    def test_is_authenticated_false(self, db_session):
        """Test authentication check when not authenticated"""
        with patch.dict('os.environ', {
            'GOOGLE_PHOTOS_CLIENT_ID': 'test-client-id',
            'GOOGLE_PHOTOS_CLIENT_SECRET': 'test-client-secret'
        }):
            service = GooglePhotosService(db_session)
            assert service.is_authenticated() is False
    
    @pytest.mark.asyncio
    async def test_upload_media_success(self, db_session, sample_google_auth):
        """Test successful media upload"""
        test_data = b"fake image data"
        filename = "test.jpg"
        mime_type = "image/jpeg"
        
        # Mock upload response
        mock_upload_response = Mock()
        mock_upload_response.text = "upload-token-123"
        mock_upload_response.raise_for_status.return_value = None
        
        # Mock Google API service
        mock_service = Mock()
        mock_media_items = Mock()
        mock_service.mediaItems.return_value = mock_media_items
        mock_batch_create = Mock()
        mock_media_items.batchCreate.return_value = mock_batch_create
        mock_batch_create.execute.return_value = {
            'newMediaItemResults': [{
                'mediaItem': {
                    'id': 'google-media-123',
                    'productUrl': 'https://photos.google.com/photo/123'
                }
            }]
        }
        
        # Mock httpx client for upload
        mock_client = AsyncMock()
        mock_client.__aenter__.return_value.post.return_value = mock_upload_response
        
        with patch.dict('os.environ', {
            'GOOGLE_PHOTOS_CLIENT_ID': 'test-client-id',
            'GOOGLE_PHOTOS_CLIENT_SECRET': 'test-client-secret'
        }), patch('googleapiclient.discovery.build', return_value=mock_service), \
           patch('httpx.AsyncClient', return_value=mock_client):
            
            service = GooglePhotosService(db_session)
            result = await service.upload_media(test_data, filename, mime_type)
            
            assert result['success'] is True
            assert result['id'] == 'google-media-123'
            assert result['url'] == 'https://photos.google.com/photo/123'
    
    @pytest.mark.asyncio
    async def test_upload_media_not_authenticated(self, db_session):
        """Test media upload when not authenticated"""
        with patch.dict('os.environ', {
            'GOOGLE_PHOTOS_CLIENT_ID': 'test-client-id',
            'GOOGLE_PHOTOS_CLIENT_SECRET': 'test-client-secret'
        }):
            service = GooglePhotosService(db_session)
            
            with pytest.raises(Exception, match="Not authenticated with Google Photos"):
                await service.upload_media(b"data", "test.jpg", "image/jpeg")
    
    @pytest.mark.asyncio
    async def test_upload_media_upload_error(self, db_session, sample_google_auth):
        """Test media upload with upload error"""
        mock_client = AsyncMock()
        mock_client.__aenter__.return_value.post.side_effect = Exception("Upload failed")
        
        with patch.dict('os.environ', {
            'GOOGLE_PHOTOS_CLIENT_ID': 'test-client-id',
            'GOOGLE_PHOTOS_CLIENT_SECRET': 'test-client-secret'
        }), patch('httpx.AsyncClient', return_value=mock_client):
            
            service = GooglePhotosService(db_session)
            result = await service.upload_media(b"data", "test.jpg", "image/jpeg")
            
            assert result['success'] is False
            assert 'Upload failed' in result['error']
    
    @pytest.mark.asyncio
    async def test_upload_media_api_error(self, db_session, sample_google_auth):
        """Test media upload with API error response"""
        # Mock successful upload but API error
        mock_upload_response = Mock()
        mock_upload_response.text = "upload-token-123"
        mock_upload_response.raise_for_status.return_value = None
        
        mock_service = Mock()
        mock_media_items = Mock()
        mock_service.mediaItems.return_value = mock_media_items
        mock_batch_create = Mock()
        mock_media_items.batchCreate.return_value = mock_batch_create
        mock_batch_create.execute.return_value = {
            'newMediaItemResults': [{
                'status': {
                    'message': 'Invalid file format'
                }
            }]
        }
        
        mock_client = AsyncMock()
        mock_client.__aenter__.return_value.post.return_value = mock_upload_response
        
        with patch.dict('os.environ', {
            'GOOGLE_PHOTOS_CLIENT_ID': 'test-client-id',
            'GOOGLE_PHOTOS_CLIENT_SECRET': 'test-client-secret'
        }), patch('googleapiclient.discovery.build', return_value=mock_service), \
           patch('httpx.AsyncClient', return_value=mock_client):
            
            service = GooglePhotosService(db_session)
            result = await service.upload_media(b"data", "test.jpg", "image/jpeg")
            
            assert result['success'] is False
            assert result['error'] == 'Invalid file format'
    
    def test_revoke_authentication_success(self, db_session, sample_google_auth):
        """Test successful authentication revocation"""
        with patch.dict('os.environ', {
            'GOOGLE_PHOTOS_CLIENT_ID': 'test-client-id',
            'GOOGLE_PHOTOS_CLIENT_SECRET': 'test-client-secret'
        }):
            service = GooglePhotosService(db_session)
            success = service.revoke_authentication()
            
            assert success is True
            
            # Check record was deleted
            auth_record = db_session.query(GooglePhotosAuth).first()
            assert auth_record is None
    
    def test_revoke_authentication_no_auth(self, db_session):
        """Test authentication revocation when no auth exists"""
        with patch.dict('os.environ', {
            'GOOGLE_PHOTOS_CLIENT_ID': 'test-client-id',
            'GOOGLE_PHOTOS_CLIENT_SECRET': 'test-client-secret'
        }):
            service = GooglePhotosService(db_session)
            success = service.revoke_authentication()
            
            assert success is True  # Should succeed even if no auth exists 