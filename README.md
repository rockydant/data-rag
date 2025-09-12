# Internal RAG Stack with Custom Backend + Ollama

A complete internal RAG (Retrieval Augmented Generation) stack that indexes your documents from various sources (Dropbox, email, DB exports, Shopify/Amazon) and answers questions using your local Ollama models via an OpenAI-compatible API.

## 🏗️ Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Data Sources  │    │   RAG Stack     │    │   LLM Gateway   │
│                 │    │                 │    │                 │
│ • Dropbox       │───▶│ • Custom API    │───▶│ • LiteLLM       │
│ • Gmail         │    │ • Web UI        │    │ • OpenAI API    │
│ • Google Drive  │    │ • FastAPI       │    │   Compatible    │
│ • Shopify       │    │ • Connectors    │    │                 │
│ • DB Exports    │    │                 │    │                 │
│ • Custom APIs   │    │                 │    │                 │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                                │                        │
                                ▼                        ▼
                       ┌─────────────────┐    ┌─────────────────┐
                       │   Storage       │    │   Local LLMs    │
                       │                 │    │                 │
                       │ • Vespa         │    │ • Ollama        │
                       │   (Vectors)     │    │ • llama3.1:8b   │
                       │ • Postgres      │    │ • llama3:8b     │
                       │   (Metadata)    │    │ • llama3.1:70b  │
                       │ • Redis         │    │ • codellama     │
                       │   (Cache)       │    │                 │
                       └─────────────────┘    └─────────────────┘
```

## 🚀 Quick Start

### Prerequisites

1. **Docker & Docker Compose** installed
2. **Ollama** running on your host machine with models:
   ```bash
   # Install Ollama (if not already installed)
   curl -fsSL https://ollama.ai/install.sh | sh
   
   # Pull recommended models
   ollama pull llama3.1:8b
   ollama pull llama3:8b
   ollama pull codellama:7b
   ```

### 1. Start the Stack

```bash
# Clone and navigate to the project
cd ethika-rag

# Start all services
docker-compose up -d

# Check status
docker-compose ps
```

### 2. Access the Services

- **RAG Web UI**: http://localhost:3000
- **RAG API**: http://localhost:8081
- **LiteLLM API**: http://localhost:4000
- **Vespa Search**: http://localhost:8080

### 3. Verify Setup

```bash
# Test LiteLLM API (OpenAI-compatible)
curl -X POST http://localhost:4000/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "llama3.1:8b",
    "messages": [{"role": "user", "content": "Hello!"}]
  }'

# Test RAG API
curl http://localhost:8081/health
```

## 📊 Data Flow

### Ingestion Flow
1. **Connectors** pull data from various sources
2. **RAG Backend** processes and chunks documents
3. **Vespa** stores vectors and full-text search indices
4. **PostgreSQL** stores metadata and job status

### Query Flow
1. **User** asks a question via RAG Web UI or API
2. **RAG Backend** retrieves relevant documents from Vespa
3. **LiteLLM** routes the query to your local Ollama model
4. **Ollama** generates response using retrieved context
5. **RAG Backend** returns answer with citations

## 🔌 Connectors Setup

### File Upload Connector

Access the RAG Web UI at http://localhost:3000 and use the file upload feature:

1. **Direct Upload**: Upload PDF, TXT, DOCX, MD, HTML files
2. **API Upload**: Use the REST API to upload documents programmatically

### Custom Connectors

#### Shopify Data Sync
```bash
# Set up Shopify API credentials
export SHOPIFY_SHOP_DOMAIN="your-shop"
export SHOPIFY_ACCESS_TOKEN="your-token"

# Install Python dependencies
pip install -r requirements.txt

# Run sync script
python connectors/shopify_sync.py \
  --shop-domain $SHOPIFY_SHOP_DOMAIN \
  --access-token $SHOPIFY_ACCESS_TOKEN \
  --sync-all
```

#### Database Exports
```bash
# Export PostgreSQL database
python connectors/db_export.py postgresql \
  --connection-string "postgresql://user:pass@host/db" \
  --tables users orders products

# Export MongoDB database
python connectors/db_export.py mongodb \
  --connection-string "mongodb://localhost:27017" \
  --database myapp \
  --collections users products orders
```

#### Amazon SP-API Sync
```bash
# Export Amazon product data
python connectors/amazon_sync.py \
  --credentials-file credentials.json \
  --marketplace-id A1PA6795UKMFR9
```

## 🤖 LLM Configuration

### Available Models

The stack is configured with these Ollama models:

- **llama3.1:8b** - Fast and efficient for most tasks
- **llama3:8b** - Alternative model
- **llama3.1:70b** - High-quality responses (requires more resources)
- **codellama:7b** - Specialized for coding tasks

### Using the API

Your portal can call the LiteLLM API exactly like OpenAI:

```python
import openai

# Configure client to use your local LiteLLM
client = openai.OpenAI(
    api_key="dummy",  # LiteLLM doesn't require real API key
    base_url="http://localhost:4000/v1"
)

# Chat completion
response = client.chat.completions.create(
    model="llama3.1:8b",
    messages=[
        {"role": "user", "content": "What are the top selling products?"}
    ]
)

print(response.choices[0].message.content)
```

### Adding More Models

To add more Ollama models:

1. Pull the model: `ollama pull model-name`
2. Update `litellm-config.yaml`
3. Restart LiteLLM: `docker-compose restart litellm`

## 🔧 Configuration

### Environment Variables

Edit `onyx.env` to configure:

```bash
# Database
POSTGRES_PASSWORD=your_secure_password

# Connectors
DROPBOX_CLIENT_ID=your_dropbox_id
DROPBOX_CLIENT_SECRET=your_dropbox_secret
GOOGLE_DRIVE_CLIENT_ID=your_google_id
GOOGLE_DRIVE_CLIENT_SECRET=your_google_secret

# Optional: OpenAI for comparison
OPENAI_API_KEY=your_openai_key
```

### LiteLLM Configuration

Edit `litellm-config.yaml` to:
- Add more Ollama models
- Configure OpenAI models for comparison
- Set up load balancing
- Configure rate limiting

## 📈 Monitoring & Maintenance

### Health Checks

```bash
# Check all services
docker-compose ps

# View logs
docker-compose logs -f onyx-backend
docker-compose logs -f onyx-worker
docker-compose logs -f litellm

# Check Vespa status
curl http://localhost:8080/ApplicationStatus
```

### Backup & Recovery

```bash
# Backup database
docker exec onyx-postgres pg_dump -U onyx onyx > backup.sql

# Backup Vespa data
docker run --rm -v onyx_vespa_data:/data -v $(pwd):/backup alpine tar czf /backup/vespa-backup.tar.gz /data
```

### Scaling

For production use:

1. **Increase resources**: Update `docker-compose.yml` with resource limits
2. **Add more workers**: Scale `onyx-worker` service
3. **Load balance**: Use multiple LiteLLM instances
4. **Persistent storage**: Use external volumes for data persistence

## 🛠️ Troubleshooting

### Common Issues

1. **Ollama not accessible**: Ensure Ollama is running on host and accessible from Docker
2. **Connector failures**: Check credentials and network connectivity
3. **Memory issues**: Increase Docker memory limits or reduce model size
4. **Slow responses**: Consider using smaller models or optimizing queries

### Debug Commands

```bash
# Test Ollama connectivity from Docker
docker exec onyx-litellm curl http://host.docker.internal:11434/api/tags

# Check Onyx API health
curl http://localhost:8081/health

# Test LiteLLM models
curl http://localhost:4000/v1/models

# View connector logs
docker logs onyx-worker | grep -i connector
```

## 🔒 Security

### Production Considerations

1. **Change default passwords** in `onyx.env`
2. **Use HTTPS** with reverse proxy (nginx/traefik)
3. **Restrict network access** to internal networks only
4. **Regular backups** of database and Vespa data
5. **Monitor resource usage** and set up alerts

### API Security

```bash
# Set up API keys for LiteLLM
export LITELLM_MASTER_KEY="your-secure-master-key"

# Use authentication for Onyx API
export AUTH_TYPE=api_key
export API_KEY="your-onyx-api-key"
```

## 📚 API Documentation

### RAG API Endpoints

- `GET /health` - Health check
- `POST /api/documents` - Upload documents
- `GET /api/documents` - List documents
- `POST /api/query` - Ask questions
- `GET /api/models` - List available models
- `POST /api/documents/upload` - Upload files

### LiteLLM API Endpoints

- `GET /v1/models` - List available models
- `POST /v1/chat/completions` - Chat completions
- `POST /v1/completions` - Text completions
- `POST /v1/embeddings` - Generate embeddings

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Add your connector or improvement
4. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

---

**Need help?** Check the troubleshooting section or open an issue on GitHub.
