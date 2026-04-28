# Deployment Guide for SaaS Template

This document explains how to deploy the SaaS template and select database adapters.

---

## Environment Configuration

All configuration is driven by environment variables with the `SAAS_` prefix.

### Core Settings

```bash
# Database adapter selection
SAAS_DB_ADAPTER=postgresql          # Options: postgresql, mongodb, sqlserver (default: postgresql)
SAAS_DB_URL=postgresql://user:pass@localhost:5432/saas_db

# JWT/Authentication
SAAS_JWT_SECRET=your-secret-key-here
SAAS_JWT_ALGORITHM=HS256
SAAS_JWT_EXPIRE_MINUTES=1440

# Billing
SAAS_TRIAL_DURATION_DAYS=30
SAAS_TRIAL_ACTIVE_LIMIT=5
SAAS_TRIAL_INVITE_LIMIT=10

# Application
SAAS_LOG_LEVEL=INFO                 # Options: DEBUG, INFO, WARNING, ERROR
SAAS_ENVIRONMENT=development        # Options: development, staging, production
```

---

## Database Adapter Selection

### PostgreSQL (Default, Recommended)

**Prerequisites:**
- PostgreSQL 12+ installed
- `psycopg2-binary` in requirements.txt (installed by default)

**Setup:**

```bash
# Create database
createdb saas_db

# Set environment variable
export SAAS_DB_ADAPTER=postgresql
export SAAS_DB_URL=postgresql://localhost/saas_db

# Run migrations (if applicable)
# Note: Current template uses no migrations; adapters assume schema exists

# Start backend
cd backend
pip install -r requirements.txt
uvicorn main:app --reload
```

**Connection Pooling:**
- SQLAlchemy uses connection pooling by default
- No additional configuration required

---

### MongoDB

**Prerequisites:**
- MongoDB 4.4+ installed (community or cloud)
- `pymongo` in requirements.txt (installed by default)

**Setup:**

```bash
# Start MongoDB locally
mongod --dbpath /path/to/data

# Set environment variable
export SAAS_DB_ADAPTER=mongodb
export SAAS_DB_URL=mongodb://localhost:27017/saas_db

# Optional: MongoDB Atlas (cloud)
export SAAS_DB_URL=mongodb+srv://user:pass@cluster.mongodb.net/saas_db

# Start backend
cd backend
pip install -r requirements.txt
uvicorn main:app --reload
```

**Collections Created Automatically:**
- adapters/mongodb.py creates collections on first use
- No manual schema setup required

---

### SQL Server

**Prerequisites:**
- SQL Server 2019+ (on-premise or Azure SQL Database)
- `pyodbc` or `pymssql` in requirements.txt

**Setup:**

```bash
# Set environment variable
export SAAS_DB_ADAPTER=sqlserver

# Azure SQL Database example
export SAAS_DB_URL=mssql+pyodbc://user:pass@servername.database.windows.net:1433/saas_db?driver=ODBC+Driver+17+for+SQL+Server

# Local SQL Server (Windows)
export SAAS_DB_URL=mssql+pyodbc://localhost/saas_db?driver=ODBC+Driver+17+for+SQL+Server

# Start backend
cd backend
pip install -r requirements.txt
uvicorn main:app --reload
```

**Connection String Format:**
```
mssql+pyodbc://username:password@hostname/database_name?driver=ODBC+Driver+17+for+SQL+Server
```

---

## Local Development Setup

### Prerequisites

```bash
# Python 3.10+
python --version

# Verify pip
pip --version

# Virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### Setup Steps

```bash
# 1. Clone repository
git clone https://github.com/aegidati/saas-project-template.git
cd saas-project-template

# 2. Install dependencies
cd backend
pip install -r requirements.txt

# 3. Choose database adapter (example: PostgreSQL)
export SAAS_DB_ADAPTER=postgresql
export SAAS_DB_URL=postgresql://localhost/saas_dev

# 4. Create test database
createdb saas_dev

# 5. Run tests
pytest -q

# 6. Start development server
uvicorn main:app --reload
```

**Access Points:**
- API: http://localhost:8000
- Docs: http://localhost:8000/docs (Swagger UI)
- Health: http://localhost:8000/health

---

## Production Deployment

### Checklist

- [ ] Database is externally hosted (not localhost)
- [ ] JWT secret is strong and securely managed (AWS Secrets Manager, Azure Key Vault, HashiCorp Vault)
- [ ] SAAS_ENVIRONMENT set to "production"
- [ ] SSL/TLS enabled for all database connections
- [ ] SAAS_LOG_LEVEL set to "WARNING" or "ERROR"
- [ ] Database adapter selection tested before deployment
- [ ] Health check endpoint is accessible
- [ ] Monitoring and alerting configured

### Docker Deployment

**Dockerfile** (generated per adapter):

```dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install dependencies
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application
COPY backend/ .

# Health check
HEALTHCHECK --interval=30s --timeout=3s --start-period=40s --retries=3 \
    CMD python -c "import requests; requests.get('http://localhost:8000/health')"

# Start application
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

**Build & Run:**

```bash
# Build image
docker build -f Dockerfile.backend -t saas-backend:latest .

# Run container
docker run -e SAAS_DB_ADAPTER=postgresql \
           -e SAAS_DB_URL=postgresql://db-host/saas_db \
           -e SAAS_JWT_SECRET=your-secret \
           -p 8000:8000 \
           saas-backend:latest
```

### Azure Container Apps Deployment

```bash
# Deploy using Azure Container Apps
az containerapp create \
  --name saas-backend \
  --resource-group my-rg \
  --image saas-backend:latest \
  --target-port 8000 \
  --env-vars \
    SAAS_DB_ADAPTER=postgresql \
    SAAS_DB_URL="postgresql://..." \
    SAAS_JWT_SECRET="..." \
  --cpu 1.0 \
  --memory 2.0Gi
```

### Kubernetes Deployment

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: saas-backend
spec:
  replicas: 3
  selector:
    matchLabels:
      app: saas-backend
  template:
    metadata:
      labels:
        app: saas-backend
    spec:
      containers:
      - name: saas-backend
        image: saas-backend:latest
        ports:
        - containerPort: 8000
        env:
        - name: SAAS_DB_ADAPTER
          value: postgresql
        - name: SAAS_DB_URL
          valueFrom:
            secretKeyRef:
              name: saas-secrets
              key: db-url
        livenessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 30
          periodSeconds: 10
```

---

## Multi-Adapter Deployment Strategy

### Scenario 1: PostgreSQL for Staging, MongoDB for Development

```bash
# Development environment
export SAAS_DB_ADAPTER=mongodb
export SAAS_DB_URL=mongodb://localhost:27017/saas_dev

# Staging environment
export SAAS_DB_ADAPTER=postgresql
export SAAS_DB_URL=postgresql://staging-db/saas_staging

# Production environment
export SAAS_DB_ADAPTER=postgresql
export SAAS_DB_URL=postgresql://prod-db-endpoint/saas_prod
```

### Scenario 2: Test Each Adapter

```bash
# Run tests against all adapters
for adapter in postgresql mongodb sqlserver; do
  export SAAS_DB_ADAPTER=$adapter
  echo "Testing $adapter..."
  pytest -q
done
```

---

## Troubleshooting

### Connection Failures

**PostgreSQL: "could not translate host name"**
```bash
# Verify database is running
psql -U postgres -h localhost

# Check connection string
echo $SAAS_DB_URL
```

**MongoDB: "connection refused"**
```bash
# Verify MongoDB is running
mongosh --eval "db.runCommand('ping')"

# Check connection string
echo $SAAS_DB_URL
```

**SQL Server: "Login failed"**
```bash
# Verify connection details
sqlcmd -S server-name -U username -P password

# Test connection string format
python -c "from sqlalchemy import create_engine; engine = create_engine('$SAAS_DB_URL'); engine.connect()"
```

### Health Check

```bash
# Verify app is running
curl http://localhost:8000/health

# Expected response
{"status": "healthy"}
```

### Logs

```bash
# View application logs
# Development (with reload)
uvicorn main:app --reload --log-level debug

# Production
export SAAS_LOG_LEVEL=INFO
uvicorn main:app --host 0.0.0.0 --port 8000
```

---

## Environment-Specific Files

Create `.env` files for easy management:

**.env.local**
```
SAAS_DB_ADAPTER=mongodb
SAAS_DB_URL=mongodb://localhost:27017/saas_dev
SAAS_JWT_SECRET=dev-secret-key
SAAS_ENVIRONMENT=development
SAAS_LOG_LEVEL=DEBUG
```

**.env.staging**
```
SAAS_DB_ADAPTER=postgresql
SAAS_DB_URL=postgresql://staging-db/saas_staging
SAAS_JWT_SECRET=<managed by vault>
SAAS_ENVIRONMENT=staging
SAAS_LOG_LEVEL=INFO
```

**.env.production**
```
SAAS_DB_ADAPTER=postgresql
SAAS_DB_URL=postgresql://prod-db-endpoint/saas_prod
SAAS_JWT_SECRET=<managed by vault>
SAAS_ENVIRONMENT=production
SAAS_LOG_LEVEL=WARNING
```

**Load via python-dotenv:**
```python
from dotenv import load_dotenv
load_dotenv('.env.local')  # or .env.staging, .env.production
```

---

## Next Steps

1. **Choose your database adapter** (PostgreSQL recommended for production)
2. **Configure environment variables** using the template above
3. **Set up CI/CD** to test against all adapters (optional but recommended)
4. **Deploy to your infrastructure** (Azure Container Apps, Kubernetes, etc.)
5. **Monitor health** via `/health` endpoint

For more details, see:
- [docs/SCOPE.md](SCOPE.md) — What's implemented
- [docs/database-adapter.md](database-adapter.md) — Adapter architecture
- [CONTRIBUTING.md](../CONTRIBUTING.md) — Development workflow
