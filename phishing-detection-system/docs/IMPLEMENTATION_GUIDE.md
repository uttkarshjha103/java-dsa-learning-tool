# MongoDB Implementation Guide

## Overview

This guide provides a comprehensive overview of the MongoDB implementation for the Phishing Detection System, including connection management, schema design, and best practices.

## Architecture

### Connection Management

The system uses `MongoDBConnectionManager` to handle all MongoDB connections with built-in connection pooling:

```
┌─────────────────────────────────────────┐
│   FastAPI Application                   │
├─────────────────────────────────────────┤
│   MongoDBConnectionManager              │
│   ├─ Connection Pooling (10-50)         │
│   ├─ Schema Initialization              │
│   ├─ Index Creation                     │
│   └─ Health Checks                      │
├─────────────────────────────────────────┤
│   MongoDB Database                      │
│   ├─ url_analyses                       │
│   ├─ email_analyses                     │
│   ├─ domain_reputation                  │
│   ├─ user_feedback                      │
│   ├─ threat_indicators                  │
│   ├─ phishing_campaigns                 │
│   └─ analysis_cache                     │
└─────────────────────────────────────────┘
```

### Data Flow

```
Detection Request
    ↓
Check Cache (analysis_cache)
    ↓
Run Detection Engines
    ↓
Query Threat Intelligence (threat_indicators)
    ↓
Query Domain Reputation (domain_reputation)
    ↓
Store Result (url_analyses or email_analyses)
    ↓
Cache Result (analysis_cache)
    ↓
Return Response
```

## Implementation Details

### 1. Connection Manager

**File:** `app/core/database.py`

The `MongoDBConnectionManager` class handles:
- Connection pooling with configurable min/max pool sizes
- Automatic schema initialization on connect
- Index creation for all collections
- Health checks and connection verification

**Usage:**
```python
from app.core.database import MongoDBConnectionManager

# Create manager
db_manager = MongoDBConnectionManager(
    url="mongodb://localhost:27017",
    db_name="phishing_detection",
    max_pool_size=50,
    min_pool_size=10,
)

# Connect
db = await db_manager.connect()

# Use database
collection = db["url_analyses"]
result = await collection.find_one({"url": url})

# Health check
is_healthy = await db_manager.health_check()

# Disconnect
await db_manager.disconnect()
```

### 2. Schema Initialization

**File:** `app/core/database.py`

The schema is automatically initialized when connecting:

```python
async def _initialize_schema(self) -> None:
    """Initialize database schema and create indexes."""
    await self._create_url_analyses_collection()
    await self._create_email_analyses_collection()
    await self._create_domain_reputation_collection()
    await self._create_user_feedback_collection()
    await self._create_threat_indicators_collection()
    await self._create_phishing_campaigns_collection()
    await self._create_analysis_cache_collection()
```

Each collection method:
1. Creates the collection if it doesn't exist
2. Defines and creates all indexes
3. Logs the operation

### 3. Migration System

**File:** `app/core/migrations.py`

The `MigrationManager` tracks schema versions and runs migrations:

```python
from app.core.migrations import MigrationManager

migration_manager = MigrationManager(db)
await migration_manager.run_migrations()
```

**Migration Tracking:**
- Migrations are stored in `schema_migrations` collection
- Each migration records: version, name, description, execution time
- Migrations run automatically on application startup

**Adding New Migrations:**
```python
async def _migration_v3(self) -> None:
    """Migration v3: Add new collection."""
    collection_name = "new_collection"
    
    if collection_name not in await self.db.list_collection_names():
        await self.db.create_collection(collection_name)
        
        # Create indexes
        indexes = [
            IndexModel([("field", ASCENDING)], name="idx_field"),
        ]
        collection = self.db[collection_name]
        await collection.create_indexes(indexes)
```

### 4. Database Initialization

**File:** `app/core/migrations.py`

The `DatabaseInitializer` sets up initial data:

```python
from app.core.migrations import DatabaseInitializer

initializer = DatabaseInitializer(db)
await initializer.full_initialization()
```

**Initialization Steps:**
1. Initialize threat feed tracking
2. Load sample legitimate domains
3. Set up initial configuration

### 5. Application Integration

**File:** `app/main.py`

The application automatically initializes the database on startup:

```python
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan context manager."""
    # Startup
    db_manager = MongoDBConnectionManager(
        url=settings.MONGODB_URL,
        db_name=settings.MONGODB_DB_NAME,
    )
    db = await db_manager.connect()
    set_mongodb_manager(db_manager)
    
    yield
    
    # Shutdown
    await db_manager.disconnect()
```

## Collections Reference

### url_analyses

**Purpose:** Store URL analysis results

**Schema:**
```python
{
    "_id": ObjectId,
    "url": str,  # unique
    "domain": str,
    "is_phishing": bool,
    "confidence": float,  # 0-1
    "risk_score": float,  # 0-100
    "domain_age": int,
    "ssl_valid": bool,
    "redirect_chains": int,
    "suspicious_characters": [str],
    "threat_intel_matches": [str],
    "analysis_time_ms": int,
    "timestamp": datetime,
}
```

**Indexes:**
- `idx_url` (unique): Fast URL lookup
- `idx_domain`: Query by domain
- `idx_is_phishing`: Filter by verdict
- `idx_timestamp`: Sort by recency
- `idx_risk_score`: Sort by risk
- `idx_url_timestamp`: Combined query
- `idx_domain_timestamp`: Domain history

**Example Queries:**
```python
# Find phishing URLs
phishing = await collection.find({
    "is_phishing": True,
    "timestamp": {"$gte": yesterday}
}).to_list(100)

# Get URL analysis
result = await collection.find_one({"url": url})

# Find high-risk URLs
high_risk = await collection.find({
    "risk_score": {"$gt": 70}
}).sort("risk_score", -1).to_list(50)
```

### email_analyses

**Purpose:** Store email analysis results

**Schema:**
```python
{
    "_id": ObjectId,
    "message_id": str,  # unique
    "sender": str,
    "sender_domain": str,
    "recipients": [str],
    "subject": str,
    "is_phishing": bool,
    "confidence": float,  # 0-1
    "suspicious_urls": [str],
    "suspicious_patterns": [str],
    "sender_spoofing_detected": bool,
    "analysis_time_ms": int,
    "timestamp": datetime,
}
```

**Indexes:**
- `idx_message_id` (unique): Fast message lookup
- `idx_sender`: Query by sender
- `idx_sender_domain`: Query by domain
- `idx_is_phishing`: Filter by verdict
- `idx_timestamp`: Sort by recency
- `idx_sender_timestamp`: Sender history
- `idx_sender_domain_timestamp`: Domain history

**Example Queries:**
```python
# Find phishing emails from domain
phishing = await collection.find({
    "sender_domain": "attacker.com",
    "is_phishing": True
}).sort("timestamp", -1).to_list(50)

# Get email analysis
result = await collection.find_one({"message_id": msg_id})
```

### domain_reputation

**Purpose:** Cache domain reputation scores (24-hour TTL)

**Schema:**
```python
{
    "_id": ObjectId,
    "domain": str,  # unique
    "score": float,  # 0-100
    "is_phishing": bool,
    "threat_count": int,
    "sources": [str],
    "last_updated": datetime,
}
```

**Indexes:**
- `idx_domain` (unique): Fast lookup
- `idx_score`: Sort by reputation
- `idx_is_phishing`: Filter by verdict
- `idx_last_updated`: Sort by freshness
- `idx_ttl`: TTL index (24 hours)

**Example Queries:**
```python
# Get domain reputation
reputation = await collection.find_one({"domain": domain})

# Find suspicious domains
suspicious = await collection.find({
    "score": {"$lt": 50}
}).sort("score", 1).to_list(100)
```

### user_feedback

**Purpose:** Store user feedback for model training

**Schema:**
```python
{
    "_id": ObjectId,
    "scan_id": str,
    "user_id": str,
    "user_verdict": bool,
    "confidence": float,  # 0-1
    "reason": str,
    "original_verdict": str,
    "timestamp": datetime,
}
```

**Indexes:**
- `idx_scan_id`: Query by scan
- `idx_user_id`: Query by user
- `idx_user_verdict`: Filter by verdict
- `idx_timestamp`: Sort by recency
- `idx_user_timestamp`: User history
- `idx_scan_user` (unique): Prevent duplicates

**Example Queries:**
```python
# Get feedback for model training
feedback = await collection.find({
    "user_verdict": {"$ne": None}
}).sort("timestamp", -1).to_list(1000)

# Get user feedback
user_feedback = await collection.find({
    "user_id": user_id
}).sort("timestamp", -1).to_list(50)
```

### threat_indicators

**Purpose:** Store threat intelligence indicators (30-day TTL)

**Schema:**
```python
{
    "_id": ObjectId,
    "indicator": str,  # unique
    "indicator_type": str,  # domain, url, ip, hash, email
    "source": str,  # misp, otx, internal
    "confidence": float,  # 0-1
    "description": str,
    "tags": [str],
    "timestamp": datetime,
}
```

**Indexes:**
- `idx_indicator` (unique): Fast lookup
- `idx_indicator_type`: Filter by type
- `idx_source`: Filter by source
- `idx_confidence`: Sort by confidence
- `idx_timestamp`: Sort by recency
- `idx_ttl`: TTL index (30 days)
- `idx_type_source`: Combined query

**Example Queries:**
```python
# Find threat indicators
threats = await collection.find({
    "indicator_type": "domain",
    "source": "misp"
}).sort("confidence", -1).to_list(100)

# Check if indicator exists
threat = await collection.find_one({"indicator": indicator})
```

### phishing_campaigns

**Purpose:** Store detected phishing campaigns

**Schema:**
```python
{
    "_id": ObjectId,
    "campaign_id": str,  # unique
    "domains": [str],
    "detected_at": datetime,
    "status": str,  # active, contained, archived
    "confidence": float,  # 0-1
    "target_industry": str,
    "target_brands": [str],
    "expansion_prediction": [str],
    "threat_level": str,  # low, medium, high, critical
}
```

**Indexes:**
- `idx_campaign_id` (unique): Fast lookup
- `idx_domains`: Query by domain
- `idx_detected_at`: Sort by detection time
- `idx_status`: Filter by status
- `idx_confidence`: Sort by confidence
- `idx_status_detected`: Combined query

**Example Queries:**
```python
# Find active campaigns
active = await collection.find({
    "status": "active"
}).sort("confidence", -1).to_list(50)

# Find campaigns by domain
campaigns = await collection.find({
    "domains": domain
}).to_list(10)
```

### analysis_cache

**Purpose:** Temporary cache for recent analysis results (24-hour TTL)

**Schema:**
```python
{
    "_id": ObjectId,
    "cache_key": str,  # unique
    "result": dict,
    "created_at": datetime,
}
```

**Cache Key Format:**
- URL: `url:{url}`
- Domain: `domain:{domain}`
- Email: `email:{message_id}`

**Indexes:**
- `idx_cache_key` (unique): Fast lookup
- `idx_created_at`: Sort by creation time
- `idx_ttl`: TTL index (24 hours)

**Example Queries:**
```python
# Get cached result
cached = await collection.find_one({
    "cache_key": f"url:{url}"
})

# Store cached result
await collection.insert_one({
    "cache_key": f"url:{url}",
    "result": result,
    "created_at": datetime.utcnow(),
})
```

## Performance Optimization

### Query Optimization

1. **Always use indexes:**
   ```python
   # Good: Uses index
   result = await collection.find_one({"url": url})
   
   # Bad: Full collection scan
   result = await collection.find_one({"risk_score": {"$gt": 50}})
   ```

2. **Project only needed fields:**
   ```python
   # Good: Only get needed fields
   result = await collection.find_one(
       {"url": url},
       {"_id": 0, "verdict": 1, "confidence": 1}
   )
   
   # Bad: Get all fields
   result = await collection.find_one({"url": url})
   ```

3. **Limit results:**
   ```python
   # Good: Limit results
   results = await collection.find({...}).limit(100).to_list(100)
   
   # Bad: Get all results
   results = await collection.find({...}).to_list(None)
   ```

### Connection Pool Tuning

For high-load scenarios, increase pool size:

```python
db_manager = MongoDBConnectionManager(
    url=settings.MONGODB_URL,
    db_name=settings.MONGODB_DB_NAME,
    max_pool_size=100,  # Increase for more concurrent requests
    min_pool_size=30,
)
```

### Caching Strategy

1. **Redis Cache:** Domain reputation (24-hour TTL)
2. **MongoDB Cache:** Recent analysis results (24-hour TTL)
3. **In-Memory Cache:** Detection engine results (request-level)

## Error Handling

### Connection Errors

```python
try:
    db = await db_manager.connect()
except RuntimeError as e:
    logger.error(f"Failed to connect: {e}")
    # Implement fallback or retry logic
```

### Query Errors

```python
try:
    result = await collection.find_one({"url": url})
except Exception as e:
    logger.error(f"Query failed: {e}")
    # Return cached result or default value
```

### Duplicate Key Errors

```python
from pymongo.errors import DuplicateKeyError

try:
    await collection.insert_one(document)
except DuplicateKeyError:
    # Update existing document instead
    await collection.update_one(
        {"_id": document["_id"]},
        {"$set": document}
    )
```

## Monitoring

### Health Checks

```python
# Check database connection
is_healthy = await db_manager.health_check()

# Check collection stats
stats = await collection.stats()
print(f"Document count: {stats['count']}")
print(f"Average document size: {stats['avgObjSize']}")
```

### Performance Metrics

```python
# Query latency
import time

start = time.time()
result = await collection.find_one({"url": url})
latency = (time.time() - start) * 1000
print(f"Query latency: {latency}ms")
```

## Testing

### Unit Tests

Run tests with pytest:

```bash
# Run all tests
pytest tests/test_database.py

# Run specific test
pytest tests/test_database.py::test_mongodb_connection

# Run with coverage
pytest tests/test_database.py --cov=app.core.database
```

### Integration Tests

Test with real MongoDB:

```bash
# Start MongoDB
docker-compose up -d mongodb

# Run tests
pytest tests/test_database.py -v

# Stop MongoDB
docker-compose down
```

## Troubleshooting

### Connection Issues

**Problem:** "Connection refused"

**Solution:**
1. Verify MongoDB is running: `mongosh`
2. Check connection URL
3. Verify firewall allows port 27017

### Slow Queries

**Problem:** Queries taking >50ms

**Solution:**
1. Check index usage: `db.collection.aggregate([{ $indexStats: {} }])`
2. Analyze query plan: `db.collection.find(...).explain("executionStats")`
3. Add missing indexes

### Connection Pool Exhaustion

**Problem:** "Connection pool exhausted"

**Solution:**
1. Increase max pool size
2. Check for connection leaks
3. Monitor active connections

## References

- [Database Schema Documentation](./DATABASE_SCHEMA.md)
- [Database Setup Guide](./DATABASE_SETUP.md)
- [MongoDB Documentation](https://docs.mongodb.com/)
- [Motor Documentation](https://motor.readthedocs.io/)
