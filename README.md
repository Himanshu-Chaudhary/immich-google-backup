# Immich Google Photos Backup

A Docker application that helps you backup your Immich photos to Google Photos with a beautiful web interface.

## Features

- 🔍 **Smart Scanning**: Automatically scan for new photos in your Immich instance
- 📏 **Size Filtering**: Configurable size limits (10MB for photos, 25MB for videos by default)
- ☁️ **Google Photos Integration**: Seamless upload to Google Photos with OAuth authentication
- 📊 **Progress Tracking**: Keep track of which photos have been processed
- 🎯 **Selective Processing**: Choose to upload or just mark photos as processed
- ⏰ **Automatic Jobs**: Schedule automatic scanning and uploading with configurable intervals
- 📝 **Comprehensive Logging**: Detailed logs with rotation and real-time viewing
- 🔐 **Secure**: OAuth2 authentication with Google Photos API
- 🐳 **Docker Ready**: Easy deployment with Docker Compose
- 📱 **Modern UI**: Beautiful, responsive React interface

## Architecture

- **Backend**: Python FastAPI with SQLAlchemy
- **Frontend**: React with Tailwind CSS
- **Database**: SQLite (persistent storage)
- **Authentication**: Google OAuth2

## Prerequisites

1. **Immich Instance**: You need a running Immich server with API access
2. **Google Cloud Project**: Set up Google Photos API credentials
3. **Docker & Docker Compose**: For running the application

## Setup Instructions

### 1. Google Photos API Setup

1. Go to the [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select an existing one
3. Enable the **Photos Library API**
4. Go to **Credentials** > **Create Credentials** > **OAuth 2.0 Client IDs**
5. Choose **Web application**
6. Add authorized redirect URIs:
   - `http://localhost:8000/auth/google/callback`
   - `http://your-domain:8000/auth/google/callback` (if deploying remotely)
7. Save the **Client ID** and **Client Secret**

### 2. Environment Configuration

1. Copy the environment template:
   ```bash
   cp env.example .env
   ```

2. Edit `.env` with your configuration:
   ```env
   # Immich Configuration
   IMMICH_API_URL=http://your-immich-server:2283/api
   IMMICH_API_KEY=your-immich-api-key
   
   # Google Photos Configuration
   GOOGLE_PHOTOS_CLIENT_ID=your-google-oauth-client-id
   GOOGLE_PHOTOS_CLIENT_SECRET=your-google-oauth-client-secret
   
   # File Size Limits (in MB)
   MAX_PHOTO_SIZE_MB=10
   MAX_VIDEO_SIZE_MB=25
   
   # Database
   DATABASE_URL=sqlite:///app/data/app.db
   
   # App Configuration
   BACKEND_PORT=8000
   FRONTEND_PORT=3000
   
   # Automatic Jobs (Optional)
   ENABLE_AUTO_SCAN=false
   AUTO_SCAN_INTERVAL_HOURS=24
   ENABLE_AUTO_UPLOAD=false
   AUTO_UPLOAD_BATCH_SIZE=50
   
   # Logging (Optional)
   LOG_LEVEL=INFO
   LOG_FILE_PATH=/app/data/logs/app.log
   LOG_MAX_SIZE_MB=100
   LOG_BACKUP_COUNT=5
   ```

### 3. Getting Immich API Key

1. Log into your Immich web interface
2. Go to **Account Settings**
3. Navigate to **API Keys**
4. Create a new API key
5. Copy the key to your `.env` file

### 4. Docker Deployment

1. Clone this repository:
   ```bash
   git clone <repository-url>
   cd immich-google-backup
   ```

2. Start the application:
   ```bash
   docker-compose up -d
   ```

3. Access the web interface:
   - **Frontend**: http://localhost:3000
   - **Backend API**: http://localhost:8000
   - **API Documentation**: http://localhost:8000/docs

## Usage

### 1. Authentication Setup

1. Open the web interface at `http://localhost:3000`
2. Navigate to **Settings** (Authentication tab)
3. Click **Authenticate with Google Photos**
4. Complete the OAuth flow in the popup window
5. Verify authentication status shows as "Authenticated"

### 2. Scanning for Photos

1. Go to **Scan Photos** tab
2. Click **Scan for Photos** button
3. Review the scan results:
   - **Total Found**: All photos in Immich
   - **New Photos**: Photos not yet processed
   - **Already Processed**: Photos previously handled
   - **Filtered by Size**: Photos exceeding size limits

### 3. Processing Photos

1. Select photos you want to upload (or use "Select All")
2. Choose action:
   - **Upload to Google Photos**: Uploads and marks as processed
   - **Mark as Processed**: Just marks as processed without uploading
3. Monitor progress and view results

### 4. Automatic Jobs (Optional)

If enabled in your environment configuration:

1. **Auto-Scan**: Automatically scans for new photos at configured intervals
2. **Auto-Upload**: Automatically uploads pending photos to Google Photos
3. **Job Management**: View and control scheduled jobs in **Jobs & Logs** tab

To enable automatic jobs:
```env
ENABLE_AUTO_SCAN=true
AUTO_SCAN_INTERVAL_HOURS=24
ENABLE_AUTO_UPLOAD=true
AUTO_UPLOAD_BATCH_SIZE=50
```

### 5. Monitoring

- **Dashboard**: View statistics and quick actions
- **Jobs & Logs**: Manage automatic jobs and view system logs
- **Stats**: Track processing progress over time
- **Processed Photos**: View history of processed items

## Portainer Integration

To add this to Portainer:

1. **Using Docker Compose**:
   - In Portainer, go to **Stacks**
   - Click **Add Stack**
   - Name it `immich-google-backup`
   - Paste the `docker-compose.yml` content
   - Add environment variables in the Environment variables section
   - Deploy

2. **Using Repository**:
   - Use Git repository deployment
   - Point to this repository
   - Set the compose file path to `docker-compose.yml`

## Configuration Options

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `IMMICH_API_URL` | Immich server API URL | Required |
| `IMMICH_API_KEY` | Immich API key | Required |
| `GOOGLE_PHOTOS_CLIENT_ID` | Google OAuth Client ID | Required |
| `GOOGLE_PHOTOS_CLIENT_SECRET` | Google OAuth Client Secret | Required |
| `MAX_PHOTO_SIZE_MB` | Maximum photo size in MB | 10 |
| `MAX_VIDEO_SIZE_MB` | Maximum video size in MB | 25 |
| `DATABASE_URL` | SQLite database path | `sqlite:///app/data/app.db` |
| `BACKEND_PORT` | Backend server port | 8000 |
| `FRONTEND_PORT` | Frontend server port | 3000 |
| `ENABLE_AUTO_SCAN` | Enable automatic photo scanning | false |
| `AUTO_SCAN_INTERVAL_HOURS` | Hours between automatic scans | 24 |
| `ENABLE_AUTO_UPLOAD` | Enable automatic photo uploads | false |
| `AUTO_UPLOAD_BATCH_SIZE` | Number of photos to upload per batch | 50 |
| `LOG_LEVEL` | Logging level (DEBUG, INFO, WARNING, ERROR) | INFO |
| `LOG_FILE_PATH` | Path to log file | `/app/data/logs/app.log` |
| `LOG_MAX_SIZE_MB` | Maximum log file size before rotation | 100 |
| `LOG_BACKUP_COUNT` | Number of log files to keep | 5 |

### Volume Mounts

- `./data:/app/data` - Database, logs, and application data
- `./google_credentials:/app/credentials` - Google OAuth credentials cache

### Photo Processing Flow

**Important**: Photos are **never stored permanently** on the Docker container:

1. **Scan**: App queries Immich API for photo metadata
2. **Filter**: Applies size limits and checks for already processed photos
3. **Download**: During upload, photo data is temporarily loaded into memory
4. **Upload**: Data is streamed directly to Google Photos API
5. **Store**: Only metadata is saved to the local database
6. **Cleanup**: Photo data is immediately discarded from memory

This ensures minimal storage usage while maintaining privacy and security.

## Troubleshooting

### Common Issues

1. **"Not authenticated with Google Photos"**
   - Verify Google Cloud project setup
   - Check OAuth redirect URIs
   - Re-authenticate in Settings tab

2. **"Error fetching assets from Immich"**
   - Verify Immich API URL and key
   - Check network connectivity
   - Ensure Immich API is accessible

3. **Photos not appearing in scan**
   - Check file size limits
   - Verify photos aren't already processed
   - Review Immich asset permissions

4. **Upload failures**
   - Check Google Photos API quotas
   - Verify file formats are supported
   - Review error messages in upload results

### Logs

View container logs:
```bash
# Backend logs
docker-compose logs backend

# Frontend logs  
docker-compose logs frontend

# All logs
docker-compose logs -f
```

## API Documentation

The backend provides a full REST API with interactive documentation available at:
- `http://localhost:8000/docs` (Swagger UI)
- `http://localhost:8000/redoc` (ReDoc)

## Development

### Local Development

1. **Backend**:
   ```bash
   cd backend
   pip install -r requirements.txt
   uvicorn main:app --reload
   ```

2. **Frontend**:
   ```bash
   cd frontend
   npm install
   npm start
   ```

### Building Images

```bash
# Build all images
docker-compose build

# Build specific service
docker-compose build backend
docker-compose build frontend
```

## Security Considerations

- Store sensitive environment variables securely
- Use HTTPS in production
- Regularly rotate API keys
- Monitor Google Cloud quotas and usage
- Keep dependencies updated

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Support

For issues and questions:
1. Check the troubleshooting section
2. Review existing GitHub issues
3. Create a new issue with detailed information
4. Include logs and configuration (without sensitive data)

---

**Note**: This application requires proper API credentials and network access to both Immich and Google Photos services. Ensure your firewall and network configuration allow the necessary connections. 