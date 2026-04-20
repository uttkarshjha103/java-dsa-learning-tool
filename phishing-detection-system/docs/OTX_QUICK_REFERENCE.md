# OTX Integration Quick Reference

## Setup

1. Get API key from https://otx.alienvault.com
2. Add to `.env`:
   ```env
   OTX_API_KEY=your-api-key
   ```

## Basic Usage

```python
from app.services.otx_client import OTXClient

client = OTXClient(api_key="your-api-key")

# Query domain
async with client:
    result = await client.query_domain("example.com")
    print(f"Found: {result.found}, Confidence: {result.confidence}")
```

## Query Methods

| Method | Example |
|--------|---------|
| `query_domain()` | `await client.query_domain("example.com")` |
| `query_url()` | `await client.query_url("https://example.com")` |
| `query_ip()` | `await client.query_ip("192.168.1.1")` |
| `query_email()` | `await client.query_email("user@example.com")` |
| `query_hash()` | `await client.query_hash("5d41402abc4b2a76...")` |
| `query_multiple()` | `await client.query_multiple(["domain1.com", "domain2.com"])` |

## Threat Intelligence Service

```python
from app.services.threat_intelligence_service import ThreatIntelligenceService
from app.services.otx_client import OTXClient

otx = OTXClient(api_key="your-api-key")
ti_service = ThreatIntelligenceService(otx_client=otx)

# Query from all sources
matches = await ti_service.query_indicator("example.com")

# Sync feeds
result = await ti_service.sync_threat_feeds()
```

## Response Structure

```python
OTXQueryResult:
  - indicator: str
  - indicator_type: str
  - found: bool
  - confidence: float (0-1)
  - pulses: List[OTXPulse]
  - reputation: int
  - last_updated: datetime

OTXPulse:
  - pulse_id: str
  - name: str
  - description: str
  - author_name: str
  - tags: List[str]
  - indicators: List[OTXIndicator]
```

## Threat Levels

Based on pulse tags:
- **HIGH**: malware, botnet, ransomware
- **MEDIUM**: phishing, suspicious
- **LOW**: other

## Caching

- Default: 24-hour cache
- Bypass: `use_cache=False`
- Clear: `client.clear_cache()`

## Error Handling

```python
try:
    result = await client.query_domain("example.com")
except Exception as e:
    logger.error(f"OTX error: {e}")
    # Returns empty result with found=False
```

## Tests

```bash
pytest tests/test_otx_integration.py -v
pytest tests/test_threat_intelligence_otx.py -v
```

## Common Issues

| Issue | Solution |
|-------|----------|
| 401 Unauthorized | Check API key in .env |
| 429 Too Many Requests | Implement throttling or upgrade account |
| Timeout | Increase timeout or check network |
| No results | Normal - not all indicators in OTX |

## API Rate Limits

- Free: 5 requests/minute
- Premium: Higher limits

## Documentation

- Full guide: `docs/OTX_INTEGRATION.md`
- API docs: https://otx.alienvault.com/api
