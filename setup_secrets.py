"""
One-time setup script: creates the Databricks secret scope and stores the
Lakebase connection URL securely. Run this once before deploying the app.

Usage:
    python setup_secrets.py
    
Or run in a notebook cell.
"""
from databricks.sdk import WorkspaceClient
from databricks.sdk.service import workspace
import base64
import getpass

w = WorkspaceClient()

# Your Lakebase connection string
 
 

# Create secret scope for database credentials
try:
    w.secrets.create_scope(scope="database")
    print("✓ Created secret scope: database")
except Exception as e:
    if "already exists" in str(e).lower():
        print("✓ Secret scope 'database' already exists")
    else:
        raise

# Store the Lakebase URL as a secret (base64 encoded)
w.secrets.put_secret(
    scope="database",
    key="lakebase-url",
    string_value=getpass.getpass("Paste your Lakebase URL: ")
)
print("✓ Stored Lakebase URL in secret: database/lakebase-url")

# Grant read permission to all users
w.secrets.put_acl(
    scope="database",
    principal="users",
    permission=workspace.AclPermission.READ,
)
print("✓ Granted read permission to all users")

print("\n✅ Secret setup complete!")
print("Your database password is now securely stored in Databricks Secrets.")
print("You can now deploy your app safely.")
