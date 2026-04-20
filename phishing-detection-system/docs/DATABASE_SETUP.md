# MongoDB Database Setup Guide

## Quick Start

### Prerequisites

- MongoDB 7.0 or higher
- Python 3.9+
- Docker (optional, for containerized MongoDB)

### Local Development Setup

#### Option 1: Using Docker Compose (Recommended)

The project includes a `docker-compose.yml` that sets up MongoDB and Redis:

```bash
# Start MongoDB and Redis
docker-compose up -d

# Verify services are running
docker-compose ps

# View logs
docker-compose logs -f mongodb
```

#### Option 2: Manual MongoDB Installation

**macOS (using Homebrew):**
```bash
brew tap mongodb/brew
brew install mongodb-community
brew services start mongodb-community
```

**Ubuntu/Debian:**
```bash
sudo apt-get install -y mongodb
sudo systemctl start mongodb
```

**Windows:**
Download and install from [MongoDB Community Download](https://www.mongodb.com/try/download/community)

### Initialize Database

After MongoDB is running, initialize the database schema:

```bash
# Install dependencies
pip install -r requirements.txt

# Run database initialization
python scripts/init_db.py
```

This script will:
1. Connect to MongoDB
2. Create all collections
3. Create all indexes
4. Run migrations
5. Initialize sample data
6. Verify connection health

### Verify Setup

```bash
# Connect to MongoDB shell
mongosh

# List databases
show dbs

# Use phishing_detection database
use phishing_detection

# List collections
show collections

# Check collection stats
db.url_analyses.stats()
db.email_analyses.stats()
db.domain_reputation.stats()
db.user_feedback.stats()
db.threat_indicators.stats()
db.phishing_campaigns.stats()
db.analysis_cache.stats()
```

---

## Configuration

### Environment Variables

Create a `.env` file in the project root:

```env
# MongoDB Configuration
MONGODB_URL=mongodb://localhost:27017
MONGODB_DB_NAME=phishing_detection
MONGODB_TIMEOUT=5000

# Redis Configuration
REDIS_URL=redis://localhost:6379/0
REDIS_TIMEOUT=5

# Application Settings
ENVIRONMENT=development
DEBUG=True
LOG_LEVEL=INFO
```

### Connection Pooling

The `MongoDBConnectionManager` automatically configures connection pooling:

- **Min Pool Size:** 10 connections
- **Max Pool Size:** 50 connections
- **Server Selection Timeout:** 5 seconds
- **Connection Timeout:** 10 seconds

To customize pool settings, modify `app/core/database.py`:

```python
db_manager = MongoDBConnectionManager(
    url=settings.MONGODB_URL,
    db_name=settings.MONGODB_DB_NAME,
    max_pool_size=100,  # Increase for high-load scenarios
    min_pool_size=20,
)
```

---

## Collections Overview

### 1. url_analyses
Stores URL analysis results with detection verdicts.

**Key Fields:**
- `url`: The analyzed URL (unique)
- `domain`: Extracted domain
- `is_phishing`: Detection verdict
- `confidence`: Confidence score (0-1)
- `risk_score`: Risk score (0-100)
- `timestamp`: Analysis timestamp

**Typical Query:**
```python
# Find phishing URLs from last 24 hours
from datetime import datetime, timedelta

collection = db.url_analyses
yesterday = datetime.utcnow() - timedelta(days=1)

phishing_urls = await collection.find({
    "is_phishing": True,
    "timestamp": {"$gte": yesterday}
}).to_list(length=100)
```

### 2. email_analyses
Stores email analysis results for audit and learning.

**Key Fields:**
- `message_id`: Unique email identifier
- `sender`: Sender email address
- `sender_domain`: Sender domain
- `is_phishing`: Detection verdict
- `suspicious_urls`: URLs found in email
- `suspicious_patterns`: Detected phishing patterns

**Typical Query:**
```python
# Find phishing emails from specific domain
collection = db.email_analyses

phishing_emails = await collection.find({
    "sender_domain": "attacker.com",
    "is_phishing": True
}).sort("timestamp", -1).to_list(length=50)
```

### 3. domain_reputation
Caches domain reputation scores with 24-hour TTL.

**Key Fields:**
- `domain`: Domain name (unique)
- `score`: Reputation score (0-100)
- `is_phishing`: Phishing verdict
- `threat_count`: Number of threats detected
- `sources`: Threat intelligence sources
- `last_updated`: Last update timestamp

**Typical Query:**
```python
# Get domain reputation
collection = db.domain_reputation

reputation = await collection.find_one({"domain": "example.com"})
if reputation:
    print(f"Reputation score: {reputation['score']}")
```

### 4. user_feedback
Stores user feedback for model training.

**Key Fields:**
- `scan_id`: Reference to original scan
- `user_id`: User who provided feedback
- `user_verdict`: User's verdict (true/false)
- `confidence`: User's confidence (0-1)
- `reason`: Feedback reason
- `timestamp`: Feedback timestamp

**Typical Query:**
```python
# Get feedback for model training
collection = db.user_feedback

feedback = await collection.find({
    "user_verdict": {"$ne": None}
}).sort("timestamp", -1).to_list(length=1000)
```

### 5. threat_indicators
Stores threat intelligence indicators with 30-day TTL.

**Key Fields:**
- `indicator`: The threat indicator (unique)
- `indicator_type`: Type (domain, url, ip, hash, email)
- `source`: Source (misp, otx, internal)
- `confidence`: Confidence score (0-1)
- `description`: Threat description
- `tags`: Associated tags
- `timestamp`: Indicator timestamp

**Typical Query:**
```python
# Find threat indicators by type
collection = db.threat_indicators

domains = await collection.find({
    "indicator_type": "domain",
    "source": "misp"
}).sort("confidence", -1).to_list(length=100)
```

### 6. phishing_campaigns
Stores detected phishing campaigns and domain clusters.

**Key Fields:**
- `campaign_id`: Unique campaign identifier
- `domains`: List of related domains
- `detected_at`: Detection timestamp
- `status`: Campaign status (active, contained, archived)
- `confidence`: Campaign confidence score
- `target_industry`: Target industry
- `target_brands`: Target brands

**Typical Query:**
```python
# Find active campaigns
collection = db.phishing_campaigns

active_campaigns = await collection.find({
    "status": "active"
}).sort("confidence", -1).to_list(length=50)
```

### 7. analysis_cache
Temporary cache for recent analysis results with 24-hour TTL.

**Key Fields:**
- `cache_key`: Cache key (unique)
- `result`: Cached analysis result
- `created_at`: Creation timestamp

**Typical Query:**
```python
# Get cached result
collection = db.analysis_cache

cached = await collection.find_one({
    "cache_key": f"url:{url}"
})
```

---

## Performance Tuning

### Index Optimization

Check index usage:
```javascript
db.url_analyses.aggregate([{ $indexStats: {} }])
```

Analyze query performance:
```javascript
db.url_analyses.find({
  domain: "example.com",
  is_phishing: true
}).explain("executionStats")
```

### Query Optimization Tips

1. **Use Indexes:** Always query on indexed fields
2. **Limit Results:** Use `.limit()` to reduce data transfer
3. **Project Fields:** Use `.project()` to select only needed fields
4. **Batch Operations:** Use bulk operations for multiple writes

Example optimized query:
```python
# Good: Uses indexes, limits results, projects fields
collection = db.url_analyses
result = await collection.find_one(
    {"url": url},
    {"_id": 0, "verdict": 1, "confidence": 1}
)

# Bad: Scans all documents
result = await collection.find_one(
    {"risk_score": {"$gt": 50}}
)
```

### Connection Pool Tuning

For high-load scenarios:
```python
db_manager = MongoDBConnectionManager(
    url=settings.MONGODB_URL,
    db_name=settings.MONGODB_DB_NAME,
    max_pool_size=100,  # Increase for more concurrent requests
    min_pool_size=30,
)
```

Monitor pool usage:
```python
# In your monitoring code
client = db_manager.client
pool_stats = client._topology._server_descriptions()
```

---

## Backup & Recovery

### Automated Backups

Set up automated backups using MongoDB Atlas or your cloud provider:

```bash
# Manual backup using mongodump
mongodump --uri="mongodb://localhost:27017" --out=./backup

# Restore from backup
mongorestore --uri="mongodb://localhost:27017" ./backup
```

### Backup Strategy

- **Frequency:** Daily incremental backups
- **Retention:** 30 days
- **Location:** Separate storage (S3, GCS, etc.)
- **Encryption:** AES-256 at rest

### Recovery Procedures

**Point-in-Time Recovery:**
```bash
# Restore to specific timestamp
mongorestore --uri="mongodb://localhost:27017" \
  --oplogReplay \
  --oplogFile=oplog.bson \
  ./backup
```

**Collection-Level Recovery:**
```bash
# Restore specific collection
mongorestore --uri="mongodb://localhost:27017" \
  --nsInclude="phishing_detection.url_analyses" \
  ./backup
```

---

## Monitoring

### Health Checks

The application includes health check endpoints:

```python
# In your monitoring code
db_manager = get_mongodb()
is_healthy = await db_manager.health_check()
```

### Key Metrics to Monitor

1. **Query Latency:** p50, p95, p99
2. **Connection Pool:** Active/idle connections
3. **Disk Usage:** Collection sizes
4. **Index Usage:** Index hit rates
5. **Replication Lag:** Secondary replica lag

### Monitoring Tools

- **MongoDB Atlas:** Built-in monitoring dashboard
- **Prometheus:** Export metrics using `prometheus-client`
- **Grafana:** Visualize metrics
- **CloudWatch:** AWS monitoring

Example Prometheus metrics:
```python
from prometheus_client import Histogram, Counter

query_latency = Histogram('mongodb_query_latency_ms', 'Query latency')
query_errors = Counter('mongodb_query_errors', 'Query errors')

@query_latency.time()
async def query_with_metrics():
    try:
        result = await collection.find_one(...)
    except Exception:
        query_errors.inc()
        raise
```

---

## Troubleshooting

### Connection Issues

**Problem:** "MongoDB not connected"

**Solution:**
1. Verify MongoDB is running: `mongosh`
2. Check connection URL in `.env`
3. Verify firewall allows port 27017
4. Check MongoDB logs: `tail -f /var/log/mongodb/mongod.log`

### Slow Queries

**Problem:** Queries taking >50ms

**Solution:**
1. Check index usage: `db.collection.aggregate([{ $indexStats: {} }])`
2. Analyze query plan: `db.collection.find(...).explain("executionStats")`
3. Add missing indexes if needed
4. Optimize query logic

### Connection Pool Exhaustion

**Problem:** "Connection pool exhausted"

**Solution:**
1. Increase max pool size
2. Check for connection leaks in application
3. Monitor active connections: `db.serverStatus().connections`
4. Reduce query timeout

### Disk Space Issues

**Problem:** "Disk space low"

**Solution:**
1. Check collection sizes: `db.collection.stats()`
2. Remove old data based on retention policy
3. Compact collections: `db.collection.compact()`
4. Archive old data to separate storage

---

## Production Deployment

### MongoDB Atlas (Recommended)

1. Create cluster on MongoDB Atlas
2. Configure IP whitelist
3. Create database user
4. Update connection string in `.env`
5. Enable automated backups
6. Set up monitoring alerts

### Self-Hosted MongoDB

1. Install MongoDB on production server
2. Configure authentication
3. Enable encryption at rest
4. Set up replication (3-node replica set)
5. Configure automated backups
6. Set up monitoring

### Connection String Examples

**Local Development:**
```
mongodb://localhost:27017
```

**MongoDB Atlas:**
```
mongodb+srv://username:password@cluster.mongodb.net/phishing_detection
```

**Self-Hosted with Authentication:**
```
mongodb://username:password@host1:27017,host2:27017,host3:27017/phishing_detection?replicaSet=rs0
```

---

## References

- [MongoDB Documentation](https://docs.mongodb.com/)
- [Motor (Async MongoDB Driver)](https://motor.readthedocs.io/)
- [PyMongo Documentation](https://pymongo.readthedocs.io/)
- [MongoDB Atlas](https://www.mongodb.com/cloud/atlas)
- [Database Schema Documentation](./DATABASE_SCHEMA.md)
