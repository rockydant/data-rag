#!/bin/bash

# Build script for Angular frontend
echo "🚀 Building Angular Frontend for Ethika RAG System..."

# Check if Node.js is installed
if ! command -v node &> /dev/null; then
    echo "❌ Node.js is not installed. Please install Node.js 18+ to continue."
    exit 1
fi

# Check Node.js version
NODE_VERSION=$(node -v | cut -d'v' -f2 | cut -d'.' -f1)
if [ "$NODE_VERSION" -lt 18 ]; then
    echo "❌ Node.js version 18+ is required. Current version: $(node -v)"
    exit 1
fi

echo "✅ Node.js version: $(node -v)"

# Install dependencies
echo "📦 Installing dependencies..."
npm install

# Build the application
echo "🔨 Building Angular application..."
npm run build

if [ $? -eq 0 ]; then
    echo "✅ Angular frontend built successfully!"
    echo "📁 Build output: dist/ethika-rag-frontend"
    echo "🌐 You can now serve the application with: npm run serve"
else
    echo "❌ Build failed. Please check the error messages above."
    exit 1
fi
