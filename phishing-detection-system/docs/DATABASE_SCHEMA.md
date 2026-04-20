# MongoDB Database Schema Documentation

## Overview

This document describes the MongoDB schema design for the Phishing Detection System. The database uses 7 main collections optimized for real-time detection, threat intelligence, and continuous learning.

## Collections

### 1. url_analyses

Stores URL analysis results with comprehensive detection data.

**Schema:**
```json
{
  "_id": ObjectId,
  "url": "https://example.com/path",
  "domain": "example.com",
  "is_phishing": false,
  "confidence": 0.95,
  "risk_score": 5.0,
  "domain_age": 3650,
  "ssl_valid": true,
  "redirect_chains": 0,
  "suspicious_characters": [],
  "threat_intel_matches": ["source1", "source2"],
  "analysis_time_ms": 45,
  "timestamp": ISODate("2024-01-15T10:30:00Z")
}
```

**Indexes:**
- `idx_url` (unique): Fast lookup by URL
- `idx_domain`: Query by domain
- `idx_is_phishing`: Filter by verdict
- `idx_timestamp`: Sort by recency
- `idx_risk_score`: Sort by risk
- `idx_url_timestamp`: Combined query
- `idx_domain_timestamp`: Domain history queries

**Performance Target:** <50ms query response time

**Retention:** 1 year

---

### 2. email_analyses

Stores email analysis results for audit and learning.

**Schema:**
```json
{
  "_id": ObjectId,
  "message_id": "unique-message-id",
  "sender": "sender@example.com",
  "sender_domain": "example.com",
  "recipients": ["recipient@example.com"],
  "subject": "Email subject",
  "is_phishing": false,
  "confidence": 0.92,
  "suspicious_urls": ["https://phishing.com"],
  "suspicious_patterns": ["urgency", "verify_account"],
  "sender_spoofing_detected": false,
  "analysis_time_ms": 120,
  "timestamp": ISODate("2024-01-15T10:30:00Z")
}
```

**Indexes:**
- `idx_message_id` (unique): Fast lookup by message
- `idx_sender`: Query by sender email
- `idx_sender_domain`: Query by sender domain
- `idx_is_phishing`: Filter by verdict
- `idx_timestamp`: Sort by recency
- `idx_sender_timestamp`: Sender history
- `idx_sender_domain_timestamp`: Domain history

**Performance Target:** <50ms query response time

**Retention:** 90 days

---

### 3. domain_reputation

Caches domain reputation scores with TTL for performance.

**Schema:**
```json
{
  "_id": ObjectId,
  "domain": "example.com",
  "score": 95.0,
  "is_phishing": false,
  "threat_count": 0,
  "sources": ["misp", "otx", "internal"],
  "last_updated": ISODate("2024-01-15T10:30:00Z")
}
```

**Indexes:**
- `idx_domain` (unique): Fast lookup by domain
- `idx_score`: Sort by reputation
- `idx_is_phishing`: Filter by verdict
- `idx_last_updated`: Sort by freshness
- `idx_ttl`: TTL index (24 hours)

**Performance Target:** <50ms query response time

**TTL:** 24 hours (auto-delete stale entries)

**Cache Hit Rate Target:** >80%

---

### 4. user_feedback

Stores user feedback for model training and accuracy tracking.

**Schema:**
```json
{
  "_id": ObjectId,
  "scan_id": "unique-scan-id",
  "user_id": "user-123",
  "user_verdict": true,
  "confidence": 0.9,
  "reason": "This is a phishing email",
  "original_verdict": "LEGITIMATE",
  "timestamp": ISODate("2024-01-15T10:30:00Z")
}
```

**Indexes:**
- `idx_scan_id`: Query by scan
- `idx_user_id`: Query by user
- `idx_user_verdict`: Filter by verdict
- `idx_timestamp`: Sort by recency
- `idx_user_timestamp`: User feedback history
- `idx_scan_user` (unique): Prevent duplicate feedback

**Performance Target:** <50ms query response time

**Retention:** Indefinite (for model training)

---

### 5. threat_indicators

Stores threat intelligence indicators from MISP, OTX, and internal sources.

**Schema:**
```json
{
  "_id": ObjectId,
  "indicator": "malicious-domain.com",
  "indicator_type": "domain",
  "source": "misp",
  "confidence": 0.95,
  "description": "Known phishing domain",
  "tags": ["phishing", "campaign-xyz"],
  "timestamp": ISODate("2024-01-15T10:30:00Z")
}
```

**Indicator Types:**
- `domain`: Malicious domain
- `url`: Malicious URL
- `ip`: Malicious IP address
- `hash`: File hash (MD5, SHA1, SHA256)
- `email`: Phishing email address

**Indexes:**
- `idx_indicator` (unique): Fast lookup by indicator
- `idx_indicator_type`: Filter by type
- `idx_source`: Filter by source
- `idx_confidence`: Sort by confidence
- `idx_timestamp`: Sort by recency
- `idx_ttl`: TTL index (30 days)
- `idx_type_source`: Combined query

**Performance Target:** <50ms query response time

**TTL:** 30 days (auto-delete stale indicators)

---

### 6. phishing_campaigns

Stores detected phishing campaigns and domain clusters.

**Schema:**
```json
{
  "_id": ObjectId,
  "campaign_id": "campaign-2024-001",
  "domains": ["phishing1.com", "phishing2.com", "phishing3.com"],
  "detected_at": ISODate("2024-01-15T10:30:00Z"),
  "status": "active",
  "confidence": 0.92,
  "target_industry": "finance",
  "target_brands": ["bank-name"],
  "expansion_prediction": ["phishing4.com", "phishing5.com"],
  "threat_level": "high"
}
```

**Status Values:**
- `active`: Ongoing campaign
- `contained`: Campaign stopped
- `archived`: Historical campaign

**Indexes:**
- `idx_campaign_id` (unique): Fast lookup by campaign
- `idx_domains`: Query by domain
- `idx_detected_at`: Sort by detection time
- `idx_status`: Filter by status
- `idx_confidence`: Sort by confidence
- `idx_status_detected`: Combined query

**Performance Target:** <50ms query response time

**Retention:** Indefinite (for historical analysis)

---

### 7. analysis_cache

Temporary cache for recent analysis results to improve performance.

**Schema:**
```json
{
  "_id": ObjectId,
  "cache_key": "url:https://example.com",
  "result": {
    "verdict": "LEGITIMATE",
    "confidence": 0.95,
    "risk_score": 5.0
  },
  "created_at": ISODate("2024-01-15T10:30:00Z")
}
```

**Cache Key Format:**
- URL: `url:{url}`
- Domain: `domain:{domain}`
- Email: `email:{message_id}`

**Indexes:**
- `idx_cache_key` (unique): Fast lookup by key
- `idx_created_at`: Sort by creation time
- `idx_ttl`: TTL index (24 hours)

**Performance Target:** <50ms query response time

**TTL:** 24 hours (auto-delete stale cache)

---

### 8. threat_feed_sync (Created by Migration v2)

Tracks threat feed synchronization status.

**Schema:**
```json
{
  "_id": ObjectId,
  "feed_source": "misp",
  "url": "https://misp.example.com",
  "last_sync": ISODate("2024-01-15T10:30:00Z"),
  "status": "success",
  "sync_interval_hours": 6,
  "indicators_synced": 1500,
  "error_message": null
}
```

**Status Values:**
- `pending`: Awaiting sync
- `syncing`: Currently syncing
- `success`: Last sync successful
- `failed`: Last sync failed

**Indexes:**
- `idx_feed_source` (unique): Fast lookup by source
- `idx_last_sync`: Sort by sync time
- `idx_status`: Filter by status

---

## Performance Optimization

### Connection Pooling

- **Min Pool Size:** 10 connections
- **Max Pool Size:** 50 connections
- **Server Selection Timeout:** 5 seconds
- **Connection Timeout:** 10 seconds

### Query Optimization

1. **Index Coverage:** All frequently queried fields have indexes
2. **Compound Indexes:** Used for common multi-field queries
3. **TTL Indexes:** Automatic cleanup of stale data
4. **Unique Indexes:** Prevent duplicate entries

### Caching Strategy

- **Redis Cache:** Domain reputation (24-hour TTL)
- **MongoDB Cache:** Recent analysis results (24-hour TTL)
- **In-Memory Cache:** Detection engine results (request-level)

### Query Response Time Targets

- **99th Percentile:** <50ms
- **95th Percentile:** <30ms
- **Median:** <10ms

---

## Data Retention Policies

| Collection | Retention | TTL | Notes |
|-----------|-----------|-----|-------|
| url_analyses | 1 year | No | Historical analysis |
| email_analyses | 90 days | No | Audit trail |
| domain_reputation | 24 hours | Yes | Auto-cleanup |
| user_feedback | Indefinite | No | Model training |
| threat_indicators | 30 days | Yes | Auto-cleanup |
| phishing_campaigns | Indefinite | No | Historical analysis |
| analysis_cache | 24 hours | Yes | Auto-cleanup |
| threat_feed_sync | Indefinite | No | Sync tracking |

---

## Backup & Recovery

### Backup Strategy

- **Frequency:** Daily incremental backups
- **Retention:** 30 days
- **Location:** AWS S3 with cross-region replication
- **Encryption:** AES-256 at rest

### Recovery Procedures

1. **Point-in-Time Recovery:** Restore to any point within 30 days
2. **Collection-Level Recovery:** Restore individual collections
3. **Document-Level Recovery:** Restore specific documents

### RTO/RPO

- **RTO (Recovery Time Objective):** 1 hour
- **RPO (Recovery Point Objective):** 1 hour

---

## Security

### Encryption

- **At Rest:** MongoDB encryption at rest (AES-256)
- **In Transit:** TLS 1.3 for all connections
- **Sensitive Fields:** PII encrypted with application-level encryption

### Access Control

- **Authentication:** MongoDB authentication enabled
- **Authorization:** Role-based access control (RBAC)
- **Audit Logging:** All operations logged

### Data Privacy

- **PII Redaction:** Email addresses and user IDs redacted in logs
- **GDPR Compliance:** Support for data deletion requests
- **Data Retention:** Automatic cleanup of old data

---

## Monitoring & Alerting

### Key Metrics

- **Query Latency:** p50, p95, p99
- **Connection Pool:** Active/idle connections
- **Disk Usage:** Collection sizes and growth rate
- **Index Usage:** Index hit rates
- **Replication Lag:** Secondary replica lag

### Alerts

- Query latency >100ms
- Connection pool exhaustion
- Disk usage >80%
- Replication lag >5 seconds
- Failed backup

---

## Migration & Versioning

### Schema Versioning

- **Current Version:** 2
- **Migration System:** Automatic migration on startup
- **Rollback Support:** Previous schema versions supported

### Migration History

- **v1:** Initial schema with 7 collections
- **v2:** Added threat_feed_sync collection

---

## Example Queries

### Find phishing URLs by domain
```javascript
db.url_analyses.find({
  domain: "example.com",
  is_phishing: true
}).sort({ timestamp: -1 }).limit(10)
```

### Get domain reputation
```javascript
db.domain_reputation.findOne({ domain: "example.com" })
```

### Find user feedback for model training
```javascript
db.user_feedback.find({
  user_verdict: { $ne: null }
}).sort({ timestamp: -1 }).limit(1000)
```

### Get active phishing campaigns
```javascript
db.phishing_campaigns.find({
  status: "active"
}).sort({ confidence: -1 })
```

### Find threat indicators by source
```javascript
db.threat_indicators.find({
  source: "misp",
  indicator_type: "domain"
}).sort({ confidence: -1 })
```

---

## Troubleshooting

### Slow Queries

1. Check index usage: `db.collection.aggregate([{ $indexStats: {} }])`
2. Analyze query plan: `db.collection.find(...).explain("executionStats")`
3. Add missing indexes if needed

### Connection Pool Issues

1. Check pool status: `db.serverStatus().connections`
2. Increase pool size if needed
3. Check for connection leaks in application

### Disk Space Issues

1. Check collection sizes: `db.collection.stats()`
2. Remove old data based on retention policy
3. Compact collections: `db.collection.compact()`

---

## References

- [MongoDB Documentation](https://docs.mongodb.com/)
- [Motor (Async MongoDB Driver)](https://motor.readthedocs.io/)
- [PyMongo Documentation](https://pymongo.readthedocs.io/)
