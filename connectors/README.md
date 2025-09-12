# Onyx Connectors Setup

This directory contains configuration and scripts for setting up various data connectors with Onyx.

## Available Connectors

### 1. Native Connectors (Built into Onyx)
These can be enabled directly in the Onyx Web UI:

- **Dropbox**: Connect your Dropbox account
- **Google Drive**: Access Google Drive files
- **Gmail**: Index your Gmail messages
- **Confluence**: Connect to Confluence workspaces
- **Notion**: Sync Notion pages
- **Slack**: Index Slack messages and files

### 2. Custom Connectors
For custom data sources, you'll need to create sync scripts:

#### Shopify Data Sync
```bash
# Example: Export Shopify products to Onyx
python connectors/shopify_sync.py --api-key YOUR_API_KEY --api-secret YOUR_SECRET
```

#### Amazon SP-API Sync
```bash
# Example: Export Amazon product data
python connectors/amazon_sync.py --credentials-file credentials.json
```

#### Database Exports
```bash
# Example: Export PostgreSQL data
python connectors/db_export.py --connection-string "postgresql://user:pass@host/db"
```

## Setup Instructions

### 1. Enable Native Connectors

1. Access Onyx Web UI at http://localhost:3000
2. Go to "Connectors" section
3. Click "Add Connector" for each service you want to connect
4. Follow the OAuth flow to authenticate
5. Configure sync settings (frequency, folders, etc.)

### 2. Set Up Custom Connectors

1. Create sync scripts in the `connectors/` directory
2. Use Onyx's ingest API to send data:
   ```python
   import requests
   
   # Send document to Onyx
   response = requests.post(
       "http://localhost:8081/api/documents",
       json={
           "title": "Document Title",
           "content": "Document content...",
           "source": "custom_connector",
           "metadata": {"type": "product", "id": "123"}
       }
   )
   ```

3. Set up cron jobs or scheduled tasks to run sync scripts regularly

### 3. File Upload Connector

For one-off document uploads:
1. Use the Onyx Web UI file upload feature
2. Or use the API endpoint: `POST /api/documents/upload`

## Data Flow

```
Data Sources → Connectors → Onyx Backend → Vespa + Postgres
                                    ↓
User Questions → Onyx API → LiteLLM → Ollama → Response with Citations
```

## Monitoring

- Check connector status in Onyx Web UI
- Monitor ingestion jobs in the "Jobs" section
- View logs for troubleshooting: `docker logs onyx-worker`
