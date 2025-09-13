# Dropbox Integration Setup

## Prerequisites

1. Create a Dropbox App at https://www.dropbox.com/developers/apps
2. Choose "Scoped access" and "Full Dropbox" access
3. Note down your App Key and App Secret

## Environment Variables

Add these environment variables to your backend:

```bash
# Dropbox Configuration
DROPBOX_APP_KEY=your_dropbox_app_key
DROPBOX_APP_SECRET=your_dropbox_app_secret
DROPBOX_REDIRECT_URI=http://localhost:8081/api/dropbox/callback

# For direct access (optional - for testing)
DROPBOX_ACCESS_TOKEN=your_dropbox_access_token
```

## Getting an Access Token

### Method 1: OAuth Flow (Recommended)
1. Set up the environment variables above
2. Use the "Connect Dropbox" button in the frontend
3. Complete the OAuth flow

### Method 2: Direct Token (For Testing)
1. Go to https://www.dropbox.com/developers/apps
2. Select your app
3. Go to "Permissions" tab
4. Generate an access token
5. Set `DROPBOX_ACCESS_TOKEN` environment variable

## Supported File Types

- PDF documents
- Microsoft Word (.docx, .doc)
- Microsoft Excel (.xlsx, .xls)
- Text files (.txt, .md, .csv)
- JSON and XML files
- HTML files

## Features

- **File Listing**: Browse files in your Dropbox
- **Content Extraction**: Extract text from supported file types
- **Automatic Indexing**: Index files to Elasticsearch for search
- **Real-time Sync**: Monitor file changes (coming soon)
- **Selective Indexing**: Choose specific folders to index

## Usage

1. Connect your Dropbox account
2. Browse files or scan entire folders
3. Index files to make them searchable
4. Search through your Dropbox files using the main search interface

## Security

- Access tokens are stored securely
- Only files you explicitly choose are indexed
- Full OAuth 2.0 compliance
- No data is stored permanently on our servers
