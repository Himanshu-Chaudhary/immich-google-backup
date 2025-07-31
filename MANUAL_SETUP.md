# 🔧 **Manual Setup Guide**

## **Step 1: Start Docker Desktop Manually**

Since Docker Desktop is installed but not running, follow these steps:

### **Option A: Start Docker Desktop via Finder**
1. Open **Finder**
2. Go to **Applications**
3. Find **Docker** and double-click to start it
4. Wait for Docker Desktop to fully start (you'll see a whale icon in the menu bar)
5. Click the whale icon and ensure it says "Docker Desktop is running"

### **Option B: Start Docker Desktop via Terminal**
```bash
# Start Docker Desktop
open -a Docker

# Wait 30-60 seconds, then check if docker is available
docker --version
```

### **Option C: Manual symlink setup (if needed)**
If Docker command still not found after starting:
```bash
# Create symlinks manually
sudo ln -sf /Applications/Docker.app/Contents/Resources/bin/docker /usr/local/bin/docker
sudo ln -sf /Applications/Docker.app/Contents/Resources/bin/docker-compose /usr/local/bin/docker-compose

# Check if it works
docker --version
docker compose version
```

## **Step 2: Configure the Application**

```bash
# Make sure you're in the project directory
cd /Users/himanshuchaudhary/Documents/code/immich-google-backup

# Copy environment template
cp env.example .env

# Edit the .env file with your actual values
nano .env
# OR
open -a TextEdit .env
```

**Required values in .env:**
```env
# Replace these with your actual values:
IMMICH_API_URL=http://your-immich-server:2283/api
IMMICH_API_KEY=your-immich-api-key-here
GOOGLE_PHOTOS_CLIENT_ID=your-google-oauth-client-id  
GOOGLE_PHOTOS_CLIENT_SECRET=your-google-oauth-client-secret

# Memory-safe settings for large collections:
AUTO_UPLOAD_BATCH_SIZE=5
MAX_PHOTO_SIZE_MB=25
MAX_VIDEO_SIZE_MB=75
AUTO_SCAN_INTERVAL_HOURS=12
```

## **Step 3: Build and Run with Docker**

```bash
# Make sure Docker Desktop is running first!
docker --version

# Build the containers
docker compose build

# Start the application
docker compose up -d

# Check if containers are running
docker compose ps

# View logs
docker compose logs backend
docker compose logs frontend
```

## **Step 4: Access the Application**

- **Frontend**: http://localhost:3456 ✨ (New unique port!)
- **Backend API**: http://localhost:8456
- **API Documentation**: http://localhost:8456/docs

## **Step 5: Manual Run (Without Docker)**

If you prefer to run manually without Docker:

### **Backend Setup:**
```bash
# Navigate to backend
cd backend

# Install Python dependencies
python3 -m pip install -r requirements.txt

# Set environment variables
export DATABASE_URL=sqlite:///./data/app.db
export IMMICH_API_URL=http://your-immich-server:2283/api  
export IMMICH_API_KEY=your-immich-api-key

# Create data directory
mkdir -p data/logs

# Run the backend
python3 -m uvicorn main:app --host 0.0.0.0 --port 8456
```

### **Frontend Setup (in new terminal):**
```bash
# Navigate to frontend
cd frontend

# Install Node dependencies
npm install

# Set environment variable
export REACT_APP_API_URL=http://localhost:8456

# Run the frontend
npm start
```

### **Manual Run Environment Variables:**
Create a `.env` file in the backend directory:
```env
DATABASE_URL=sqlite:///./data/app.db
IMMICH_API_URL=http://your-immich-server:2283/api
IMMICH_API_KEY=your-immich-api-key
GOOGLE_PHOTOS_CLIENT_ID=your-google-oauth-client-id
GOOGLE_PHOTOS_CLIENT_SECRET=your-google-oauth-client-secret
MAX_PHOTO_SIZE_MB=25
MAX_VIDEO_SIZE_MB=75
AUTO_UPLOAD_BATCH_SIZE=5
LOG_LEVEL=INFO
```

## **Troubleshooting**

### **Docker Issues:**
```bash
# Check if Docker Desktop is running
docker --version

# If command not found, restart Docker Desktop:
pkill -f Docker
open -a Docker
# Wait 60 seconds, then try again

# Check Docker status
docker info

# Restart containers if needed
docker compose down
docker compose up -d
```

### **Port Conflicts:**
If ports 3456 or 8456 are already in use:
```bash
# Check what's using the ports
lsof -i :3456
lsof -i :8456

# Kill processes if needed
sudo kill -9 <PID>

# Or change ports in docker-compose.yml
```

### **Memory Issues:**
```bash
# Monitor Docker memory usage
docker stats

# If containers crash, reduce batch size in .env:
AUTO_UPLOAD_BATCH_SIZE=1
MAX_PHOTO_SIZE_MB=10
```

## **Next Steps:**

1. **Start Docker Desktop** (most important step!)
2. **Configure your .env file** with real credentials
3. **Run `docker compose up -d`**
4. **Visit http://localhost:3456**
5. **Set up Google Photos authentication**
6. **Start uploading your photos!**

## **Quick Status Check:**
```bash
# All these should work:
docker --version
docker compose version
docker compose ps
curl http://localhost:8456/health
```

## **New Unique Ports:**
- **Frontend**: Port **3456** (instead of common 3000)
- **Backend**: Port **8456** (instead of common 8000)
- **Less likely to conflict** with other services! 🎉 