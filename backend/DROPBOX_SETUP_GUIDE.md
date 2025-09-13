# Dropbox API Setup Guide

## 🔑 **Step 1: Create Dropbox App**

1. **Visit Dropbox App Console**: https://www.dropbox.com/developers/apps
2. **Sign in** with your Dropbox account
3. **Click "Create app"**
4. **Choose settings**:
   - **API**: Scoped access
   - **Type of access**: Full Dropbox
   - **App name**: "Ethika RAG System" (or your preferred name)
5. **Click "Create app"**

## ⚙️ **Step 2: Configure App Permissions**

1. **Go to "Permissions" tab**
2. **Enable these scopes**:
   - ✅ `files.metadata.read` - Read file metadata
   - ✅ `files.content.read` - Read file content
   - ✅ `files.metadata.write` - Write file metadata (optional)

## 🔑 **Step 3: Get Your Credentials**

1. **Go to "Settings" tab**
2. **Copy these values**:
   - **App key** (starts with something like `abc123def456`)
   - **App secret** (longer string)

## 🌐 **Step 4: Set Environment Variables**

### **Option A: OAuth Flow (Recommended)**

Add these to your backend environment:

```bash
# Dropbox Configuration
DROPBOX_APP_KEY=your_app_key_here
DROPBOX_APP_SECRET=your_app_secret_here
DROPBOX_REDIRECT_URI=http://localhost:8081/api/dropbox/callback
```

### **Option B: Direct Access Token (For Testing)**

1. **Go to "Permissions" tab** in your Dropbox app
2. **Click "Generate access token"**
3. **Copy the token** (starts with `sl.`)

Add to your backend environment:

```bash
# For direct access (testing only)
DROPBOX_ACCESS_TOKEN=your_access_token_here
```

## 🚀 **Step 5: Test the Connection**

1. **Restart your backend**:
   ```bash
   docker-compose restart rag-backend
   ```

2. **Check the logs**:
   ```bash
   docker-compose logs rag-backend | grep -i dropbox
   ```

3. **Test the API**:
   ```bash
   curl http://localhost:8081/api/dropbox/status
   ```

4. **Check the frontend**: Visit http://localhost:4200 and look for the Dropbox Integration component

## 🔧 **Step 6: Connect Your Account**

### **Using OAuth (Recommended)**:
1. **Click "Connect Dropbox"** in the frontend
2. **Complete the authorization** in the popup window
3. **Grant permissions** to your app
4. **Return to the frontend** - you should see "Connected" status

### **Using Direct Token**:
1. **Set the `DROPBOX_ACCESS_TOKEN`** environment variable
2. **Restart the backend**
3. **Check status** - should show "Connected"

## ✅ **Step 7: Verify Setup**

1. **Check system status**: The Dropbox service should show as "Connected"
2. **Test file listing**: Click "Browse Files" in the Dropbox component
3. **Test indexing**: Click "Index Files" to scan and index your Dropbox files

## 🛠️ **Troubleshooting**

### **Common Issues**:

1. **"Dropbox not initialized"**:
   - Check that environment variables are set correctly
   - Restart the backend container
   - Check logs for error messages

2. **"OAuth error"**:
   - Verify `DROPBOX_APP_KEY` and `DROPBOX_APP_SECRET` are correct
   - Check that redirect URI matches exactly
   - Ensure app permissions are configured

3. **"Access denied"**:
   - Verify the access token is valid
   - Check that the token has the required permissions
   - Regenerate the token if needed

### **Debug Commands**:

```bash
# Check environment variables
docker-compose exec rag-backend env | grep DROPBOX

# Test Dropbox API directly
curl -X POST http://localhost:8081/api/dropbox/list-files \
  -H "Content-Type: application/json" \
  -d '{"path": "", "recursive": false}'

# Check backend logs
docker-compose logs rag-backend --tail=50
```

## 🔒 **Security Notes**

- **Never commit** your app secret or access tokens to version control
- **Use environment variables** for all sensitive credentials
- **Regenerate tokens** if they're compromised
- **Use OAuth flow** for production deployments
- **Limit app permissions** to only what's needed

## 📚 **Next Steps**

Once Dropbox is connected:
1. **Browse your files** using the "Browse Files" button
2. **Select folders** to sync and index
3. **Index files** to make them searchable
4. **Search across** your local documents and Dropbox files
5. **Monitor status** in the system status component

## 🆘 **Need Help?**

- **Dropbox API Docs**: https://www.dropbox.com/developers/documentation
- **OAuth Guide**: https://www.dropbox.com/developers/reference/oauth-guide
- **App Console**: https://www.dropbox.com/developers/apps
