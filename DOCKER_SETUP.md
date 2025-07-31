# 🐳 **Docker Setup and Deployment Guide**

## **Step 1: Install Docker**

### **macOS (recommended):**
1. Download Docker Desktop from: https://www.docker.com/products/docker-desktop/
2. Install Docker Desktop
3. Start Docker Desktop (you'll see the whale icon in the menu bar)
4. Verify installation:
   ```bash
   docker --version
   docker compose version
   ```

### **Alternative - Install via Homebrew:**
```bash
brew install --cask docker
```

## **Step 2: Configure the Application**

1. **Copy environment file:**
   ```bash
   cp env.example .env
   ```

2. **Edit `.env` file with your actual values:**
   ```bash
   # Immich Configuration
   IMMICH_API_URL=http://your-immich-server:2283/api
   IMMICH_API_KEY=your-immich-api-key-here

   # Google Photos Configuration
   GOOGLE_PHOTOS_CLIENT_ID=your-google-oauth-client-id
   GOOGLE_PHOTOS_CLIENT_SECRET=your-google-oauth-client-secret

   # File Size Limits (in MB) - Set higher for large uploads
   MAX_PHOTO_SIZE_MB=50
   MAX_VIDEO_SIZE_MB=100

   # Automatic Jobs - Set batch size lower for memory management
   ENABLE_AUTO_SCAN=true
   AUTO_SCAN_INTERVAL_HOURS=6
   ENABLE_AUTO_UPLOAD=true
   AUTO_UPLOAD_BATCH_SIZE=10  # Process 10 photos at a time

   # Logging
   LOG_LEVEL=INFO
   LOG_FILE_PATH=/app/data/logs/app.log
   ```

3. **Create necessary directories:**
   ```bash
   mkdir -p data google_credentials
   chmod 755 data google_credentials
   ```

## **Step 3: Build and Run the Application**

### **Build the containers:**
```bash
docker compose build
```

### **Start the application:**
```bash
docker compose up -d
```

### **Check container status:**
```bash
docker compose ps
docker compose logs backend
docker compose logs frontend
```

### **Access the application:**
- Frontend UI: http://localhost:3000
- Backend API: http://localhost:8000
- API Documentation: http://localhost:8000/docs

## **Step 4: First-Time Setup**

1. **Open the web interface:** http://localhost:3000

2. **Configure Google Photos Authentication:**
   - Go to Settings tab
   - Click "Authenticate with Google Photos"
   - Complete OAuth flow

3. **Test the scanning:**
   - Go to "Scan Photos" tab
   - Click "Scan for New Photos"
   - Review detected photos

4. **Configure automatic jobs:**
   - Go to "Jobs & Logs" tab
   - Enable auto-scan and auto-upload if desired

## **Step 5: Production Deployment**

### **For Portainer Integration:**

1. **Create a stack in Portainer**
2. **Upload the `docker-compose.yml`**
3. **Set environment variables in Portainer UI**
4. **Deploy the stack**

### **Docker Compose Override for Production:**
Create `docker-compose.prod.yml`:
```yaml
version: '3.8'

services:
  backend:
    restart: always
    environment:
      - AUTO_UPLOAD_BATCH_SIZE=5  # Smaller batches for production
    deploy:
      resources:
        limits:
          memory: 1G
        reservations:
          memory: 512M

  frontend:
    restart: always
    deploy:
      resources:
        limits:
          memory: 256M
        reservations:
          memory: 128M
```

**Run with production config:**
```bash
docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d
```

## **Step 6: Monitoring and Maintenance**

### **View logs:**
```bash
docker compose logs -f backend
docker compose logs -f frontend
```

### **Monitor resource usage:**
```bash
docker stats
```

### **Backup data:**
```bash
docker compose exec backend tar -czf /app/data/backup-$(date +%Y%m%d).tar.gz /app/data/app.db
```

### **Update the application:**
```bash
docker compose pull
docker compose up -d
```

## **Troubleshooting**

### **Common Issues:**

1. **Port conflicts:**
   ```bash
   # Change ports in docker-compose.yml if needed
   ports:
     - "8001:8000"  # Backend on port 8001
     - "3001:3000"  # Frontend on port 3001
   ```

2. **Permission issues:**
   ```bash
   sudo chown -R $(whoami):$(whoami) data/ google_credentials/
   ```

3. **Memory issues:**
   ```bash
   # Increase Docker memory in Docker Desktop settings
   # Or reduce batch sizes in .env:
   AUTO_UPLOAD_BATCH_SIZE=5
   ```

4. **Database locked:**
   ```bash
   docker compose down
   docker compose up -d
   ```

## **Performance Tuning**

### **For Large Photo Collections:**
```env
# Reduce batch sizes
AUTO_UPLOAD_BATCH_SIZE=5
AUTO_SCAN_INTERVAL_HOURS=12

# Increase size limits if needed
MAX_PHOTO_SIZE_MB=100
MAX_VIDEO_SIZE_MB=500

# Enable more detailed logging
LOG_LEVEL=DEBUG
```

### **Resource Limits:**
Add to `docker-compose.yml`:
```yaml
services:
  backend:
    deploy:
      resources:
        limits:
          memory: 2G
          cpus: '1.0'
``` 