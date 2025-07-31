#!/bin/bash

echo "🚀 Immich Google Photos Backup Setup"
echo "===================================="

# Create directories
echo "📁 Creating directories..."
mkdir -p data
mkdir -p google_credentials

# Copy environment template
if [ ! -f .env ]; then
    echo "📝 Creating environment file..."
    cp env.example .env
    echo "✅ Created .env file - please edit it with your configuration"
else
    echo "⚠️  .env file already exists"
fi

# Set permissions
echo "🔐 Setting permissions..."
chmod 755 data google_credentials

echo ""
echo "✅ Setup complete!"
echo ""
echo "Next steps:"
echo "1. Edit .env file with your Immich and Google Photos configuration"
echo "2. Run: docker-compose up -d"
echo "3. Access the web interface at: http://localhost:3000"
echo ""
echo "For detailed setup instructions, see README.md" 