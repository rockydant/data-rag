#!/bin/bash

# Internal RAG Stack Startup Script
# This script starts the complete RAG stack with Onyx + Ollama

set -e

echo "🚀 Starting Internal RAG Stack..."

# Check if Ollama is running
echo "📋 Checking prerequisites..."

if ! command -v ollama &> /dev/null; then
    echo "❌ Ollama is not installed. Please install Ollama first:"
    echo "   curl -fsSL https://ollama.ai/install.sh | sh"
    exit 1
fi

if ! curl -s http://localhost:11434/api/tags > /dev/null; then
    echo "❌ Ollama is not running. Please start Ollama first:"
    echo "   ollama serve"
    exit 1
fi

echo "✅ Ollama is running"

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo "❌ Docker is not running. Please start Docker first."
    exit 1
fi

echo "✅ Docker is running"

# Check if required models are available
echo "📋 Checking Ollama models..."

REQUIRED_MODELS=("llama3.1:8b" "llama3:8b")
MISSING_MODELS=()

for model in "${REQUIRED_MODELS[@]}"; do
    if ! ollama list | grep -q "$model"; then
        MISSING_MODELS+=("$model")
    fi
done

if [ ${#MISSING_MODELS[@]} -ne 0 ]; then
    echo "📥 Pulling missing Ollama models..."
    for model in "${MISSING_MODELS[@]}"; do
        echo "   Pulling $model..."
        ollama pull "$model"
    done
fi

echo "✅ All required models are available"

# Start the stack
echo "🐳 Starting Docker services..."

# Load environment variables
if [ -f "onyx.env" ]; then
    export $(cat onyx.env | grep -v '^#' | xargs)
fi

# Start services
docker-compose up -d

echo "⏳ Waiting for services to start..."

# Wait for services to be healthy
echo "   Waiting for PostgreSQL..."
until docker-compose exec -T postgres pg_isready -U onyx -d onyx > /dev/null 2>&1; do
    sleep 2
done

echo "   Waiting for Vespa..."
until curl -s http://localhost:8080/ApplicationStatus > /dev/null 2>&1; do
    sleep 2
done

echo "   Waiting for LiteLLM..."
until curl -s http://localhost:4000/health > /dev/null 2>&1; do
    sleep 2
done

echo "   Waiting for Onyx Backend..."
until curl -s http://localhost:8081/health > /dev/null 2>&1; do
    sleep 2
done

echo "   Waiting for Onyx Web..."
until curl -s http://localhost:3000 > /dev/null 2>&1; do
    sleep 2
done

echo "✅ All services are running!"

# Display status
echo ""
echo "🎉 RAG Stack is ready!"
echo ""
echo "📊 Service Status:"
docker-compose ps
echo ""
echo "🌐 Access Points:"
echo "   • RAG Web UI:      http://localhost:3000"
echo "   • RAG API:         http://localhost:8081"
echo "   • LiteLLM API:     http://localhost:4000"
echo "   • Vespa Search:    http://localhost:8080"
echo ""
echo "🤖 Available Models:"
curl -s http://localhost:4000/v1/models | jq -r '.data[].id' 2>/dev/null || echo "   (Check LiteLLM logs if models don't appear)"
echo ""
echo "📚 Next Steps:"
echo "   1. Open http://localhost:3000 in your browser"
echo "   2. Upload documents using the file upload feature"
echo "   3. Use the custom connector scripts for data sources"
echo "   4. Start asking questions!"
echo ""
echo "🔧 Useful Commands:"
echo "   • View logs:       docker-compose logs -f"
echo "   • Stop stack:      docker-compose down"
echo "   • Restart:         docker-compose restart"
echo "   • Update:          docker-compose pull && docker-compose up -d"
echo ""
echo "📖 Documentation: See README.md for detailed setup instructions"
