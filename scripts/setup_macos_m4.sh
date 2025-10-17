#!/bin/bash
set -e

echo "🚀 FinSight AI Setup for M4 MacBook"
echo "===================================="

# Check for Apple Silicon
if [[ $(uname -m) != "arm64" ]]; then
    echo "⚠️  This script is optimized for Apple Silicon (M4 MacBook)"
fi

# Check if running on macOS
if [[ "$OSTYPE" != "darwin"* ]]; then
    echo "❌ This script is for macOS only"
    exit 1
fi

echo "📋 Installing Prerequisites..."

# Install Homebrew if not present
if ! command -v brew &> /dev/null; then
    echo "📦 Installing Homebrew..."
    /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
    echo 'eval "$(/opt/homebrew/bin/brew shellenv)"' >> ~/.zprofile
    eval "$(/opt/homebrew/bin/brew shellenv)"
fi

# Install required tools
echo "🛠️  Installing required tools..."
brew update
brew install python@3.11 docker docker-compose git || true

# Check Docker Desktop
if ! docker info &> /dev/null; then
    echo "🐳 Please start Docker Desktop and run this script again"
    echo "💡 Download from: https://www.docker.com/products/docker-desktop"
    exit 1
fi

echo "🐍 Setting up Python environment..."

# Create virtual environment
python3.11 -m venv .venv

# Activate virtual environment
source .venv/bin/activate

# Upgrade pip
pip install --upgrade pip

# Install dependencies with Apple Silicon optimizations
echo "📦 Installing Python dependencies (this may take a few minutes)..."
pip install --no-cache-dir -r requirements.txt

# Setup environment file
if [ ! -f .env ]; then
    cp .env.example .env
    echo "✅ Environment file created"
fi

# Create necessary directories
mkdir -p logs data/raw data/processed mlruns

echo "🤖 Training ML models..."
python models/train_all.py

echo "🐳 Building Docker images..."
docker-compose build

echo "✅ Setup completed successfully!"
echo ""
echo "🚀 Next steps:"
echo "  make start      # Start all services"
echo "  make demo       # Run demo"
echo "  code .          # Open in VS Code"
echo ""
echo "🌐 Access URLs (after starting):"
echo "  API:       http://localhost:8000"
echo "  Dashboard: http://localhost:3000"
echo "  Grafana:   http://localhost:3001"
