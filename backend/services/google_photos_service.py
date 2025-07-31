import os
import json
from datetime import datetime, timedelta
from typing import Optional, List
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseUpload
from io import BytesIO
from sqlalchemy.orm import Session
from models import GooglePhotosAuth

class GooglePhotosService:
    def __init__(self, db: Session):
        self.db = db
        self.client_id = os.getenv("GOOGLE_PHOTOS_CLIENT_ID")
        self.client_secret = os.getenv("GOOGLE_PHOTOS_CLIENT_SECRET")
        self.redirect_uri = "http://localhost:8000/auth/google/callback"
        self.scopes = ["https://www.googleapis.com/auth/photoslibrary"]
        
        if not self.client_id or not self.client_secret:
            raise ValueError("GOOGLE_PHOTOS_CLIENT_ID and GOOGLE_PHOTOS_CLIENT_SECRET must be set")
    
    def get_auth_url(self) -> str:
        """Generate Google OAuth authorization URL"""
        flow = Flow.from_client_config(
            {
                "web": {
                    "client_id": self.client_id,
                    "client_secret": self.client_secret,
                    "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                    "token_uri": "https://oauth2.googleapis.com/token"
                }
            },
            scopes=self.scopes
        )
        flow.redirect_uri = self.redirect_uri
        
        authorization_url, _ = flow.authorization_url(
            access_type='offline',
            include_granted_scopes='true'
        )
        
        return authorization_url
    
    async def handle_oauth_callback(self, code: str) -> bool:
        """Handle OAuth callback and store tokens"""
        try:
            flow = Flow.from_client_config(
                {
                    "web": {
                        "client_id": self.client_id,
                        "client_secret": self.client_secret,
                        "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                        "token_uri": "https://oauth2.googleapis.com/token"
                    }
                },
                scopes=self.scopes
            )
            flow.redirect_uri = self.redirect_uri
            
            # Exchange code for tokens
            flow.fetch_token(code=code)
            credentials = flow.credentials
            
            # Store tokens in database
            auth_record = self.db.query(GooglePhotosAuth).first()
            
            expires_at = datetime.utcnow() + timedelta(seconds=credentials.expiry.timestamp() - datetime.utcnow().timestamp())
            
            if auth_record:
                auth_record.access_token = credentials.token
                auth_record.refresh_token = credentials.refresh_token
                auth_record.token_expires_at = expires_at
                auth_record.updated_at = datetime.utcnow()
            else:
                auth_record = GooglePhotosAuth(
                    access_token=credentials.token,
                    refresh_token=credentials.refresh_token,
                    token_expires_at=expires_at
                )
                self.db.add(auth_record)
            
            self.db.commit()
            return True
            
        except Exception as e:
            print(f"Error handling OAuth callback: {e}")
            return False
    
    def _get_valid_credentials(self) -> Optional[Credentials]:
        """Get valid credentials, refreshing if necessary"""
        auth_record = self.db.query(GooglePhotosAuth).first()
        
        if not auth_record:
            return None
        
        credentials = Credentials(
            token=auth_record.access_token,
            refresh_token=auth_record.refresh_token,
            token_uri="https://oauth2.googleapis.com/token",
            client_id=self.client_id,
            client_secret=self.client_secret,
            scopes=self.scopes
        )
        
        # Check if token needs refresh
        if datetime.utcnow() >= auth_record.token_expires_at:
            try:
                credentials.refresh(Request())
                
                # Update tokens in database
                auth_record.access_token = credentials.token
                auth_record.token_expires_at = datetime.utcnow() + timedelta(seconds=3600)  # Usually 1 hour
                auth_record.updated_at = datetime.utcnow()
                self.db.commit()
                
            except Exception as e:
                print(f"Error refreshing token: {e}")
                return None
        
        return credentials
    
    def is_authenticated(self) -> bool:
        """Check if user is authenticated with Google Photos"""
        return self._get_valid_credentials() is not None
    
    async def upload_media(self, file_data: bytes, filename: str, mime_type: str) -> dict:
        """Upload media to Google Photos"""
        credentials = self._get_valid_credentials()
        if not credentials:
            raise Exception("Not authenticated with Google Photos")
        
        try:
            # Build the service
            service = build('photoslibrary', 'v1', credentials=credentials)
            
            # First, upload the media bytes
            upload_url = "https://photoslibrary.googleapis.com/v1/uploads"
            headers = {
                'Authorization': f'Bearer {credentials.token}',
                'Content-Type': 'application/octet-stream',
                'X-Goog-Upload-Content-Type': mime_type,
                'X-Goog-Upload-Protocol': 'raw'
            }
            
            import httpx
            async with httpx.AsyncClient() as client:
                upload_response = await client.post(
                    upload_url,
                    headers=headers,
                    content=file_data
                )
                upload_response.raise_for_status()
                upload_token = upload_response.text
            
            # Create media item
            create_request = {
                'newMediaItems': [
                    {
                        'description': f'Uploaded from Immich: {filename}',
                        'simpleMediaItem': {
                            'fileName': filename,
                            'uploadToken': upload_token
                        }
                    }
                ]
            }
            
            result = service.mediaItems().batchCreate(body=create_request).execute()
            
            if 'newMediaItemResults' in result and result['newMediaItemResults']:
                media_item = result['newMediaItemResults'][0]
                if 'mediaItem' in media_item:
                    return {
                        'success': True,
                        'id': media_item['mediaItem']['id'],
                        'url': media_item['mediaItem']['productUrl']
                    }
                else:
                    return {
                        'success': False,
                        'error': media_item.get('status', {}).get('message', 'Unknown error')
                    }
            
            return {'success': False, 'error': 'No media item created'}
            
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def revoke_authentication(self) -> bool:
        """Revoke Google Photos authentication"""
        try:
            # Delete from database
            auth_record = self.db.query(GooglePhotosAuth).first()
            if auth_record:
                self.db.delete(auth_record)
                self.db.commit()
            
            return True
        except Exception as e:
            print(f"Error revoking authentication: {e}")
            return False 