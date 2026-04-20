# Threat Intelligence Management - Admin Guide

## Table of Contents

1. [Introduction](#introduction)
2. [Overview](#overview)
3. [Getting Started](#getting-started)
4. [MISP Integration](#misp-integration)
5. [AlienVault OTX Integration](#alienvault-otx-integration)
6. [Feed Management](#feed-management)
7. [Indicator Management](#indicator-management)
8. [Synchronization](#synchronization)
9. [Monitoring & Maintenance](#monitoring--maintenance)
10. [Troubleshooting](#troubleshooting)
11. [Best Practices](#best-practices)

---

## Introduction

This guide is for system administrators responsible for managing threat intelligence feeds in the Phishing Detection System. It covers configuration, management, and maintenance of threat intelligence integrations including MISP and AlienVault OTX.

### Who Should Read This Guide

- System Administrators
- Security Operations Center (SOC) Analysts
- Threat Intelligence Analysts
- DevOps Engineers

### Prerequisites

- Admin access to the Phishing Detection System
- Understanding of threat intelligence concepts
- Familiarity with MISP and/or AlienVault OTX
- Basic command-line knowledge

---

## Overview

### What is Threat Intelligence?

Threat intelligence provides context about threats, including:
- Known phishing domains and URLs
- Malicious IP addresses
- File hashes of malware
- Attack patterns and campaigns
- Indicators of Compromise (IOCs)

### Supported Threat Intelligence Sources

**MISP (Malware Information Sharing Platform)**:
- Open-source threat intelligence platform
- Community-driven threat sharing
- Rich attribute types and taxonomies
- Event-based threat correlation

**AlienVault OTX (Open Threat Exchange)**:
- Free threat intelligence community
- Global threat data sharing
- Pulse-based threat indicators
- Real-time threat updates

### Architecture

```
┌─────────────────────────────────────────┐
│   Threat Intelligence Scheduler         │
│   (Runs every 6 hours)                  │
└─────────────────────────────────────────┘
              │
              ├──────────────┬──────────────┐
              ▼              ▼              ▼
         ┌────────┐    ┌────────┐    ┌──────────┐
         │  MISP  │    │  OTX   │    │  Custom  │
         │  Feed  │    │  Feed  │    │  Feeds   │
         └────────┘    └────────┘    └──────────┘
              │              │              │
              └──────────────┴──────────────┘
                          │
                          ▼
              ┌─────────────────────┐
              │  Indicator Database │
              │     (MongoDB)       │
              └─────────────────────┘
                          │
                          ▼
              ┌─────────────────────┐
              │  Detection Engine   │
              └─────────────────────┘
```

---

## Getting Started

### Access Admin Panel

1. **Log in to Admin Dashboard**
   ```
   URL: https://your-domain.com/admin
   Username: admin@your-domain.com
   Password: [Your admin password]
   ```

2. **Navigate to Threat Intelligence**
   - Click "Threat Intelligence" in sidebar
   - View current feed status

3. **Verify Permissions**
   - Ensure you have "threat_intel_admin" role
   - Check API key permissions

### Initial Configuration

**Environment Variables**:

```bash
# MISP Configuration
MISP_URL=https://your-misp-instance.com
MISP_API_KEY=your_misp_api_key_here
MISP_VERIFY_SSL=true

# OTX Configuration
OTX_API_KEY=your_otx_api_key_here
OTX_SERVER=https://otx.alienvault.com

# Scheduler Configuration
THREAT_FEED_SCHEDULER_ENABLED=true
MISP_SYNC_INTERVAL_HOURS=6
OTX_SYNC_INTERVAL_HOURS=6
THREAT_FEED_INITIAL_SYNC_ON_STARTUP=true
```

**Configuration File** (`config/threat_intel.yaml`):

```yaml
threat_intelligence:
  enabled: true
  
  misp:
    enabled: true
    url: ${MISP_URL}
    api_key: ${MISP_API_KEY}
    verify_ssl: true
    sync_interval_hours: 6
    event_filters:
      - published: true
      - threat_level: [1, 2]  # High and Medium
      - tags: ["phishing", "malware"]
    
  otx:
    enabled: true
    api_key: ${OTX_API_KEY}
    sync_interval_hours: 6
    pulse_filters:
      - indicator_types: ["URL", "domain", "IPv4"]
      - tags: ["phishing"]
    
  local_database:
    retention_days: 90
    max_indicators: 1000000
    deduplication: true
```

---

## MISP Integration

### Setting Up MISP

**1. Obtain MISP API Key**:

```bash
# On MISP server
cd /var/www/MISP/app/Console
sudo -u www-data ./cake User authkey_add [user_id]
```

Or via MISP Web UI:
- Log in to MISP
- Go to Administration → List Users
- Click on your user → Auth Keys
- Generate new API key

**2. Configure MISP Connection**:

```bash
# Test MISP connection
curl -H "Authorization: YOUR_MISP_API_KEY" \
     -H "Accept: application/json" \
     https://your-misp-instance.com/servers/getPyMISPVersion.json

# Expected response:
# {"version": "2.4.xxx"}
```

**3. Configure in Phishing Detection System**:

```python
# Using Admin API
import requests

admin_api = "https://your-domain.com/api/v1/admin"
headers = {"Authorization": "Bearer YOUR_ADMIN_TOKEN"}

config = {
    "misp": {
        "enabled": True,
        "url": "https://your-misp-instance.com",
        "api_key": "YOUR_MISP_API_KEY",
        "verify_ssl": True
    }
}

response = requests.post(
    f"{admin_api}/threat-intel/config",
    headers=headers,
    json=config
)
```

### MISP Event Filters

**Filter by Threat Level**:

```yaml
event_filters:
  threat_level:
    - 1  # High
    - 2  # Medium
  # Exclude: 3 (Low), 4 (Undefined)
```

**Filter by Tags**:

```yaml
event_filters:
  tags:
    - "phishing"
    - "malware"
    - "apt"
  exclude_tags:
    - "test"
    - "exercise"
```

**Filter by Date**:

```yaml
event_filters:
  published_since: "2024-01-01"
  last_updated_since: "7d"  # Last 7 days
```

**Filter by Organization**:

```yaml
event_filters:
  organizations:
    - "CIRCL"
    - "Your-Org"
  exclude_organizations:
    - "Test-Org"
```

### MISP Attribute Types

**Supported Attribute Types**:

| Type | Description | Usage |
|------|-------------|-------|
| `url` | Full URL | Direct matching |
| `domain` | Domain name | Domain reputation |
| `hostname` | Hostname | DNS lookup |
| `ip-dst` | Destination IP | IP blocking |
| `md5`, `sha1`, `sha256` | File hashes | File scanning |
| `email-src` | Email address | Sender validation |

**Configure Attribute Filters**:

```yaml
attribute_filters:
  types:
    - "url"
    - "domain"
    - "hostname"
    - "ip-dst"
  categories:
    - "Network activity"
    - "Payload delivery"
  to_ids: true  # Only IDS-flagged attributes
```

### MISP Taxonomies

**Enable Specific Taxonomies**:

```yaml
taxonomies:
  enabled:
    - "admiralty-scale"
    - "tlp"
    - "misp-threat-level"
  
  filters:
    tlp:
      - "white"
      - "green"
      # Exclude: amber, red
```

---

## AlienVault OTX Integration

### Setting Up OTX

**1. Create OTX Account**:
- Visit: https://otx.alienvault.com/
- Sign up for free account
- Verify email address

**2. Generate API Key**:
- Log in to OTX
- Go to Settings → API Integration
- Copy your API key

**3. Test OTX Connection**:

```bash
# Test OTX API
curl -H "X-OTX-API-KEY: YOUR_OTX_API_KEY" \
     https://otx.alienvault.com/api/v1/user/me

# Expected response:
# {"username": "your_username", ...}
```

**4. Configure in System**:

```bash
# Set environment variable
export OTX_API_KEY=your_otx_api_key_here

# Or update config file
vim config/threat_intel.yaml
```

### OTX Pulse Subscriptions

**Subscribe to Pulses**:

```python
# Using Admin API
pulse_subscriptions = {
    "subscriptions": [
        "phishing",
        "malware",
        "ransomware",
        "apt"
    ],
    "auto_subscribe": True,
    "min_subscribers": 10  # Only pulses with 10+ subscribers
}

response = requests.post(
    f"{admin_api}/threat-intel/otx/subscriptions",
    headers=headers,
    json=pulse_subscriptions
)
```

**Pulse Filters**:

```yaml
otx:
  pulse_filters:
    indicator_types:
      - "URL"
      - "domain"
      - "IPv4"
      - "FileHash-SHA256"
    
    tags:
      - "phishing"
      - "malware"
    
    min_subscribers: 10
    max_age_days: 30
    
    exclude_tags:
      - "test"
      - "false-positive"
```

### OTX Indicator Types

**Supported Indicator Types**:

| Type | OTX Name | Usage |
|------|----------|-------|
| URL | `URL` | Direct URL matching |
| Domain | `domain` | Domain reputation |
| IPv4 | `IPv4` | IP blocking |
| IPv6 | `IPv6` | IP blocking |
| File Hash | `FileHash-SHA256` | File scanning |
| Email | `email` | Sender validation |

---

## Feed Management

### View Feed Status

**Via Admin Dashboard**:
1. Navigate to Threat Intelligence → Feed Status
2. View current status:
   - Last sync time
   - Next sync time
   - Indicator count
   - Sync errors

**Via API**:

```bash
curl -H "Authorization: Bearer YOUR_ADMIN_TOKEN" \
     https://your-domain.com/api/v1/threat-feed/status

# Response:
{
  "scheduler_status": "running",
  "last_sync": {
    "misp": "2026-04-13T08:00:00Z",
    "otx": "2026-04-13T08:30:00Z"
  },
  "next_sync": {
    "misp": "2026-04-13T14:00:00Z",
    "otx": "2026-04-13T14:30:00Z"
  },
  "indicator_counts": {
    "misp": 15234,
    "otx": 8765,
    "total": 23999
  }
}
```

### Manual Sync

**Trigger Manual Sync**:

```bash
# Sync all feeds
curl -X POST \
     -H "Authorization: Bearer YOUR_ADMIN_TOKEN" \
     https://your-domain.com/api/v1/threat-feed/sync

# Sync specific feed
curl -X POST \
     -H "Authorization: Bearer YOUR_ADMIN_TOKEN" \
     -H "Content-Type: application/json" \
     -d '{"sources": ["misp"]}' \
     https://your-domain.com/api/v1/threat-feed/sync
```

**Via Admin Dashboard**:
1. Navigate to Threat Intelligence → Feed Management
2. Click "Sync Now" button
3. Select feeds to sync
4. Monitor sync progress

### Enable/Disable Feeds

**Disable Feed Temporarily**:

```bash
# Disable MISP feed
curl -X PATCH \
     -H "Authorization: Bearer YOUR_ADMIN_TOKEN" \
     -H "Content-Type: application/json" \
     -d '{"misp": {"enabled": false}}' \
     https://your-domain.com/api/v1/admin/threat-intel/config
```

**Re-enable Feed**:

```bash
# Enable MISP feed
curl -X PATCH \
     -H "Authorization: Bearer YOUR_ADMIN_TOKEN" \
     -H "Content-Type: application/json" \
     -d '{"misp": {"enabled": true}}' \
     https://your-domain.com/api/v1/admin/threat-intel/config
```

---

## Indicator Management

### View Indicators

**Query Indicators**:

```bash
# Get all indicators
curl -H "Authorization: Bearer YOUR_ADMIN_TOKEN" \
     "https://your-domain.com/api/v1/admin/indicators?limit=100"

# Filter by type
curl -H "Authorization: Bearer YOUR_ADMIN_TOKEN" \
     "https://your-domain.com/api/v1/admin/indicators?type=url&limit=100"

# Filter by source
curl -H "Authorization: Bearer YOUR_ADMIN_TOKEN" \
     "https://your-domain.com/api/v1/admin/indicators?source=misp&limit=100"

# Search by value
curl -H "Authorization: Bearer YOUR_ADMIN_TOKEN" \
     "https://your-domain.com/api/v1/admin/indicators?search=example.com"
```

### Add Custom Indicators

**Add Single Indicator**:

```bash
curl -X POST \
     -H "Authorization: Bearer YOUR_ADMIN_TOKEN" \
     -H "Content-Type: application/json" \
     -d '{
       "indicator_type": "url",
       "indicator_value": "https://phishing-site.com",
       "source": "internal",
       "confidence": 0.95,
       "tags": ["phishing", "high-priority"]
     }' \
     https://your-domain.com/api/v1/admin/indicators
```

**Bulk Import**:

```bash
# Prepare CSV file (indicators.csv)
# Format: type,value,confidence,tags
# url,https://phishing1.com,0.9,"phishing,manual"
# domain,phishing2.com,0.85,"phishing,manual"

curl -X POST \
     -H "Authorization: Bearer YOUR_ADMIN_TOKEN" \
     -F "file=@indicators.csv" \
     https://your-domain.com/api/v1/admin/indicators/bulk-import
```

### Update Indicators

**Update Confidence Score**:

```bash
curl -X PATCH \
     -H "Authorization: Bearer YOUR_ADMIN_TOKEN" \
     -H "Content-Type: application/json" \
     -d '{"confidence": 0.99}' \
     https://your-domain.com/api/v1/admin/indicators/{indicator_id}
```

**Add Tags**:

```bash
curl -X POST \
     -H "Authorization: Bearer YOUR_ADMIN_TOKEN" \
     -H "Content-Type: application/json" \
     -d '{"tags": ["verified", "high-priority"]}' \
     https://your-domain.com/api/v1/admin/indicators/{indicator_id}/tags
```

### Delete Indicators

**Delete Single Indicator**:

```bash
curl -X DELETE \
     -H "Authorization: Bearer YOUR_ADMIN_TOKEN" \
     https://your-domain.com/api/v1/admin/indicators/{indicator_id}
```

**Bulk Delete by Filter**:

```bash
# Delete old indicators
curl -X DELETE \
     -H "Authorization: Bearer YOUR_ADMIN_TOKEN" \
     "https://your-domain.com/api/v1/admin/indicators?older_than=90d"

# Delete by source
curl -X DELETE \
     -H "Authorization: Bearer YOUR_ADMIN_TOKEN" \
     "https://your-domain.com/api/v1/admin/indicators?source=test"
```

---

## Synchronization

### Sync Schedule

**Default Schedule**:
- MISP: Every 6 hours
- OTX: Every 6 hours
- Offset: 30 minutes between feeds

**Modify Sync Schedule**:

```yaml
# config/threat_intel.yaml
scheduler:
  misp_sync_interval_hours: 4  # Every 4 hours
  otx_sync_interval_hours: 6   # Every 6 hours
  sync_on_startup: true
  max_concurrent_syncs: 2
```

**Cron-based Schedule** (Alternative):

```bash
# Add to crontab
# Sync MISP every 6 hours
0 */6 * * * curl -X POST -H "Authorization: Bearer TOKEN" \
            https://your-domain.com/api/v1/threat-feed/sync -d '{"sources":["misp"]}'

# Sync OTX every 6 hours (offset by 30 minutes)
30 */6 * * * curl -X POST -H "Authorization: Bearer TOKEN" \
             https://your-domain.com/api/v1/threat-feed/sync -d '{"sources":["otx"]}'
```

### Sync Process

**Sync Workflow**:
1. **Fetch** - Retrieve new indicators from source
2. **Validate** - Check indicator format and quality
3. **Deduplicate** - Remove duplicate indicators
4. **Enrich** - Add metadata and context
5. **Store** - Save to local database
6. **Index** - Update search indexes
7. **Notify** - Send sync completion notification

**Monitor Sync Progress**:

```bash
# Get sync job status
curl -H "Authorization: Bearer YOUR_ADMIN_TOKEN" \
     https://your-domain.com/api/v1/threat-feed/sync/{job_id}/status

# Response:
{
  "job_id": "sync_abc123",
  "status": "in_progress",
  "progress": 65,
  "indicators_processed": 6500,
  "indicators_added": 234,
  "indicators_updated": 89,
  "errors": 0
}
```

### Sync Errors

**Common Sync Errors**:

| Error | Cause | Solution |
|-------|-------|----------|
| `AUTH_FAILED` | Invalid API key | Verify API key |
| `CONNECTION_TIMEOUT` | Network issue | Check connectivity |
| `RATE_LIMIT_EXCEEDED` | Too many requests | Reduce sync frequency |
| `INVALID_RESPONSE` | Malformed data | Check source status |
| `DATABASE_ERROR` | DB connection issue | Check MongoDB |

**View Sync Errors**:

```bash
# Get recent sync errors
curl -H "Authorization: Bearer YOUR_ADMIN_TOKEN" \
     https://your-domain.com/api/v1/admin/threat-intel/errors?limit=50
```

---

## Monitoring & Maintenance

### Health Checks

**Check Feed Health**:

```bash
# Health check endpoint
curl https://your-domain.com/api/v1/threat-feed/health

# Response:
{
  "status": "healthy",
  "feeds": {
    "misp": {
      "status": "connected",
      "last_sync": "2026-04-13T08:00:00Z",
      "indicators": 15234
    },
    "otx": {
      "status": "connected",
      "last_sync": "2026-04-13T08:30:00Z",
      "indicators": 8765
    }
  }
}
```

### Metrics & Analytics

**Key Metrics**:
- Indicator count by source
- Sync success rate
- Average sync duration
- Indicator age distribution
- Detection hit rate

**View Metrics Dashboard**:
1. Navigate to Admin → Threat Intelligence → Metrics
2. View graphs and statistics
3. Export metrics as CSV

**Prometheus Metrics**:

```
# Indicator counts
threat_intel_indicators_total{source="misp"} 15234
threat_intel_indicators_total{source="otx"} 8765

# Sync metrics
threat_intel_sync_duration_seconds{source="misp"} 45.2
threat_intel_sync_success_total{source="misp"} 156
threat_intel_sync_errors_total{source="misp"} 2

# Detection metrics
threat_intel_detections_total{source="misp"} 89
threat_intel_detections_total{source="otx"} 45
```

### Database Maintenance

**Clean Old Indicators**:

```bash
# Delete indicators older than 90 days
curl -X DELETE \
     -H "Authorization: Bearer YOUR_ADMIN_TOKEN" \
     "https://your-domain.com/api/v1/admin/indicators/cleanup?older_than=90d"
```

**Rebuild Indexes**:

```bash
# Rebuild search indexes
curl -X POST \
     -H "Authorization: Bearer YOUR_ADMIN_TOKEN" \
     https://your-domain.com/api/v1/admin/indicators/reindex
```

**Database Statistics**:

```bash
# Get database stats
curl -H "Authorization: Bearer YOUR_ADMIN_TOKEN" \
     https://your-domain.com/api/v1/admin/threat-intel/stats

# Response:
{
  "total_indicators": 23999,
  "by_type": {
    "url": 12000,
    "domain": 8000,
    "ip": 3999
  },
  "by_source": {
    "misp": 15234,
    "otx": 8765
  },
  "database_size_mb": 450,
  "oldest_indicator": "2025-01-15T00:00:00Z",
  "newest_indicator": "2026-04-13T08:30:00Z"
}
```

---

## Troubleshooting

### MISP Connection Issues

**Problem**: Cannot connect to MISP

**Diagnosis**:
```bash
# Test MISP connectivity
curl -v https://your-misp-instance.com

# Test MISP API
curl -H "Authorization: YOUR_MISP_API_KEY" \
     https://your-misp-instance.com/servers/getPyMISPVersion.json
```

**Solutions**:
1. Verify MISP URL is correct
2. Check API key is valid
3. Verify SSL certificate (or disable SSL verification for testing)
4. Check firewall rules
5. Verify MISP instance is running

### OTX Connection Issues

**Problem**: OTX sync failing

**Diagnosis**:
```bash
# Test OTX API
curl -H "X-OTX-API-KEY: YOUR_OTX_API_KEY" \
     https://otx.alienvault.com/api/v1/user/me
```

**Solutions**:
1. Verify API key is correct
2. Check rate limits (60 requests/hour for free tier)
3. Verify internet connectivity
4. Check OTX service status

### Sync Performance Issues

**Problem**: Sync takes too long

**Solutions**:
1. **Reduce indicator volume**:
   - Add more restrictive filters
   - Limit date range
   - Filter by tags

2. **Optimize database**:
   - Add indexes
   - Increase connection pool
   - Use SSD storage

3. **Parallel processing**:
   ```yaml
   scheduler:
     max_concurrent_syncs: 4
     batch_size: 1000
   ```

### Duplicate Indicators

**Problem**: Same indicator from multiple sources

**Solution**: Enable deduplication

```yaml
local_database:
  deduplication: true
  dedup_strategy: "keep_highest_confidence"
```

---

## Best Practices

### Security

1. **Protect API Keys**:
   - Store in environment variables or secrets manager
   - Never commit to version control
   - Rotate regularly (every 90 days)

2. **Use TLS/SSL**:
   - Always use HTTPS for feed connections
   - Verify SSL certificates
   - Use certificate pinning if possible

3. **Access Control**:
   - Limit admin access
   - Use role-based access control (RBAC)
   - Audit admin actions

### Performance

1. **Optimize Sync Schedule**:
   - Sync during off-peak hours
   - Stagger feed syncs
   - Use incremental syncs when possible

2. **Database Optimization**:
   - Regular index maintenance
   - Archive old indicators
   - Monitor database size

3. **Caching**:
   - Cache frequently accessed indicators
   - Use Redis for hot data
   - Implement TTL for cache entries

### Data Quality

1. **Validate Indicators**:
   - Check format and syntax
   - Verify confidence scores
   - Remove false positives

2. **Enrich Data**:
   - Add context and metadata
   - Correlate with internal data
   - Tag appropriately

3. **Regular Review**:
   - Review indicator effectiveness
   - Remove stale indicators
   - Update confidence scores

### Monitoring

1. **Set Up Alerts**:
   - Sync failures
   - High error rates
   - Database issues
   - API rate limits

2. **Track Metrics**:
   - Indicator growth rate
   - Detection hit rate
   - Sync performance
   - False positive rate

3. **Regular Audits**:
   - Review feed configurations
   - Check indicator quality
   - Verify sync schedules

---

## Support

For threat intelligence issues:
- **Documentation**: https://docs.phishing-detection.com/threat-intel
- **Email**: threat-intel@phishing-detection.com
- **Community**: https://community.phishing-detection.com

---

**Document Version**: 1.0
**Last Updated**: 2026-04-13
**Author**: Phishing Detection System Team
