# MongoDB Quick Reference Guide

## Quick Start

### Initialize Database
```bash
python scripts/init_db.py
```

### Connect in Code
```python
from app.core.database import MongoDBConnectionManager

db_manager = MongoDBConnectionManager(
    url="mongodb://localhost:27017",
    db_name="phishing_detection",
)
db = await db_manager.connect()
```

### Get Database Instance
```python
from app.core.config import get_mongodb_db

db = get_mongodb_db()
collection = db["url_analyses"]
```

## Common Operations

### Insert Document
```python
await collection.insert_one({
    "url": "https://example.com",
    "domain": "example.com",
    "is_phishing": False,
    "confidence": 0.95,
    "risk_score": 5.0,
    "analysis_time_ms": 45,
    "timestamp": datetime.utcnow(),
})
```

### Find One Document
```python
result = await collection.find_one({"url": url})
```

### Find Multiple Documents
```python
results = await collection.find({
    "is_phishing": True,
    "timestamp": {"$gte": yesterday}
}).sort("timestamp", -1).to_list(100)
```

### Update Document
```python
await collection.update_one(
    {"url": url},
    {"$set": {"confidence": 0.99}}
)
```

### Delete Document
```python
await collection.delete_one({"url": url})
```

### Count Documents
```python
count = await collection.count_documents({"is_phishing": True})
```

## Collections Quick Reference

### url_analyses
```python
# Find phishing URLs
phishing = await db["url_analyses"].find({
    "is_phishing": True
}).to_list(100)

# Get URL analysis
result = await db["url_analyses"].find_one({"url": url})

# Find high-risk URLs
high_risk = await db["url_analyses"].find({
    "risk_score": {"$gt": 70}
}).sort("risk_score", -1).to_list(50)
```

### email_analyses
```python
# Find phishing emails
phishing = await db["email_analyses"].find({
    "is_phishing": True
}).to_list(100)

# Get email analysis
result = await db["email_analyses"].find_one({"message_id": msg_id})

# Find emails from domain
emails = await db["email_analyses"].find({
    "sender_domain": "attacker.com"
}).to_list(50)
```

### domain_reputation
```python
# Get domain reputation
reputation = await db["domain_reputation"].find_one({
    "domain": domain
})

# Find suspicious domains
suspicious = await db["domain_reputation"].find({
    "score": {"$lt": 50}
}).to_list(100)
```

### user_feedback
```python
# Get feedback for model training
feedback = await db["user_feedback"].find({
    "user_verdict": {"$ne": None}
}).sort("timestamp", -1).to_list(1000)

# Get user feedback
user_feedback = await db["user_feedback"].find({
    "user_id": user_id
}).to_list(50)
```

### threat_indicators
```python
# Find threat indicators
threats = await db["threat_indicators"].find({
    "indicator_type": "domain",
    "source": "misp"
}).sort("confidence", -1).to_list(100)

# Check if indicator exists
threat = await db["threat_indicators"].find_one({
    "indicator": indicator
})
```

### phishing_campaigns
```python
# Find active campaigns
active = await db["phishing_campaigns"].find({
    "status": "active"
}).sort("confidence", -1).to_list(50)

# Find campaigns by domain
campaigns = await db["phishing_campaigns"].find({
    "domains": domain
}).to_list(10)
```

### analysis_cache
```python
# Get cached result
cached = await db["analysis_cache"].find_one({
    "cache_key": f"url:{url}"
})

# Store cached result
await db["analysis_cache"].insert_one({
    "cache_key": f"url:{url}",
    "result": result,
    "created_at": datetime.utcnow(),
})
```

## Query Operators

### Comparison
```python
{"field": {"$eq": value}}      # Equal
{"field": {"$ne": value}}      # Not equal
{"field": {"$gt": value}}      # Greater than
{"field": {"$gte": value}}     # Greater than or equal
{"field": {"$lt": value}}      # Less than
{"field": {"$lte": value}}     # Less than or equal
{"field": {"$in": [v1, v2]}}   # In array
{"field": {"$nin": [v1, v2]}}  # Not in array
```

### Logical
```python
{"$and": [condition1, condition2]}
{"$or": [condition1, condition2]}
{"$not": condition}
{"$nor": [condition1, condition2]}
```

### Array
```python
{"field": {"$all": [v1, v2]}}      # All values
{"field": {"$elemMatch": {...}}}   # Element match
{"field": {"$size": 3}}            # Array size
```

### String
```python
{"field": {"$regex": "pattern"}}   # Regex match
```

## Sorting and Limiting

```python
# Sort ascending
.sort("field", 1)

# Sort descending
.sort("field", -1)

# Multiple sorts
.sort([("field1", 1), ("field2", -1)])

# Limit results
.limit(100)

# Skip results
.skip(50)

# Combine
.sort("timestamp", -1).skip(50).limit(100)
```

## Projection

```python
# Include fields
{"_id": 0, "url": 1, "verdict": 1}

# Exclude fields
{"_id": 0, "sensitive_field": 0}
```

## Aggregation Pipeline

```python
# Count by field
await collection.aggregate([
    {"$group": {"_id": "$is_phishing", "count": {"$sum": 1}}}
]).to_list(None)

# Match and group
await collection.aggregate([
    {"$match": {"timestamp": {"$gte": yesterday}}},
    {"$group": {"_id": "$domain", "count": {"$sum": 1}}},
    {"$sort": {"count": -1}},
    {"$limit": 10}
]).to_list(None)
```

## Error Handling

```python
from pymongo.errors import DuplicateKeyError

try:
    await collection.insert_one(document)
except DuplicateKeyError:
    # Handle duplicate key error
    await collection.update_one(
        {"_id": document["_id"]},
        {"$set": document}
    )
except Exception as e:
    logger.error(f"Database error: {e}")
```

## Performance Tips

1. **Use indexes:** Always query on indexed fields
2. **Project fields:** Only select needed fields
3. **Limit results:** Use `.limit()` to reduce data transfer
4. **Batch operations:** Use bulk operations for multiple writes
5. **Connection pooling:** Configured automatically (10-50 connections)

## Monitoring

### Health Check
```python
db_manager = get_mongodb()
is_healthy = await db_manager.health_check()
```

### Collection Stats
```python
stats = await collection.stats()
print(f"Document count: {stats['count']}")
print(f"Average document size: {stats['avgObjSize']}")
```

### Index Stats
```python
indexes = await collection.aggregate([
    {"$indexStats": {}}
]).to_list(None)
```

## Troubleshooting

### Connection Issues
```bash
# Check MongoDB is running
mongosh

# Check connection string
echo $MONGODB_URL

# View logs
docker-compose logs mongodb
```

### Slow Queries
```javascript
// Analyze query plan
db.collection.find({...}).explain("executionStats")

// Check index usage
db.collection.aggregate([{ $indexStats: {} }])
```

### Duplicate Key Errors
```python
# Use upsert instead of insert
await collection.update_one(
    {"url": url},
    {"$set": document},
    upsert=True
)
```

## Environment Variables

```env
MONGODB_URL=mongodb://localhost:27017
MONGODB_DB_NAME=phishing_detection
MONGODB_TIMEOUT=5000
```

## Docker Commands

```bash
# Start MongoDB
docker-compose up -d mongodb

# Stop MongoDB
docker-compose down

# View logs
docker-compose logs -f mongodb

# Connect to MongoDB
docker-compose exec mongodb mongosh
```

## Useful Links

- [MongoDB Documentation](https://docs.mongodb.com/)
- [Motor Documentation](https://motor.readthedocs.io/)
- [PyMongo Documentation](https://pymongo.readthedocs.io/)
- [Database Schema](./DATABASE_SCHEMA.md)
- [Setup Guide](./DATABASE_SETUP.md)
- [Implementation Guide](./IMPLEMENTATION_GUIDE.md)
