# MISP Integration Guide

## Overview

This document describes the MISP (Malware Information Sharing Platform) API integration for threat intelligence queries in the phishing detection system.

## What is MISP?

MISP is an open-source threat intelligence platform that allows organizations to share indicators of compromise (IoCs) and threat data. It provides:

- Centralized threat intelligence database
- Collaborative threat sharing
- Structured threat data (events, attributes, indicators)
- REST API for programmatic access
- Support for multiple indicator types (domains, URLs, IPs, emails, hashes)

## Architecture

### Components

1. **MISPClient** (`app/services/misp_client.py`)
   - Low-level MISP API client
   - Handles HTTP communication with MISP server
   - Manages caching and error handling
   - Supports multiple indicator types

2. **ThreatIntelligenceService** (`app/services/threat_intelligence_service.py`)
   - High-level threat intelligence aggregation
   - Integrates MISP with local threat database
   - Provides unified query interface
   - Manages threat feed synchronization

### Data Models

#### IndicatorType
Supported indicator types for MISP queries:
- `DOMAIN` - Domain names
- `URL` - Full URLs
- `IP` - IP addresses (IPv4/IPv6)
- `EMAIL` - Email addresses
- `HASH` - File hashes (MD5, SHA1, SHA256)
- `HOSTNAME` - Hostnames

#### MISPIndicator
Represents a single threat indicator from MISP:
```python
class MISPIndicator(BaseModel):
    type: str                    # Indicator type
    value: str                   # Indicator value
    timestamp: datetime          # When indicator was created
    distribution: int            # Distribution level
    threat_level_id: int         # Threat level (1=high, 2=medium, 3=low, 4=undefined)
    analysis: int                # Analysis status
    uuid: Optional[str]          # Unique identifier
    event_id: Optional[int]      # Associated event ID
    comment: Optional[str]       # Additional comments
    tags: List[str]              # Associated tags
    to_ids: bool                 # Whether indicator should be used for IDS
```

#### MISPEvent
Represents a MISP event containing multiple indicators:
```python
class MISPEvent(BaseModel):
    event_id: int                # Event ID
    uuid: str                    # Unique identifier
    timestamp: datetime          # Event timestamp
    distribution: int            # Distribution level
    threat_level_id: int         # Threat level
    analysis: int                # Analysis status
    info: str                    # Event description
    indicators: List[MISPIndicator]  # Associated indicators
    tags: List[str]              # Event tags
```

#### MISPQueryResult
Result of a MISP query:
```python
class MISPQueryResult(BaseModel):
    indicator: str               # Queried indicator
    indicator_type: str          # Type of indicator
    found: bool                  # Whether indicator was found
    confidence: float            # Confidence score (0-1)
    events: List[MISPEvent]      # Associated events
    last_updated: datetime       # When result was retrieved
    source: str                  # Source (always "MISP")
```

#### ThreatMatch
Represents a threat match from threat intelligence:
```python
class ThreatMatch(dict):
    source: str                  # Source (e.g., "MISP")
    indicator: str               # The indicator
    confidence: float            # Confidence score (0-1)
    threat_level: str            # Threat level (low, medium, high, critical)
    details: Dict[str, Any]      # Additional details
    timestamp: str               # When match was found
```

## Configuration

### Environment Variables

Add these to your `.env` file:

```env
# MISP Configuration
MISP_URL=https://misp.example.com
MISP_API_KEY=your-misp-api-key-here
```

### Settings

The configuration is managed in `config.py`:

```python
MISP_URL: str = ""              # MISP server URL
MISP_API_KEY: str = ""          # MISP API key
```

## Usage

### Basic Usage

#### Query a Domain

```python
from app.services.misp_client import MISPClient

# Create client
client = MISPClient(
    misp_url="https://misp.example.com",
    api_key="your-api-key"
)

# Query domain
result = await client.query_domain("example.com")
print(f"Found: {result.found}")
print(f"Confidence: {result.confidence}")
print(f"Events: {len(result.events)}")
```

#### Query Multiple Indicators

```python
# Query multiple indicators in parallel
indicators = [
    "example.com",
    "192.168.1.1",
    "user@example.com"
]
results = await client.query_multiple(indicators)

for result in results:
    print(f"{result.indicator}: {result.found}")
```

#### Using Context Manager

```python
async with MISPClient(misp_url, api_key) as client:
    result = await client.query_domain("example.com")
    # Client automatically closes on exit
```

### Threat Intelligence Service

#### Query Threat Intelligence

```python
from app.services.threat_intelligence_service import ThreatIntelligenceService
from app.services.misp_client import MISPClient

# Create service
misp_client = MISPClient(misp_url, api_key)
service = ThreatIntelligenceService(misp_client=misp_client)

# Query indicator
matches = await service.query_indicator("example.com")
for match in matches:
    print(f"Source: {match['source']}")
    print(f"Confidence: {match['confidence']}")
    print(f"Threat Level: {match['threat_level']}")
```

#### Query Specific Indicator Types

```python
# Query domain
matches = await service.query_domain("example.com")

# Query URL
matches = await service.query_url("https://example.com/phishing")

# Query IP
matches = await service.query_ip("192.168.1.1")

# Query email
matches = await service.query_email("attacker@example.com")

# Query hash
matches = await service.query_hash("5d41402abc4b2a76b9719d911017c592")
```

#### Query Multiple Indicators

```python
indicators = ["example.com", "192.168.1.1", "user@example.com"]
results = await service.query_multiple(indicators)

for indicator, matches in results.items():
    print(f"{indicator}: {len(matches)} matches")
```

#### Store Threat Indicator

```python
# Store a threat indicator in local database
await service.store_threat_indicator(
    indicator="malicious.com",
    indicator_type="domain",
    threat_level="high",
    confidence=0.95,
    source="MISP",
    details={"event_id": 123},
    ttl_hours=24
)
```

#### Synchronize Threat Feeds

```python
# Sync threat feeds from external sources
result = await service.sync_threat_feeds()
print(f"Total indicators synced: {result['total_indicators']}")
print(f"Sources: {result['sources']}")
```

## Caching

### Cache Behavior

- **Cache TTL**: 24 hours by default
- **Cache Key**: `threat_indicator:{indicator}`
- **Cache Storage**: In-memory (MISPClient) and Redis (ThreatIntelligenceService)

### Cache Operations

```python
# Query with cache (default)
result = await client.query_indicator("example.com", use_cache=True)

# Query without cache
result = await client.query_indicator("example.com", use_cache=False)

# Clear cache
client.clear_cache()
```

## Error Handling

### Connection Errors

```python
try:
    result = await client.query_domain("example.com")
except httpx.HTTPError as e:
    print(f"HTTP error: {e}")
except Exception as e:
    print(f"Error: {e}")
```

### Graceful Degradation

The service handles errors gracefully:

- **MISP unavailable**: Returns empty results
- **Invalid indicator**: Returns empty results
- **Network timeout**: Uses cached data if available
- **Malformed response**: Logs error and returns empty results

## Indicator Type Detection

The client can auto-detect indicator types:

```python
# Auto-detect type
result = await client.query_indicator("example.com")  # Detected as DOMAIN
result = await client.query_indicator("https://example.com")  # Detected as URL
result = await client.query_indicator("user@example.com")  # Detected as EMAIL
result = await client.query_indicator("192.168.1.1")  # Detected as IP
result = await client.query_indicator("5d41402abc4b2a76b9719d911017c592")  # Detected as HASH
```

## Confidence Scoring

Confidence scores are calculated based on:

1. **Number of events**: More events = higher confidence
2. **Threat level**: Higher threat level = higher confidence
3. **Indicator quality**: Verified indicators = higher confidence

Confidence range: 0.0 (no confidence) to 1.0 (high confidence)

## Threat Levels

MISP threat levels are mapped as follows:

| MISP ID | Threat Level |
|---------|--------------|
| 1       | high         |
| 2       | medium       |
| 3       | low          |
| 4       | undefined    |

## Integration with Detection Engine

### URL Analysis

```python
from app.services.url_analyzer import URLAnalyzer
from app.services.threat_intelligence_service import ThreatIntelligenceService

analyzer = URLAnalyzer()
threat_service = ThreatIntelligenceService(misp_client)

# Analyze URL
url = "https://malicious.com/phishing"
url_result = await analyzer.analyze_url(url)

# Query threat intelligence
matches = await threat_service.query_url(url)

# Combine results
if matches:
    url_result.threat_intel_matches = matches
    url_result.is_phishing = True
```

### Domain Reputation

```python
from app.services.domain_reputation_scorer import DomainReputationScorer
from app.services.threat_intelligence_service import ThreatIntelligenceService

scorer = DomainReputationScorer()
threat_service = ThreatIntelligenceService(misp_client)

# Score domain
domain = "example.com"
reputation = await scorer.score_domain(domain)

# Query threat intelligence
matches = await threat_service.query_domain(domain)

# Enhance reputation with threat intelligence
if matches:
    reputation.indicators.extend([m["threat_level"] for m in matches])
    reputation.score = min(100, reputation.score + len(matches) * 10)
```

## Testing

### Unit Tests

Run the MISP integration tests:

```bash
pytest tests/test_misp_integration.py -v
```

### Test Coverage

The test suite includes:

- Indicator type detection (7 tests)
- IP address validation (2 tests)
- Confidence calculation (3 tests)
- Event parsing (2 tests)
- Query caching (2 tests)
- Query methods (6 tests)
- Multiple queries (1 test)
- Cache management (1 test)
- Threat intelligence service (15 tests)
- Integration tests (2 tests)

**Total: 45 tests**

### Example Test

```python
@pytest.mark.asyncio
async def test_query_domain():
    client = MISPClient("https://misp.example.com", "api-key")
    result = await client.query_domain("example.com")
    assert result.indicator == "example.com"
    assert result.indicator_type == "domain"
```

## Performance Considerations

### Query Performance

- **Cached queries**: <5ms
- **MISP API queries**: 100-500ms (depends on MISP server)
- **Parallel queries**: Scales linearly with number of indicators

### Optimization Tips

1. **Use caching**: Enable cache for repeated queries
2. **Batch queries**: Use `query_multiple()` for parallel execution
3. **Filter results**: Only query relevant indicators
4. **Adjust TTL**: Increase TTL for stable indicators

## Security Considerations

### API Key Management

- Store API key in environment variables
- Never commit API key to version control
- Rotate API keys regularly
- Use separate keys for different environments

### HTTPS/TLS

- Always use HTTPS for MISP connections
- Verify SSL certificates
- Use TLS 1.3 or higher

### Rate Limiting

- Respect MISP server rate limits
- Implement exponential backoff for retries
- Cache results to reduce API calls

## Troubleshooting

### Connection Issues

**Problem**: Cannot connect to MISP server

**Solution**:
1. Verify MISP_URL is correct
2. Check MISP_API_KEY is valid
3. Verify network connectivity
4. Check firewall rules

### Authentication Errors

**Problem**: 401 Unauthorized

**Solution**:
1. Verify API key is correct
2. Check API key has required permissions
3. Verify API key hasn't expired

### Timeout Issues

**Problem**: Queries timeout

**Solution**:
1. Increase timeout value
2. Check MISP server performance
3. Reduce query complexity
4. Use cached results

### Empty Results

**Problem**: Queries return no results

**Solution**:
1. Verify indicator format is correct
2. Check indicator exists in MISP
3. Verify MISP has data for indicator type
4. Check MISP server logs

## Advanced Usage

### Custom Threat Intelligence Sources

Extend `ThreatIntelligenceService` to add custom sources:

```python
class CustomThreatIntelligenceService(ThreatIntelligenceService):
    async def _query_custom_source(self, indicator: str) -> List[ThreatMatch]:
        # Implement custom query logic
        pass
    
    async def query_indicator(self, indicator: str, **kwargs):
        matches = await super().query_indicator(indicator, **kwargs)
        custom_matches = await self._query_custom_source(indicator)
        return matches + custom_matches
```

### Batch Processing

```python
# Process large batch of indicators
indicators = load_indicators_from_file("indicators.txt")
results = await service.query_multiple(indicators)

# Process results
for indicator, matches in results.items():
    if matches:
        print(f"{indicator}: {len(matches)} threats found")
```

### Feed Synchronization

```python
# Sync feeds periodically
import asyncio

async def sync_feeds_periodically():
    while True:
        result = await service.sync_threat_feeds()
        print(f"Synced {result['total_indicators']} indicators")
        await asyncio.sleep(6 * 3600)  # Sync every 6 hours

asyncio.create_task(sync_feeds_periodically())
```

## References

- [MISP Documentation](https://misp.readthedocs.io/)
- [MISP API Documentation](https://misp.readthedocs.io/en/latest/api/)
- [MISP GitHub](https://github.com/MISP/MISP)
- [Threat Intelligence Sharing](https://www.misp-project.org/)

## Support

For issues or questions:

1. Check the troubleshooting section
2. Review test cases for examples
3. Check MISP server logs
4. Contact MISP support

---

**Last Updated**: April 11, 2026
**Version**: 1.0
**Status**: Production Ready
