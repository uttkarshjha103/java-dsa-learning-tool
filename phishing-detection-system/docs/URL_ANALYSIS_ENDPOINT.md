# URL Analysis Endpoint Documentation

## Overview

The URL Analysis endpoint (`POST /api/v1/analyze/url`) provides real-time phishing detection for URLs with a guaranteed response time of **<100ms**. It integrates multiple detection engines to provide comprehensive analysis including URL structure validation, domain reputation scoring, SSL/TLS validation, redirect chain analysis, and threat intelligence matching.

## Performance Characteristics

- **Response Time**: <100ms for 95% of requests
- **Parallel Execution**: All detection engines run in parallel
- **Caching**: 24-hour Redis cache for identical URLs
- **Timeout Handling**: Graceful degradation if engines timeout
- **Scalability**: Horizontal scaling with load balancing

## Endpoint Details

### URL
```
POST /api/v1/analyze/url
```

### Authentication
- **Required**: Yes (Bearer token or API key)
- **Type**: OAuth 2.0 or API Key

### Request Headers
```
Authorization: Bearer <token>
Content-Type: application/json
```

### Request Body

```json
{
  "url": "https://secure-paypal-verify.com/login",
  "context": {
    "source": "browser_extension",
    "user_agent": "Mozilla/5.0..."
  },
  "use_cache": true
}
```

**Parameters:**
- `url` (string, required): URL to analyze. Must start with `http://` or `https://`
- `context` (object, optional): Additional context about the request
  - `source` (string): Source of the request (e.g., "browser_extension", "email_plugin")
  - `user_agent` (string): User agent string
  - `referrer` (string): Referrer URL
- `use_cache` (boolean, optional, default: true): Whether to use cached results

### Response

```json
{
  "scan_id": "550e8400-e29b-41d4-a716-446655440000",
  "url": "https://secure-paypal-verify.com/login",
  "verdict": "PHISHING",
  "confidence": 0.92,
  "risk_score": 85.5,
  "url_analysis": {
    "url": "https://secure-paypal-verify.com/login",
    "is_phishing": true,
    "confidence": 0.88,
    "risk_score": 82.0,
    "domain_age": 45,
    "ssl_valid": true,
    "redirect_chains": 0,
    "suspicious_characters": ["hyphen_in_domain"],
    "analysis_time_ms": 35
  },
  "threat_intel_matches": ["MISP", "OTX"],
  "recommended_action": "BLOCK - High confidence phishing detected",
  "timestamp": "2024-01-15T10:30:45.123456",
  "analysis_time_ms": 42
}
```

**Response Fields:**
- `scan_id` (string): Unique identifier for this analysis scan
- `url` (string): The URL that was analyzed
- `verdict` (string): Detection verdict - one of:
  - `PHISHING`: URL is identified as phishing
  - `LEGITIMATE`: URL appears to be legitimate
  - `SUSPICIOUS`: URL has some phishing indicators but not conclusive
- `confidence` (number): Confidence score for the verdict (0-1)
- `risk_score` (number): Overall risk score (0-100)
- `url_analysis` (object): Detailed URL structure analysis
  - `is_phishing` (boolean): Whether URL is phishing
  - `confidence` (number): Confidence of URL analysis (0-1)
  - `risk_score` (number): Risk score from URL analysis (0-100)
  - `domain_age` (number): Age of domain in days
  - `ssl_valid` (boolean): Whether SSL certificate is valid
  - `redirect_chains` (number): Number of redirects detected
  - `suspicious_characters` (array): List of suspicious characters found
  - `analysis_time_ms` (number): Time taken for URL analysis
- `threat_intel_matches` (array): Sources that matched threat intelligence
- `recommended_action` (string): Recommended action for the URL
- `timestamp` (string): ISO 8601 timestamp of analysis
- `analysis_time_ms` (number): Total analysis time in milliseconds

### Status Codes

- `200 OK`: Analysis completed successfully
- `400 Bad Request`: Invalid URL format or missing required fields
- `401 Unauthorized`: Missing or invalid authentication token
- `429 Too Many Requests`: Rate limit exceeded
- `500 Internal Server Error`: Server error during analysis

## Verdict Logic

The endpoint determines the verdict based on signals from multiple detection engines:

### Phishing (verdict = "PHISHING")
- 70% or more of detection engines indicate phishing
- High confidence score (typically >0.85)
- Multiple threat intelligence matches

### Legitimate (verdict = "LEGITIMATE")
- Less than 40% of detection engines indicate phishing
- Low risk score (typically <30)
- No threat intelligence matches
- Valid SSL certificate and established domain

### Suspicious (verdict = "SUSPICIOUS")
- 40-70% of detection engines indicate phishing
- Mixed signals from different engines
- Some threat indicators but not conclusive
- Requires user verification

## Detection Engines

The endpoint uses the following detection engines in parallel:

### 1. URL Structure Analysis
- Validates URL format and encoding
- Detects homograph attacks and typosquatting
- Identifies suspicious characters and patterns
- Checks for IP addresses in URLs
- Detects URL shorteners and redirects

### 2. Domain Reputation Scoring
- Queries domain reputation databases
- Checks domain age and registration details
- Validates domain ownership
- Identifies newly registered domains
- Detects domain abuse patterns

### 3. SSL/TLS Validation
- Validates SSL certificate validity
- Checks certificate chain
- Identifies self-signed certificates
- Detects certificate mismatches
- Verifies certificate authority

### 4. Redirect Chain Analysis
- Detects redirect chains
- Identifies suspicious redirects
- Validates redirect destinations
- Detects redirect loops
- Checks for open redirects

### 5. Threat Intelligence Integration
- Queries MISP for threat indicators
- Queries AlienVault OTX for threat feeds
- Correlates with local threat database
- Identifies known phishing domains
- Detects campaign-related domains

## Performance Optimization

### Parallel Execution
All detection engines run in parallel to minimize response time:
- URL Analysis: 40ms timeout
- Domain Reputation: 30ms timeout
- Threat Intelligence: 20ms timeout
- Total: 90ms timeout (10ms buffer)

### Caching Strategy
- **Cache Key**: `url_analysis:{url}`
- **TTL**: 24 hours
- **Hit Rate**: Typically >80% for repeated URLs
- **Storage**: Redis

### Timeout Handling
If an engine times out:
- Analysis continues with available results
- Graceful degradation to conservative verdict
- Timeout logged for monitoring
- Result still returned within 100ms

## Error Handling

### Invalid URL Format
```json
{
  "detail": "Invalid URL: URL must start with http:// or https://"
}
```

### Rate Limit Exceeded
```json
{
  "detail": "Rate limit exceeded. Maximum 100 requests per minute."
}
```

### Analysis Timeout
```json
{
  "scan_id": "550e8400-e29b-41d4-a716-446655440000",
  "url": "https://example.com",
  "verdict": "SUSPICIOUS",
  "confidence": 0.5,
  "risk_score": 50.0,
  "recommended_action": "TIMEOUT - Analysis exceeded time limit, treating as suspicious",
  "analysis_time_ms": 98
}
```

## Usage Examples

### cURL
```bash
curl -X POST https://api.phishing-detection.com/api/v1/analyze/url \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://secure-paypal-verify.com/login",
    "use_cache": true
  }'
```

### Python
```python
import requests

url = "https://api.phishing-detection.com/api/v1/analyze/url"
headers = {
    "Authorization": "Bearer YOUR_TOKEN",
    "Content-Type": "application/json"
}
data = {
    "url": "https://secure-paypal-verify.com/login",
    "use_cache": True
}

response = requests.post(url, headers=headers, json=data)
result = response.json()

if result["verdict"] == "PHISHING":
    print(f"Phishing detected with {result['confidence']*100:.1f}% confidence")
    print(f"Recommended action: {result['recommended_action']}")
```

### JavaScript
```javascript
const url = "https://api.phishing-detection.com/api/v1/analyze/url";
const token = "YOUR_TOKEN";

const response = await fetch(url, {
  method: "POST",
  headers: {
    "Authorization": `Bearer ${token}`,
    "Content-Type": "application/json"
  },
  body: JSON.stringify({
    url: "https://secure-paypal-verify.com/login",
    use_cache: true
  })
});

const result = await response.json();
console.log(`Verdict: ${result.verdict}`);
console.log(`Confidence: ${(result.confidence * 100).toFixed(1)}%`);
```

## Rate Limiting

- **Default Limit**: 100 requests per minute per user
- **Burst Limit**: 10 requests per second
- **Headers**:
  - `X-RateLimit-Limit`: Maximum requests per minute
  - `X-RateLimit-Remaining`: Remaining requests
  - `X-RateLimit-Reset`: Unix timestamp when limit resets

## Monitoring & Metrics

### Key Metrics
- **Response Time (p50, p95, p99)**: Tracked in milliseconds
- **Cache Hit Rate**: Percentage of requests served from cache
- **Detection Accuracy**: Percentage of correct verdicts
- **False Positive Rate**: Percentage of legitimate URLs marked as phishing
- **False Negative Rate**: Percentage of phishing URLs marked as legitimate

### Logging
All requests are logged with:
- Timestamp
- User ID
- URL analyzed
- Verdict and confidence
- Response time
- Cache hit/miss
- Error details (if any)

## Best Practices

1. **Use Caching**: Enable caching for repeated URLs to improve performance
2. **Batch Requests**: For multiple URLs, consider using the batch endpoint
3. **Handle Timeouts**: Implement retry logic with exponential backoff
4. **Monitor Metrics**: Track false positives and negatives for model improvement
5. **Provide Context**: Include context information for better analysis
6. **Report Feedback**: Submit user feedback to improve detection accuracy

## Troubleshooting

### High Response Times
- Check network latency
- Verify Redis cache is working
- Monitor detection engine performance
- Check for rate limiting

### Unexpected Verdicts
- Verify URL is correctly formatted
- Check threat intelligence feeds are up-to-date
- Review URL analysis details
- Submit feedback for model improvement

### Rate Limit Errors
- Implement exponential backoff
- Use batch endpoint for multiple URLs
- Contact support for higher limits

## Support

For issues or questions:
- Email: support@phishing-detection.com
- Documentation: https://docs.phishing-detection.com
- Status Page: https://status.phishing-detection.com
