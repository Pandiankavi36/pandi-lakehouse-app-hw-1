# Support Ticket System - Databricks App

A support ticket management system built with Streamlit and backed by Lakebase Postgres.

## Features

- **View All Tickets**: Browse all support tickets with status indicators
- **Ticket Details**: View complete conversation history for each ticket
- **Create Tickets**: Submit new support tickets
- **Add Messages**: Add messages to existing tickets
- **Update Status**: Change ticket status (open, in_progress, resolved, closed)

## Database Schema

### tickets table
- `ticket_id` (SERIAL PRIMARY KEY)
- `title` (VARCHAR(255))
- `status` (VARCHAR(50)) - values: open, in_progress, resolved, closed
- `created_by` (VARCHAR(255))
- `created_at` (TIMESTAMP)

### ticket_messages table
- `message_id` (SERIAL PRIMARY KEY)
- `ticket_id` (INTEGER, FOREIGN KEY -> tickets.ticket_id)
- `message_text` (TEXT)
- `author` (VARCHAR(255))
- `created_at` (TIMESTAMP)

## Files

- `app.py` - Main Streamlit application
- `lakebase.py` - Database connection helper (uses Databricks Secrets)
- `app.yaml` - Databricks App configuration (no passwords!)
- `requirements.txt` - Python dependencies
- `setup_secrets.py` - One-time secret setup script

## Security Best Practices ✅

This app follows security best practices:

* ✅ **No hardcoded passwords** in any source files
* ✅ **Databricks Secrets** stores connection string securely
* ✅ **Base64 encoding** for additional secret protection
* ✅ **Environment variables** reference secret location only
* ✅ **Runtime credential fetching** via WorkspaceClient
* ✅ **Safe to commit to Git** - no credentials exposed

## Deployment

### Deploy the app
```bash
databricks apps create support-ticket-app
databricks apps deploy support-ticket-app --source-code-path . --app-config app.yaml
```

### Start the app
```bash
databricks apps start support-ticket-app
```

### Check status
```bash
databricks apps get support-ticket-app
```

## 🔐 Security Setup (REQUIRED)

**Before deploying, store your database credentials securely:**

```bash
python setup_secrets.py
# You'll be prompted to paste your Lakebase URL securely
```

This creates a Databricks secret at `database/lakebase-url` that your app will use.

## Local Development

For local testing, set environment variables for the secret location:
```bash
export LAKEBASE_SECRET_SCOPE="database"
export LAKEBASE_SECRET_KEY="lakebase-url"
```

Run the app:
```bash
streamlit run app.py
```

**Note:** The app fetches the actual database URL from Databricks Secrets at runtime.

## Sample Data

The database includes 3 sample tickets:
1. **Database connection timeout issue** (open) - 3 messages
2. **Unable to access dashboard** (in_progress) - 2 messages
3. **Feature request: Export to CSV** (resolved) - 3 messages

---
Built for Databricks Boot Camp - Day 1 Assignment
