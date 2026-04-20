# Phishing Detection System - API Documentation

## Overview

The Phishing Detection System API provides real-time AI/ML-based phishing detection and prevention capabilities. This RESTful API enables developers to integrate advanced phishing detection into their applications, browser extensions, and email clients.

**Base URL**: `http://localhost:8000/api/v1`

**API Version**: 0.1.0

## Table of Contents

1. [Authentication](#authentication)
2. [Rate Limiting](#rate-limiting)
3. [Error Handling](#error-handling)
4. [Endpoints](#endpoints)
   - [Health & Metrics](#health--metrics)
   - [Authentication](#authentication-endpoints)
   - [Detection & Analysis](#detection--analysis)
   - [Domain Reputation](#domain-reputation)
   - [Feedback & Reports](#feedback--reports)
   - [Cache Management](#cache-management)
   - [Email Plugin](#email-plugin)
   - [Threat Feed Scheduler](#threat-feed-scheduler)
   - [Security](#security)
5. [Data Models](#data-models)
6. [Examples](#examples)

---

## Authentication

The API supports two authentication methods:

### 1. OAuth 2.0 (Recommended)

```http
Authorization: Bearer <access_token>
```

**Token Endpoint**: `/api/v1/auth/token`

**Grant Types**:
- `password` - Username/password authentication
- `client_credentials` - Service-to-service authentication

### 2. API Key

```http
X-API-Key: <your_api_key>
```

**API Key Management**: `/api/v1/auth/api-keys`

---

## Rate Limiting

All endpoints are rate-limited to ensure fair usage and system stability.

**Default Limits**:
- **Free Tier**: 100 requests/minute, 1000 requests/hour
- **Standard Tier**: 500 requests/minute, 10000 requests/hour
- **Enterprise Tier**: Custom limits

**Rate Limit Headers**:
```http
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 95
X-RateLimit-Reset: 1640000000
```

**Rate Limit Exceeded Response** (429):
```json
{
  "detail": "Rate limit exceeded. Try again in 60 seconds.",
  "retry_after": 60
}
```

---

## Error Handling

The API uses standard HTTP status codes and returns detailed error messages.

### Error Response Format

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Invalid URL format",
    "details": {
      "field": "url",
      "reason": "URL must start with http:// or https://"
    }
  },
  "request_id": "req_abc123xyz"
}
```

### Common Status Codes

| Code | Description |
|------|-------------|
| 200 | Success |
| 201 | Created |
| 400 | Bad Request - Invalid input |
| 401 | Unauthorized - Missing or invalid authentication |
| 403 | Forbidden - Insufficient permissions |
| 404 | Not Found |
| 422 | Unprocessable Entity - Validation error |
| 429 | Too Many Requests - Rate limit exceeded |
| 500 | Internal Server Error |
| 503 | Service Unavailable |

---

## Endpoints

### Health & Metrics

#### GET /health
Check API health status.

**Response** (200):
```json
{
  "status": "healthy",
  "timestamp": "2026-04-13T10:30:00Z",
  "version": "0.1.0",
  "services": {
    "mongodb": "connected",
    "redis": "connected",
    "gemini_api": "available"
  }
}
```

#### GET /health/detailed
Get detailed health information including dependencies.

**Response** (200):
```json
{
  "status": "healthy",
  "timestamp": "2026-04-13T10:30:00Z",
  "version": "0.1.0",
  "services": {
    "mongodb": {
      "status": "connected",
      "latency_ms": 5,
      "collections": 12
    },
    "redis": {
      "status": "connected",
      "latency_ms": 2,
      "memory_used_mb": 128
    },
    "gemini_api": {
      "status": "available",
      "quota_remaining": 9500
    }
  },
  "system": {
    "cpu_percent": 45.2,
    "memory_percent": 62.8,
    "disk_percent": 38.5
  }
}
```

#### GET /metrics
Prometheus metrics endpoint for monitoring.

**Response** (200):
```
# HELP http_requests_total Total HTTP requests
# TYPE http_requests_total counter
http_requests_total{method="GET",endpoint="/api/v1/detect/url",status="200"} 1523
...
```

---

### Authentication Endpoints

#### POST /auth/token
Obtain an access token.

**Request Body**:
```json
{
  "grant_type": "password",
  "username": "user@example.com",
  "password": "secure_password"
}
```

**Response** (200):
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "expires_in": 3600,
  "refresh_token": "refresh_token_here"
}
```

#### POST /auth/register
Register a new user account.

**Request Body**:
```json
{
  "email": "user@example.com",
  "password": "secure_password",
  "full_name": "John Doe",
  "organization": "Acme Corp"
}
```

**Response** (201):
```json
{
  "user_id": "usr_abc123",
  "email": "user@example.com",
  "api_key": "pk_live_abc123xyz",
  "created_at": "2026-04-13T10:30:00Z"
}
```

#### GET /auth/api-keys
List user's API keys.

**Headers**: `Authorization: Bearer <token>`

**Response** (200):
```json
{
  "api_keys": [
    {
      "key_id": "key_abc123",
      "name": "Production Key",
      "prefix": "pk_live_",
      "created_at": "2026-04-01T00:00:00Z",
      "last_used": "2026-04-13T10:25:00Z",
      "status": "active"
    }
  ]
}
```

---

### Detection & Analysis

#### POST /detect/url
Analyze a URL for phishing indicators.

**Request Body**:
```json
{
  "url": "https://example-phishing-site.com/login",
  "context": {
    "source": "email",
    "user_agent": "Mozilla/5.0..."
  }
}
```

**Response** (200):
```json
{
  "url": "https://example-phishing-site.com/login",
  "risk_score": 0.87,
  "classification": "phishing",
  "confidence": 0.92,
  "analysis": {
    "url_structure": {
      "suspicious_patterns": ["login", "verify"],
      "domain_age_days": 3,
      "ssl_valid": false
    },
    "visual_analysis": {
      "fake_login_page": true,
      "logo_misuse": true,
      "similarity_to_legitimate": 0.85
    },
    "threat_intelligence": {
      "known_phishing": false,
      "related_campaigns": []
    },
    "nlp_analysis": {
      "phishing_intent": 0.89,
      "ai_generated": 0.45
    }
  },
  "recommendations": [
    "Block this URL",
    "Report to security team",
    "Warn users"
  ],
  "analysis_time_ms": 87,
  "request_id": "req_abc123"
}
```

#### POST /detect/email
Analyze an email for phishing indicators.

**Request Body**:
```json
{
  "subject": "Urgent: Verify your account",
  "body": "Click here to verify...",
  "sender": "noreply@suspicious-domain.com",
  "headers": {
    "From": "noreply@suspicious-domain.com",
    "Reply-To": "attacker@evil.com"
  },
  "links": [
    "https://phishing-site.com/verify"
  ]
}
```

**Response** (200):
```json
{
  "risk_score": 0.91,
  "classification": "phishing",
  "confidence": 0.95,
  "analysis": {
    "sender_analysis": {
      "spoofing_detected": true,
      "domain_reputation": 0.15,
      "spf_valid": false,
      "dkim_valid": false
    },
    "content_analysis": {
      "phishing_intent": 0.93,
      "urgency_indicators": ["urgent", "verify", "immediately"],
      "suspicious_patterns": ["click here", "verify account"]
    },
    "link_analysis": {
      "suspicious_links": 1,
      "redirect_chains": 0,
      "known_phishing_domains": 0
    }
  },
  "recommendations": [
    "Move to spam",
    "Block sender",
    "Report as phishing"
  ],
  "analysis_time_ms": 124,
  "request_id": "req_def456"
}
```

#### POST /detect/sms
Analyze an SMS message for phishing indicators.

**Request Body**:
```json
{
  "message": "Your package is waiting. Click: http://bit.ly/abc123",
  "sender": "+1234567890",
  "timestamp": "2026-04-13T10:30:00Z"
}
```

**Response** (200):
```json
{
  "risk_score": 0.78,
  "classification": "suspicious",
  "confidence": 0.85,
  "analysis": {
    "content_analysis": {
      "phishing_intent": 0.82,
      "urgency_indicators": [],
      "suspicious_patterns": ["click", "package"]
    },
    "link_analysis": {
      "shortened_urls": 1,
      "redirect_destination": "http://phishing-site.com/package",
      "destination_risk_score": 0.89
    },
    "sender_analysis": {
      "known_sender": false,
      "reputation": 0.3
    }
  },
  "recommendations": [
    "Do not click links",
    "Delete message",
    "Block sender"
  ],
  "analysis_time_ms": 95,
  "request_id": "req_ghi789"
}
```

#### POST /detect/batch
Analyze multiple URLs in a single request.

**Request Body**:
```json
{
  "urls": [
    "https://example1.com",
    "https://example2.com",
    "https://example3.com"
  ],
  "options": {
    "include_visual_analysis": false,
    "priority": "normal"
  }
}
```

**Response** (200):
```json
{
  "results": [
    {
      "url": "https://example1.com",
      "risk_score": 0.12,
      "classification": "safe",
      "confidence": 0.98
    },
    {
      "url": "https://example2.com",
      "risk_score": 0.89,
      "classification": "phishing",
      "confidence": 0.94
    },
    {
      "url": "https://example3.com",
      "risk_score": 0.45,
      "classification": "suspicious",
      "confidence": 0.76
    }
  ],
  "total_analyzed": 3,
  "analysis_time_ms": 245,
  "request_id": "req_batch_123"
}
```

---

### Domain Reputation

#### GET /reputation/domain/{domain}
Get reputation score for a domain.

**Parameters**:
- `domain` (path) - Domain name (e.g., "example.com")

**Response** (200):
```json
{
  "domain": "example.com",
  "reputation_score": 0.95,
  "classification": "trusted",
  "analysis": {
    "domain_age_days": 9125,
    "ssl_valid": true,
    "whois_privacy": false,
    "threat_intelligence": {
      "known_malicious": false,
      "reported_count": 0
    },
    "historical_data": {
      "total_scans": 15234,
      "phishing_detections": 0,
      "last_scan": "2026-04-13T09:00:00Z"
    }
  },
  "cached": true,
  "cache_age_seconds": 120
}
```

#### POST /reputation/lookup
Bulk domain reputation lookup.

**Request Body**:
```json
{
  "domains": [
    "example.com",
    "suspicious-site.com",
    "phishing-domain.com"
  ]
}
```

**Response** (200):
```json
{
  "results": [
    {
      "domain": "example.com",
      "reputation_score": 0.95,
      "classification": "trusted"
    },
    {
      "domain": "suspicious-site.com",
      "reputation_score": 0.42,
      "classification": "suspicious"
    },
    {
      "domain": "phishing-domain.com",
      "reputation_score": 0.08,
      "classification": "malicious"
    }
  ]
}
```

---

### Feedback & Reports

#### POST /feedback
Submit feedback on a detection result.

**Request Body**:
```json
{
  "request_id": "req_abc123",
  "feedback_type": "false_positive",
  "url": "https://example.com",
  "comments": "This is a legitimate site",
  "user_email": "user@example.com"
}
```

**Response** (201):
```json
{
  "feedback_id": "fb_xyz789",
  "status": "received",
  "message": "Thank you for your feedback. Our team will review it.",
  "created_at": "2026-04-13T10:30:00Z"
}
```

#### POST /reports/phishing
Report a phishing attempt.

**Request Body**:
```json
{
  "url": "https://phishing-site.com",
  "type": "email",
  "description": "Received phishing email pretending to be from bank",
  "evidence": {
    "email_subject": "Urgent: Verify your account",
    "sender": "noreply@phishing-site.com"
  },
  "reporter_email": "user@example.com"
}
```

**Response** (201):
```json
{
  "report_id": "rpt_abc123",
  "status": "submitted",
  "message": "Report received. We will investigate and take action.",
  "tracking_url": "https://api.example.com/reports/rpt_abc123/status",
  "created_at": "2026-04-13T10:30:00Z"
}
```

#### GET /reports/{report_id}
Get status of a phishing report.

**Parameters**:
- `report_id` (path) - Report ID

**Response** (200):
```json
{
  "report_id": "rpt_abc123",
  "status": "investigating",
  "created_at": "2026-04-13T10:30:00Z",
  "updated_at": "2026-04-13T11:00:00Z",
  "actions_taken": [
    "URL added to blocklist",
    "Notified hosting provider"
  ]
}
```

---

### Cache Management

#### GET /cache/stats
Get cache statistics.

**Headers**: `Authorization: Bearer <token>`

**Response** (200):
```json
{
  "total_keys": 15234,
  "memory_used_mb": 128.5,
  "hit_rate": 0.87,
  "miss_rate": 0.13,
  "evictions": 234,
  "categories": {
    "domain_reputation": 8500,
    "url_analysis": 5234,
    "threat_intelligence": 1500
  }
}
```

#### DELETE /cache/clear
Clear cache (admin only).

**Headers**: `Authorization: Bearer <admin_token>`

**Query Parameters**:
- `category` (optional) - Cache category to clear

**Response** (200):
```json
{
  "message": "Cache cleared successfully",
  "keys_deleted": 15234
}
```

---

### Email Plugin

#### POST /email-plugin/analyze
Analyze email content (optimized for email plugins).

**Request Body**:
```json
{
  "email_id": "msg_abc123",
  "subject": "Important notification",
  "body_html": "<html>...</html>",
  "body_text": "Plain text version...",
  "sender": "sender@example.com",
  "recipients": ["user@example.com"],
  "headers": {},
  "attachments": []
}
```

**Response** (200):
```json
{
  "email_id": "msg_abc123",
  "risk_score": 0.23,
  "classification": "safe",
  "suspicious_links": [],
  "sender_analysis": {
    "spoofing_detected": false,
    "reputation": 0.92
  },
  "recommendations": []
}
```

#### POST /email-plugin/highlight-links
Get suspicious links to highlight in email.

**Request Body**:
```json
{
  "links": [
    "https://example.com",
    "https://suspicious-site.com"
  ]
}
```

**Response** (200):
```json
{
  "highlighted_links": [
    {
      "url": "https://suspicious-site.com",
      "risk_score": 0.78,
      "reason": "Domain registered recently, suspicious patterns detected"
    }
  ]
}
```

---

### Threat Feed Scheduler

#### GET /threat-feed/status
Get threat feed synchronization status.

**Headers**: `Authorization: Bearer <token>`

**Response** (200):
```json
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
  "sync_intervals": {
    "misp_hours": 6,
    "otx_hours": 6
  }
}
```

#### POST /threat-feed/sync
Trigger manual threat feed synchronization (admin only).

**Headers**: `Authorization: Bearer <admin_token>`

**Request Body**:
```json
{
  "sources": ["misp", "otx"]
}
```

**Response** (202):
```json
{
  "message": "Synchronization started",
  "job_id": "sync_abc123",
  "status_url": "/api/v1/threat-feed/sync/sync_abc123/status"
}
```

---

### Security

#### POST /security/audit-log
Query audit logs (admin only).

**Headers**: `Authorization: Bearer <admin_token>`

**Request Body**:
```json
{
  "start_date": "2026-04-01T00:00:00Z",
  "end_date": "2026-04-13T23:59:59Z",
  "event_types": ["login", "api_key_created"],
  "user_id": "usr_abc123"
}
```

**Response** (200):
```json
{
  "logs": [
    {
      "event_id": "evt_123",
      "event_type": "login",
      "user_id": "usr_abc123",
      "timestamp": "2026-04-13T10:00:00Z",
      "ip_address": "192.168.1.1",
      "user_agent": "Mozilla/5.0...",
      "status": "success"
    }
  ],
  "total": 1,
  "page": 1,
  "per_page": 50
}
```

---

## Data Models

### Risk Score

Risk scores range from 0.0 (safe) to 1.0 (definitely phishing):

| Range | Classification | Action |
|-------|---------------|--------|
| 0.0 - 0.3 | Safe | Allow |
| 0.3 - 0.6 | Suspicious | Warn user |
| 0.6 - 0.8 | Likely Phishing | Block with override |
| 0.8 - 1.0 | Phishing | Block |

### Classification Types

- `safe` - No phishing indicators detected
- `suspicious` - Some indicators present, requires caution
- `phishing` - High confidence phishing attempt
- `malicious` - Known malicious content

---

## Examples

### cURL Examples

#### Analyze URL
```bash
curl -X POST "http://localhost:8000/api/v1/detect/url" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://example.com"
  }'
```

#### Get Domain Reputation
```bash
curl -X GET "http://localhost:8000/api/v1/reputation/domain/example.com" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

### Python Examples

```python
import requests

# Initialize client
API_BASE = "http://localhost:8000/api/v1"
API_KEY = "your_api_key_here"

headers = {
    "X-API-Key": API_KEY,
    "Content-Type": "application/json"
}

# Analyze URL
response = requests.post(
    f"{API_BASE}/detect/url",
    headers=headers,
    json={"url": "https://example.com"}
)

result = response.json()
print(f"Risk Score: {result['risk_score']}")
print(f"Classification: {result['classification']}")
```

### JavaScript Examples

```javascript
const API_BASE = 'http://localhost:8000/api/v1';
const API_KEY = 'your_api_key_here';

// Analyze URL
async function analyzeURL(url) {
  const response = await fetch(`${API_BASE}/detect/url`, {
    method: 'POST',
    headers: {
      'X-API-Key': API_KEY,
      'Content-Type': 'application/json'
    },
    body: JSON.stringify({ url })
  });
  
  const result = await response.json();
  console.log('Risk Score:', result.risk_score);
  console.log('Classification:', result.classification);
  return result;
}

analyzeURL('https://example.com');
```

---

## OpenAPI/Swagger UI

Interactive API documentation is available at:

**Swagger UI**: `http://localhost:8000/docs`
**ReDoc**: `http://localhost:8000/redoc`
**OpenAPI JSON**: `http://localhost:8000/openapi.json`

---

## Support

For API support, please contact:
- **Email**: api-support@phishing-detection.com
- **Documentation**: https://docs.phishing-detection.com
- **Status Page**: https://status.phishing-detection.com

---

## Changelog

### Version 0.1.0 (2026-04-13)
- Initial API release
- URL, email, and SMS analysis endpoints
- Domain reputation lookup
- Feedback and reporting system
- Threat intelligence integration
- Email plugin support
- Cache management
- Comprehensive monitoring and metrics
