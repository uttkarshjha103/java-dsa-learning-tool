# Redis Caching Layer - Implementation Guide

## Overview

This document describes the Redis caching layer implementation for the Phishing Detection System. The caching layer provides high-performance caching for domain reputation scores and analysis results with configurable TTL, connection pooling, and cache invalidation strategies.

## Architecture

### Components

1. **Redis Connection Manager** (`app/core/redis_manager.py`)
   - Manages Redis connections with connection pooling
   - Provides health checks and connection lifecycle management
   - Handles connection errors and retries

2. **Domain Reputation Cache** (`app/services/domain_reputation_cache.py`)
   - Caches domain reputation scores with 24-hour TTL
   - Supports batch operations for bulk caching
   - Provides cache statistics and invalidation

3. **Analysis Results Cache** (`app/services/analysis_results_cache.py`)
   - Caches URL, email, and SMS analysis results
   - Supports separate caching for each analysis type
   - Provides cache statistics and invalidation

4. **Cache Key Generator** (`app/services/cache_keys.py`)
   - Generates consistent cache keys for all data types
   - Supports pattern-based key matching
   - Provides hash-based key generation for long values

5. **Cache Invalidation Manager** (`app/services/cache_invalidation.py`)
   - Manages cache invalidation strategies
   - Supports TTL-based, pattern-based, and manual invalidation
   - Provides expiration management utilities

## Configuration

### Environment Variables

```bash
# Redis connection
REDIS_URL=redis://localhost:6379/0

# Cache TTL (in hours)
CACHE_TTL_HOURS=24
```

### Connection Pool Settings

```python
RedisConnectionManager(
    url="redis://localhost:6379/0",
    max_connections=50,           # Maximum pool size
    socket_timeout=5,             # Socket timeout in seconds
    socket_connect_timeout=5,     # Connection timeout in seconds
    socket_keepalive=True,        # Enable TCP keepalive
    retry_on_timeout=True,        # Retry on timeout
)
```

## Usage Examples

### Domain Reputation Cache

```python
from app.core.config import get_redis
from app.services.domain_reputation_cache import DomainReputationCache

# Initialize cache
redis_client = get_redis()
cache = DomainReputationCache(redis_client)

# Set domain reputation
reputation_data = {
    "domain": "example.com",
    "score": 95,
    "is_phishing": False,
    "threat_count": 0,
    "sources": ["google", "microsoft"],
}
await cache.set("example.com", reputation_data)

# Get domain reputation
reputation = await cache.get("example.com")
if reputation:
    print(f"Domain score: {reputation['score']}")

# Check if domain exists in cache
exists = await cache.exists("example.com")

# Get remaining TTL
ttl = await cache.get_ttl("example.com")

# Delete from cache
await cache.delete("example.com")

# Batch operations
domains_data = {
    "google.com": {"score": 95, "is_phishing": False},
    "phishing.com": {"score": 10, "is_phishing": True},
}
await cache.batch_set(domains_data)

results = await cache.batch_get(["google.com", "phishing.com"])

# Get cache statistics
stats = await cache.get_cache_stats()
print(f"Total cached domains: {stats['total_entries']}")
```

### Analysis Results Cache

```python
from app.core.config import get_redis
from app.services.analysis_results_cache import AnalysisResultsCache

# Initialize cache
redis_client = get_redis()
cache = AnalysisResultsCache(redis_client)

# Cache URL analysis
url = "https://example.com/login"
analysis_result = {
    "url": url,
    "is_phishing": False,
    "confidence": 0.95,
    "risk_score": 5.0,
    "analysis_time_ms": 45,
}
await cache.set_url_analysis(url, analysis_result)

# Retrieve URL analysis
cached = await cache.get_url_analysis(url)

# Cache email analysis
message_id = "msg-123"
email_result = {
    "message_id": message_id,
    "is_phishing": True,
    "confidence": 0.92,
    "suspicious_patterns": ["urgent", "verify account"],
}
await cache.set_email_analysis(message_id, email_result)

# Cache SMS analysis
sms_content = "Click here to verify your account"
sms_result = {
    "is_phishing": True,
    "confidence": 0.88,
}
await cache.set_sms_analysis(sms_content, sms_result)

# Get cache statistics
stats = await cache.get_cache_stats()
print(f"URL analyses cached: {stats['by_type']['url']}")
print(f"Email analyses cached: {stats['by_type']['email']}")
print(f"SMS analyses cached: {stats['by_type']['sms']}")
```

### Cache Key Generation

```python
from app.services.cache_keys import CacheKeyGenerator

# Generate cache keys
domain_key = CacheKeyGenerator.domain_reputation("example.com")
url_key = CacheKeyGenerator.url_analysis("https://example.com")
email_key = CacheKeyGenerator.email_analysis("msg-123")
threat_key = CacheKeyGenerator.threat_indicator("phishing.com", "domain")

# Generate patterns for matching
domain_pattern = CacheKeyGenerator.pattern_for_domain("example.com")
prefix_pattern = CacheKeyGenerator.pattern_for_prefix("domain_reputation")

# Hash values for cache keys
hash_value = CacheKeyGenerator.hash_value("long_value", length=16)
```

### Cache Invalidation

```python
from app.core.config import get_redis
from app.services.cache_invalidation import CacheInvalidationManager

# Initialize invalidation manager
redis_client = get_redis()
invalidation = CacheInvalidationManager(redis_client)

# Invalidate by domain
deleted = await invalidation.invalidate_by_domain("example.com")

# Invalidate by prefix
deleted = await invalidation.invalidate_by_prefix("domain_reputation")

# Invalidate specific analysis types
await invalidation.invalidate_url_analysis("https://example.com")
await invalidation.invalidate_email_analysis("msg-123")
await invalidation.invalidate_sms_analysis("sms_content")

# Invalidate threat indicators
await invalidation.invalidate_threat_indicator("phishing.com", "domain")

# Invalidate campaigns
await invalidation.invalidate_campaign("campaign-123")

# Invalidate all analysis results
deleted = await invalidation.invalidate_all_analysis_results()

# Set expiration for a key
await invalidation.set_expiration("cache_key", 3600)  # 1 hour

# Get remaining expiration
ttl = await invalidation.get_expiration("cache_key")

# Extend expiration
await invalidation.extend_expiration("cache_key", 1800)  # Add 30 minutes

# Clear all cache
await invalidation.invalidate_all()
```

## Cache Key Formats

### Domain Reputation
```
domain_reputation:{domain}
Example: domain_reputation:example.com
```

### URL Analysis
```
analysis:url:{url_hash}
Example: analysis:url:a1b2c3d4e5f6g7h8
```

### Email Analysis
```
analysis:email:{message_id}
Example: analysis:email:msg-123
```

### SMS Analysis
```
analysis:sms:{sms_hash}
Example: analysis:sms:x9y8z7w6v5u4t3s2
```

### Threat Indicators
```
threat_indicator:{type}:{indicator_hash}
Example: threat_indicator:domain:a1b2c3d4e5f6g7h8
```

### Campaigns
```
campaign:{campaign_id}
Example: campaign:campaign-123
```

### Domain Clusters
```
domain_cluster:{cluster_id}
Example: domain_cluster:cluster-456
```

## TTL (Time-To-Live) Configuration

### Default TTL Values

- **Domain Reputation**: 24 hours (86,400 seconds)
- **URL Analysis**: 24 hours (86,400 seconds)
- **Email Analysis**: 24 hours (86,400 seconds)
- **SMS Analysis**: 24 hours (86,400 seconds)

### Custom TTL

```python
# Set custom TTL when caching
await cache.set("example.com", data, ttl=3600)  # 1 hour

# Or configure globally
cache = DomainReputationCache(redis_client, ttl_seconds=3600)
```

## Performance Characteristics

### Cache Hit Rate Target
- **Domain Reputation**: >80% (NFR1.6)
- **Analysis Results**: >70% (estimated)

### Response Times
- **Cache Get**: <5ms (typical)
- **Cache Set**: <10ms (typical)
- **Cache Delete**: <5ms (typical)

### Connection Pool
- **Min Pool Size**: 10 connections
- **Max Pool Size**: 50 connections
- **Server Selection Timeout**: 5 seconds
- **Connection Timeout**: 10 seconds

## Error Handling

### Connection Errors

```python
try:
    redis_client = get_redis()
except RuntimeError as e:
    logger.error(f"Redis not connected: {e}")
    # Implement fallback to database queries
```

### Cache Operation Errors

```python
# All cache operations return None or False on error
reputation = await cache.get("example.com")
if reputation is None:
    # Cache miss or error - query database
    reputation = await db.get_domain_reputation("example.com")
```

### Health Checks

```python
from app.core.config import get_redis_manager

manager = get_redis_manager()
is_healthy = await manager.health_check()

if not is_healthy:
    logger.error("Redis health check failed")
    # Implement fallback mechanism
```

## Monitoring and Observability

### Cache Statistics

```python
# Get domain reputation cache stats
stats = await domain_cache.get_cache_stats()
print(f"Total cached domains: {stats['total_entries']}")

# Get analysis results cache stats
stats = await analysis_cache.get_cache_stats()
print(f"Total cached analyses: {stats['total_entries']}")
print(f"URL analyses: {stats['by_type']['url']}")
print(f"Email analyses: {stats['by_type']['email']}")
print(f"SMS analyses: {stats['by_type']['sms']}")
```

### Redis Server Info

```python
from app.core.config import get_redis_manager

manager = get_redis_manager()
info = await manager.get_info()

print(f"Redis version: {info['redis_version']}")
print(f"Used memory: {info['used_memory_human']}")
print(f"Connected clients: {info['connected_clients']}")
print(f"Total commands: {info['total_commands_processed']}")
```

## Integration with Detection API

### URL Analysis with Caching

```python
from app.services.domain_reputation_cache import DomainReputationCache
from app.services.analysis_results_cache import AnalysisResultsCache

async def analyze_url(url: str) -> DetectionResult:
    # Check cache first
    cached_result = await analysis_cache.get_url_analysis(url)
    if cached_result:
        return cached_result
    
    # Perform analysis
    result = await detection_engine.analyze_url(url)
    
    # Cache result
    await analysis_cache.set_url_analysis(url, result)
    
    return result
```

### Domain Reputation with Caching

```python
async def get_domain_reputation(domain: str) -> ReputationScore:
    # Check cache first
    cached = await domain_cache.get(domain)
    if cached:
        return cached
    
    # Query threat intelligence
    reputation = await threat_intel.get_reputation(domain)
    
    # Cache result
    await domain_cache.set(domain, reputation)
    
    return reputation
```

## Deployment Considerations

### Docker Compose

```yaml
services:
  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data
    command: redis-server --appendonly yes

volumes:
  redis_data:
```

### Kubernetes

```yaml
apiVersion: v1
kind: Service
metadata:
  name: redis
spec:
  selector:
    app: redis
  ports:
    - port: 6379
      targetPort: 6379
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: redis
spec:
  replicas: 1
  selector:
    matchLabels:
      app: redis
  template:
    metadata:
      labels:
        app: redis
    spec:
      containers:
      - name: redis
        image: redis:7-alpine
        ports:
        - containerPort: 6379
        resources:
          requests:
            memory: "256Mi"
            cpu: "100m"
          limits:
            memory: "512Mi"
            cpu: "500m"
```

### Production Best Practices

1. **Enable Persistence**
   - Use AOF (Append-Only File) for durability
   - Configure backup strategy

2. **Security**
   - Use Redis AUTH with strong passwords
   - Enable TLS for network communication
   - Restrict network access

3. **Monitoring**
   - Monitor memory usage
   - Track cache hit rates
   - Alert on connection failures

4. **Scaling**
   - Use Redis Cluster for horizontal scaling
   - Implement Redis Sentinel for high availability
   - Use connection pooling for efficiency

## Testing

### Unit Tests

```bash
# Run cache key tests
pytest tests/test_cache_keys.py -v

# Run Redis cache tests (requires Redis running)
pytest tests/test_redis_cache.py -v

# Run all tests
pytest tests/ -v
```

### Test Coverage

```bash
# Generate coverage report
pytest tests/ --cov=app.services --cov=app.core.redis_manager
```

## Troubleshooting

### Connection Issues

**Problem**: "Redis not connected" error

**Solution**:
1. Verify Redis is running: `redis-cli ping`
2. Check connection URL in environment variables
3. Verify network connectivity
4. Check firewall rules

### Cache Misses

**Problem**: High cache miss rate

**Solution**:
1. Verify TTL is appropriate for use case
2. Check cache invalidation logic
3. Monitor cache statistics
4. Increase pool size if needed

### Memory Issues

**Problem**: Redis memory usage growing

**Solution**:
1. Reduce TTL for cache entries
2. Implement cache eviction policy
3. Monitor cache statistics
4. Clear old entries manually

### Performance Issues

**Problem**: Slow cache operations

**Solution**:
1. Check Redis server performance
2. Verify network latency
3. Monitor connection pool usage
4. Consider Redis Cluster for scaling

## Files Created

1. `app/core/redis_manager.py` - Redis connection manager with pooling
2. `app/services/domain_reputation_cache.py` - Domain reputation caching service
3. `app/services/analysis_results_cache.py` - Analysis results caching service
4. `app/services/cache_keys.py` - Cache key generation utilities
5. `app/services/cache_invalidation.py` - Cache invalidation strategies
6. `tests/test_cache_keys.py` - Cache key generation tests
7. `tests/test_redis_cache.py` - Redis cache integration tests
8. `docs/REDIS_CACHING.md` - This documentation

## Files Modified

1. `app/core/config.py` - Updated to use RedisConnectionManager
2. `app/main.py` - Updated imports for new Redis manager
3. `requirements.txt` - Fixed PyJWT version

## Next Steps

### Phase 2 Integration

1. Integrate caching into URL analysis engine
2. Integrate caching into email analysis engine
3. Integrate caching into domain reputation service
4. Implement cache warming strategies
5. Add cache metrics to monitoring

### Future Enhancements

1. Implement Redis Cluster support
2. Add cache compression for large objects
3. Implement cache versioning
4. Add cache pre-warming from database
5. Implement distributed cache invalidation

## References

- [Redis Documentation](https://redis.io/documentation)
- [redis-py Documentation](https://redis-py.readthedocs.io/)
- [Redis Best Practices](https://redis.io/topics/best-practices)
- [Connection Pooling Guide](https://redis-py.readthedocs.io/en/stable/#connection-pools)
