# Redis Caching Layer - Quick Reference

## Quick Start

### 1. Initialize Redis Connection

```python
from app.core.config import get_redis

redis_client = get_redis()
```

### 2. Cache Domain Reputation

```python
from app.services.domain_reputation_cache import DomainReputationCache

cache = DomainReputationCache(redis_client)

# Set
await cache.set("example.com", {"score": 95, "is_phishing": False})

# Get
reputation = await cache.get("example.com")

# Delete
await cache.delete("example.com")
```

### 3. Cache Analysis Results

```python
from app.services.analysis_results_cache import AnalysisResultsCache

cache = AnalysisResultsCache(redis_client)

# URL
await cache.set_url_analysis(url, {"is_phishing": False, "confidence": 0.95})
result = await cache.get_url_analysis(url)

# Email
await cache.set_email_analysis(message_id, {"is_phishing": True, "confidence": 0.92})
result = await cache.get_email_analysis(message_id)

# SMS
await cache.set_sms_analysis(sms_hash, {"is_phishing": True, "confidence": 0.88})
result = await cache.get_sms_analysis(sms_hash)
```

### 4. Invalidate Cache

```python
from app.services.cache_invalidation import CacheInvalidationManager

invalidation = CacheInvalidationManager(redis_client)

# By domain
await invalidation.invalidate_by_domain("example.com")

# By prefix
await invalidation.invalidate_by_prefix("domain_reputation")

# Specific types
await invalidation.invalidate_url_analysis(url)
await invalidation.invalidate_email_analysis(message_id)

# All
await invalidation.invalidate_all()
```

## Common Patterns

### Pattern 1: Cache-Aside (Lazy Loading)

```python
async def get_domain_reputation(domain: str):
    # Check cache
    cached = await cache.get(domain)
    if cached:
        return cached
    
    # Query database/API
    reputation = await db.get_reputation(domain)
    
    # Cache result
    await cache.set(domain, reputation)
    
    return reputation
```

### Pattern 2: Batch Operations

```python
# Set multiple
domains_data = {
    "google.com": {"score": 95},
    "phishing.com": {"score": 10},
}
await cache.batch_set(domains_data)

# Get multiple
results = await cache.batch_get(["google.com", "phishing.com"])
```

### Pattern 3: Cache Invalidation on Update

```python
async def update_domain_reputation(domain: str, new_data: dict):
    # Update database
    await db.update_reputation(domain, new_data)
    
    # Invalidate cache
    await cache.delete(domain)
```

### Pattern 4: Health Check

```python
from app.core.config import get_redis_manager

manager = get_redis_manager()
is_healthy = await manager.health_check()

if not is_healthy:
    # Fallback to database
    pass
```

## Cache Key Formats

| Type | Format | Example |
|------|--------|---------|
| Domain Reputation | `domain_reputation:{domain}` | `domain_reputation:example.com` |
| URL Analysis | `analysis:url:{hash}` | `analysis:url:a1b2c3d4e5f6g7h8` |
| Email Analysis | `analysis:email:{id}` | `analysis:email:msg-123` |
| SMS Analysis | `analysis:sms:{hash}` | `analysis:sms:x9y8z7w6v5u4t3s2` |

## Configuration

```bash
# .env
REDIS_URL=redis://localhost:6379/0
CACHE_TTL_HOURS=24
```

## TTL Values

- Domain Reputation: 24 hours
- URL Analysis: 24 hours
- Email Analysis: 24 hours
- SMS Analysis: 24 hours

## Performance

| Operation | Typical Time |
|-----------|--------------|
| Cache Get | <5ms |
| Cache Set | <10ms |
| Cache Delete | <5ms |
| Health Check | <10ms |

## Error Handling

```python
try:
    result = await cache.get(key)
except Exception as e:
    logger.error(f"Cache error: {e}")
    # Fallback to database
    result = await db.query(key)
```

## Monitoring

```python
# Cache statistics
stats = await cache.get_cache_stats()
print(f"Total entries: {stats['total_entries']}")

# Redis info
manager = get_redis_manager()
info = await manager.get_info()
print(f"Memory: {info['used_memory_human']}")
```

## Troubleshooting

| Issue | Solution |
|-------|----------|
| Connection error | Check Redis is running: `redis-cli ping` |
| Cache miss | Verify TTL and invalidation logic |
| Memory issues | Reduce TTL or clear old entries |
| Slow operations | Check Redis performance and network latency |

## Files

- `app/core/redis_manager.py` - Connection manager
- `app/services/domain_reputation_cache.py` - Domain cache
- `app/services/analysis_results_cache.py` - Analysis cache
- `app/services/cache_keys.py` - Key generation
- `app/services/cache_invalidation.py` - Invalidation
- `docs/REDIS_CACHING.md` - Full documentation

## Testing

```bash
# Run cache key tests
pytest tests/test_cache_keys.py -v

# Run Redis cache tests (requires Redis)
pytest tests/test_redis_cache.py -v
```

## Next Steps

1. Integrate caching into detection engines
2. Monitor cache hit rates
3. Optimize TTL values
4. Add cache metrics to monitoring
5. Implement cache warming strategies
