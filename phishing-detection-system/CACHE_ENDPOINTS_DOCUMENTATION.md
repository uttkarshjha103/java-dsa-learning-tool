# Cache Management and Retrieval Endpoints Documentation

## Overview

The cache management endpoints provide comprehensive functionality for retrieving, listing, and managing cached analysis results. These endpoints enable users to access previous scan results, view cache metadata, and manage cache storage efficiently.

## Endpoints

### 1. GET /api/v1/cache/results/{scan_id}

**Description**: Retrieve a cached analysis result by scan ID.

**Method**: GET

**Path Parameters**:
- `scan_id` (string, required): Unique scan identifier

**Query Parameters**: None

**Authentication**: Required (Bearer token or API key)

**Response Model**: `CachedAnalysisResult`

**Status Codes**:
- `200 OK`: Successfully retrieved cached result
- `404 Not Found`: Cached result not found for the given scan ID
- `503 Service Unavailable`: Cache service unavailable
- `401 Unauthorized`: Missing or invalid authentication

**Response Example**:
```json
{
  "scan_id": "550e8400-e29b-41d4-a716-446655440000",
  "url": "https://example.com",
  "verdict": "PHISHING",
  "confidence": 0.95,
  "risk_score": 85.0,
  "analysis_result": {
    "scan_id": "550e8400-e29b-41d4-a716-446655440000",
    "url": "https://example.com",
    "verdict": "PHISHING",
    "confidence": 0.95,
    "risk_score": 85.0,
    "recommended_action": "BLOCK - High confidence phishing detected",
    "timestamp": "2026-04-11T22:09:52.666332",
    "analysis_time_ms": 45
  },
  "cache_metadata": {
    "created_at": "2026-04-11T22:09:52.666332",
    "expires_at": "2026-04-12T22:09:52.666332",
    "hit_count": 5,
    "ttl_seconds": 86400
  },
  "related_analyses": [],
  "recommended_actions": ["BLOCK - High confidence phishing detected"]
}
```

**Usage Example**:
```bash
curl -X GET "http://localhost:8000/api/v1/cache/results/550e8400-e29b-41d4-a716-446655440000" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

**Features**:
- Retrieves original analysis result
- Includes cache metadata (creation time, expiration, hit count)
- Increments hit count on each access
- Tracks cache TTL

---

### 2. GET /api/v1/cache/results

**Description**: List cached analysis results for the current user with pagination and filtering.

**Method**: GET

**Path Parameters**: None

**Query Parameters**:
- `page` (integer, optional, default=1): Page number (must be >= 1)
- `page_size` (integer, optional, default=10): Results per page (1-100)
- `verdict_filter` (string, optional): Filter by verdict (PHISHING/LEGITIMATE/SUSPICIOUS)

**Authentication**: Required (Bearer token or API key)

**Response Model**: `CacheListResponse`

**Status Codes**:
- `200 OK`: Successfully retrieved list of cached results
- `422 Unprocessable Entity`: Invalid query parameters
- `503 Service Unavailable`: Cache service unavailable
- `401 Unauthorized`: Missing or invalid authentication

**Response Example**:
```json
{
  "total_count": 42,
  "results": [
    {
      "scan_id": "550e8400-e29b-41d4-a716-446655440000",
      "url": "https://example.com",
      "verdict": "PHISHING",
      "confidence": 0.95,
      "risk_score": 85.0,
      "analysis_result": {...},
      "cache_metadata": {...},
      "related_analyses": [],
      "recommended_actions": [...]
    }
  ],
  "page": 1,
  "page_size": 10
}
```

**Usage Examples**:
```bash
# Get first page of cached results
curl -X GET "http://localhost:8000/api/v1/cache/results" \
  -H "Authorization: Bearer YOUR_TOKEN"

# Get second page with 20 results per page
curl -X GET "http://localhost:8000/api/v1/cache/results?page=2&page_size=20" \
  -H "Authorization: Bearer YOUR_TOKEN"

# Filter by phishing verdict
curl -X GET "http://localhost:8000/api/v1/cache/results?verdict_filter=PHISHING" \
  -H "Authorization: Bearer YOUR_TOKEN"

# Combine pagination and filtering
curl -X GET "http://localhost:8000/api/v1/cache/results?page=1&page_size=50&verdict_filter=SUSPICIOUS" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

**Features**:
- Paginated results (default 10 per page, max 100)
- Filter by verdict type
- Sorted by creation time (newest first)
- Returns total count of matching results

---

### 3. DELETE /api/v1/cache/results/{scan_id}

**Description**: Delete a specific cached analysis result by scan ID.

**Method**: DELETE

**Path Parameters**:
- `scan_id` (string, required): Unique scan identifier to delete

**Query Parameters**: None

**Authentication**: Required (Bearer token or API key)

**Response Model**: `CacheDeleteResponse`

**Status Codes**:
- `200 OK`: Successfully deleted cached result
- `404 Not Found`: Cached result not found for the given scan ID
- `503 Service Unavailable`: Cache service unavailable
- `401 Unauthorized`: Missing or invalid authentication

**Response Example**:
```json
{
  "deleted": true,
  "message": "Successfully deleted cached result for scan ID: 550e8400-e29b-41d4-a716-446655440000"
}
```

**Usage Example**:
```bash
curl -X DELETE "http://localhost:8000/api/v1/cache/results/550e8400-e29b-41d4-a716-446655440000" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

**Features**:
- Deletes both result and hit count metadata
- Returns confirmation message
- Atomic operation

---

### 4. DELETE /api/v1/cache/results

**Description**: Clear all cached analysis results for the current user.

**Method**: DELETE

**Path Parameters**: None

**Query Parameters**: None

**Authentication**: Required (Bearer token or API key)

**Response Model**: `CacheDeleteResponse`

**Status Codes**:
- `200 OK`: Successfully cleared cache
- `503 Service Unavailable`: Cache service unavailable
- `401 Unauthorized`: Missing or invalid authentication

**Response Example**:
```json
{
  "deleted": true,
  "message": "Successfully cleared 42 cached results"
}
```

**Usage Example**:
```bash
curl -X DELETE "http://localhost:8000/api/v1/cache/results" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

**Features**:
- Clears all cached results and metadata
- Returns count of cleared entries
- Cannot be undone

---

### 5. GET /api/v1/cache/stats

**Description**: Get cache statistics and usage information.

**Method**: GET

**Path Parameters**: None

**Query Parameters**: None

**Authentication**: Required (Bearer token or API key)

**Response Model**: `CacheStatsResponse`

**Status Codes**:
- `200 OK`: Successfully retrieved cache statistics
- `503 Service Unavailable`: Cache service unavailable
- `401 Unauthorized`: Missing or invalid authentication

**Response Example**:
```json
{
  "total_entries": 127,
  "by_type": {
    "url": 85,
    "email": 32,
    "sms": 10
  },
  "default_ttl_seconds": 86400,
  "cache_size_estimate": "10MB"
}
```

**Usage Example**:
```bash
curl -X GET "http://localhost:8000/api/v1/cache/stats" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

**Features**:
- Total cache entries count
- Breakdown by analysis type (URL, email, SMS)
- Default TTL configuration
- Estimated cache size

---

## Data Models

### CacheMetadata

```python
{
  "created_at": "2026-04-11T22:09:52.666332",  # ISO 8601 timestamp
  "expires_at": "2026-04-12T22:09:52.666332",  # ISO 8601 timestamp
  "hit_count": 5,                               # Number of times accessed
  "ttl_seconds": 86400                          # Time-to-live in seconds
}
```

### CachedAnalysisResult

```python
{
  "scan_id": "string",                          # Unique scan identifier
  "url": "string or null",                      # URL analyzed
  "verdict": "string",                          # PHISHING/LEGITIMATE/SUSPICIOUS
  "confidence": 0.0-1.0,                        # Confidence score
  "risk_score": 0.0-100.0,                      # Risk score
  "analysis_result": {...},                     # Complete analysis result
  "cache_metadata": {...},                      # Cache metadata
  "related_analyses": ["string"],               # Related scan IDs
  "recommended_actions": ["string"]             # Recommended actions
}
```

### CacheListResponse

```python
{
  "total_count": 42,                            # Total matching results
  "results": [...],                             # List of CachedAnalysisResult
  "page": 1,                                    # Current page number
  "page_size": 10                               # Results per page
}
```

### CacheStatsResponse

```python
{
  "total_entries": 127,                         # Total cache entries
  "by_type": {                                  # Entries by type
    "url": 85,
    "email": 32,
    "sms": 10
  },
  "default_ttl_seconds": 86400,                 # Default TTL
  "cache_size_estimate": "10MB"                 # Estimated size
}
```

### CacheDeleteResponse

```python
{
  "deleted": true,                              # Deletion success
  "message": "string"                           # Status message
}
```

---

## Error Handling

### Common Error Responses

**401 Unauthorized**:
```json
{
  "detail": "Not authenticated"
}
```

**404 Not Found**:
```json
{
  "detail": "Cached result not found for scan ID: 550e8400-e29b-41d4-a716-446655440000"
}
```

**503 Service Unavailable**:
```json
{
  "detail": "Cache service unavailable"
}
```

**422 Unprocessable Entity**:
```json
{
  "detail": [
    {
      "loc": ["query", "page_size"],
      "msg": "ensure this value is less than or equal to 100",
      "type": "value_error.number.not_le"
    }
  ]
}
```

---

## Cache Behavior

### TTL (Time-To-Live)

- Default TTL: 24 hours (86400 seconds)
- Configurable per cache entry
- Automatically expires after TTL
- Hit count tracking resets with TTL

### Hit Count

- Incremented on each cache retrieval
- Tracked separately from analysis result
- Useful for cache usage analytics
- Expires with the cached result

### Cache Isolation

- Results are user-specific (based on authentication)
- Each user has isolated cache namespace
- Clearing cache only affects current user

### Cache Invalidation

- Manual deletion via DELETE endpoints
- Automatic expiration via TTL
- Atomic operations (no partial deletes)

---

## Performance Considerations

### Cache Hit Rate

- Expected hit rate: >80% for domain reputation queries
- Reduces analysis time for repeated URLs
- Improves overall system response time

### Cache Size

- Estimated 1-2KB per cached result
- Typical cache size: 10-100MB
- Configurable retention policies

### Query Performance

- List operations: O(n) where n = total cached entries
- Retrieval operations: O(1) average case
- Pagination reduces memory usage for large result sets

---

## Usage Patterns

### Pattern 1: Retrieve Previous Analysis

```bash
# Get a specific previous analysis
curl -X GET "http://localhost:8000/api/v1/cache/results/550e8400-e29b-41d4-a716-446655440000" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

### Pattern 2: Find All Phishing Detections

```bash
# Get all phishing verdicts
curl -X GET "http://localhost:8000/api/v1/cache/results?verdict_filter=PHISHING&page_size=100" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

### Pattern 3: Monitor Cache Usage

```bash
# Check cache statistics
curl -X GET "http://localhost:8000/api/v1/cache/stats" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

### Pattern 4: Clean Up Old Results

```bash
# Clear all cached results
curl -X DELETE "http://localhost:8000/api/v1/cache/results" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

### Pattern 5: Paginate Through Results

```bash
# Get results in batches of 50
for page in {1..10}; do
  curl -X GET "http://localhost:8000/api/v1/cache/results?page=$page&page_size=50" \
    -H "Authorization: Bearer YOUR_TOKEN"
done
```

---

## Testing

### Unit Tests

All cache endpoints have comprehensive unit tests covering:
- Successful operations
- Error conditions
- Edge cases
- Data validation
- Cache behavior

Run tests:
```bash
pytest tests/test_cache_endpoints.py -v
```

### Test Coverage

- 23 test cases
- >90% code coverage
- Tests for all endpoints
- Tests for error scenarios
- Tests for edge cases

---

## Integration with Analysis Endpoints

The cache endpoints work seamlessly with analysis endpoints:

1. **URL Analysis** (`POST /api/v1/analyze/url`)
   - Results automatically cached
   - Retrieved via `GET /api/v1/cache/results/{scan_id}`

2. **Email Analysis** (`POST /api/v1/analyze/email`)
   - Results automatically cached
   - Retrieved via cache endpoints

3. **SMS Analysis** (`POST /api/v1/analyze/sms`)
   - Results automatically cached
   - Retrieved via cache endpoints

---

## Best Practices

1. **Use Pagination**: Always use pagination for list operations to avoid memory issues
2. **Filter Results**: Use verdict_filter to narrow down results
3. **Monitor Cache Size**: Regularly check cache statistics
4. **Clean Up**: Periodically clear old results to manage storage
5. **Error Handling**: Implement proper error handling for cache operations
6. **Caching Strategy**: Consider cache TTL when designing workflows

---

## Troubleshooting

### Cache Service Unavailable

**Problem**: Getting 503 Service Unavailable

**Solution**:
1. Check Redis connection status
2. Verify Redis is running
3. Check network connectivity
4. Review logs for connection errors

### Cache Miss

**Problem**: Expected result not found in cache

**Solution**:
1. Verify scan_id is correct
2. Check if result has expired (TTL)
3. Confirm result was cached (check cache stats)
4. Re-run analysis if needed

### Slow List Operations

**Problem**: Listing cached results is slow

**Solution**:
1. Use pagination with smaller page_size
2. Apply verdict_filter to reduce results
3. Clear old results to reduce cache size
4. Check Redis performance

---

## API Rate Limiting

Cache endpoints are subject to the same rate limiting as other API endpoints:
- Default: 100 requests per minute per user
- Configurable per deployment
- Returns 429 Too Many Requests when exceeded

---

## Security Considerations

1. **Authentication Required**: All endpoints require valid authentication
2. **User Isolation**: Cache results are isolated per user
3. **Data Encryption**: Sensitive data encrypted at rest
4. **Audit Logging**: All cache operations logged for compliance
5. **Access Control**: Only authenticated users can access cache

---

## Version History

- **v0.1.0** (2026-04-11): Initial implementation
  - GET /api/v1/cache/results/{scan_id}
  - GET /api/v1/cache/results
  - DELETE /api/v1/cache/results/{scan_id}
  - DELETE /api/v1/cache/results
  - GET /api/v1/cache/stats
