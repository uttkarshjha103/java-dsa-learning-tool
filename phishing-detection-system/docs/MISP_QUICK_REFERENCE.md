# MISP Integration - Quick Reference

## Setup

### 1. Configure Environment

```env
MISP_URL=https://misp.example.com
MISP_API_KEY=your-api-key-here
```

### 2. Import Services

```python
from app.services.misp_client import MISPClient
from app.services.threat_intelligence_service import ThreatIntelligenceService
```

## Common Tasks

### Query a Domain

```python
client = MISPClient(misp_url, api_key)
result = await client.query_domain("example.com")
print(f"Found: {result.found}, Confidence: {result.confidence}")
```

### Query Multiple Indicators

```python
indicators = ["example.com", "192.168.1.1", "user@example.com"]
results = await client.query_multiple(indicators)
```

### Query with Threat Intelligence Service

```python
service = ThreatIntelligenceService(misp_client)
matches = await service.query_domain("example.com")
for match in matches:
    print(f"{match['source']}: {match['threat_level']}")
```

### Store Threat Indicator

```python
await service.store_threat_indicator(
    indicator="malicious.com",
    indicator_type="domain",
    threat_level="high",
    confidence=0.95,
    source="MISP"
)
```

## Indicator Types

| Type | Example | Method |
|------|---------|--------|
| Domain | example.com | `query_domain()` |
| URL | https://example.com/path | `query_url()` |
| IP | 192.168.1.1 | `query_ip()` |
| Email | user@example.com | `query_email()` |
| Hash | 5d41402abc4b2a76... | `query_hash()` |

## Threat Levels

| Level | ID | Meaning |
|-------|----|---------| 
| high | 1 | Critical threat |
| medium | 2 | Moderate threat |
| low | 3 | Low threat |
| undefined | 4 | Unknown threat |

## Caching

```python
# Query with cache (default)
result = await client.query_indicator("example.com", use_cache=True)

# Query without cache
result = await client.query_indicator("example.com", use_cache=False)

# Clear cache
client.clear_cache()
```

## Error Handling

```python
try:
    result = await client.query_domain("example.com")
except Exception as e:
    print(f"Error: {e}")
    # Service returns empty results on error
```

## Testing

```bash
# Run all MISP tests
pytest tests/test_misp_integration.py -v

# Run specific test
pytest tests/test_misp_integration.py::TestMISPClient::test_query_domain -v
```

## Data Models

### MISPQueryResult
```python
result.indicator          # The queried indicator
result.indicator_type     # Type of indicator
result.found              # Whether found in MISP
result.confidence         # Confidence score (0-1)
result.events             # List of MISPEvent objects
result.last_updated       # When result was retrieved
```

### ThreatMatch
```python
match["source"]           # Source (e.g., "MISP")
match["indicator"]        # The indicator
match["confidence"]       # Confidence score (0-1)
match["threat_level"]     # Threat level
match["details"]          # Additional details
match["timestamp"]        # When match was found
```

## Integration Example

```python
# Integrate with URL analyzer
from app.services.url_analyzer import URLAnalyzer

analyzer = URLAnalyzer()
threat_service = ThreatIntelligenceService(misp_client)

url = "https://malicious.com/phishing"
url_result = await analyzer.analyze_url(url)
matches = await threat_service.query_url(url)

if matches:
    url_result.threat_intel_matches = matches
    url_result.is_phishing = True
```

## Performance Tips

1. **Use caching** for repeated queries
2. **Batch queries** with `query_multiple()`
3. **Filter results** to relevant indicators
4. **Increase TTL** for stable indicators

## Troubleshooting

| Issue | Solution |
|-------|----------|
| Connection error | Check MISP_URL and network connectivity |
| 401 Unauthorized | Verify MISP_API_KEY is correct |
| Timeout | Increase timeout or check MISP server |
| Empty results | Verify indicator format and MISP data |

## Files

- **Implementation**: `app/services/misp_client.py`
- **Service**: `app/services/threat_intelligence_service.py`
- **Tests**: `tests/test_misp_integration.py`
- **Documentation**: `docs/MISP_INTEGRATION.md`

## Key Classes

- `MISPClient` - Low-level MISP API client
- `ThreatIntelligenceService` - High-level threat intelligence service
- `MISPIndicator` - Single threat indicator
- `MISPEvent` - MISP event with indicators
- `MISPQueryResult` - Query result
- `ThreatMatch` - Threat match from intelligence

---

**Quick Links**:
- [Full Documentation](MISP_INTEGRATION.md)
- [Test Examples](../tests/test_misp_integration.py)
- [Configuration](../config.py)
