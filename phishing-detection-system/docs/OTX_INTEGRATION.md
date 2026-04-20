# AlienVault OTX Integration Guide

## Overview

This document describes the integration of AlienVault OTX (Open Threat Exchange) API into the Phishing Detection System for threat intelligence feeds.

## What is AlienVault OTX?

AlienVault OTX is a community-driven threat intelligence platform that provides access to:
- Threat pulses (curated threat feeds)
- Indicators of compromise (IoCs) - domains, URLs, IPs, emails, file hashes
- Real-time threat data from security researchers worldwide
- Reputation scores for indicators
- Threat tags and categorization

## Architecture

### OTX Client (`app/services/otx_client.py`)

The OTX client provides a Python wrapper around the AlienVault OTX REST API.

**Key Features:**
- Async/await support for non-blocking API calls
- Automatic indicator type detection (domain, URL, IP, email, hash)
- Query caching with 24-hour TTL
- Error handling and graceful degradation
- Support for querying individual indicators and pulses
- Batch query support for multiple indicators

**Supported Indicator Types:**
- `DOMAIN` - Domain names
- `URL` - Full URLs
- `IP` - IPv4 addresses
- `EMAIL` - Email addresses
- `HASH` - File hashes (MD5, SHA1, SHA256)
- `HOSTNAME` - Hostnames

### Integration with Threat Intelligence Service

The `ThreatIntelligenceService` now aggregates threat data from multiple sources:
1. MISP (Malware Information Sharing Platform)
2. AlienVault OTX
3. Local threat database (Redis/MongoDB)

## Configuration

### Environment Variables

Add the following to your `.env` file:

```env
OTX_API_KEY=your-otx-api-key-here
```

### Getting an OTX API Key

1. Visit https://otx.alienvault.com
2. Create a free account
3. Navigate to Settings → API
4. Generate an API key
5. Copy the key to your `.env` file

## Usage

### Basic Query

```python
from app.services.otx_client import OTXClient

# Initialize client
client = OTXClient(api_key="your-api-key")

# Query a domain
async with client:
    result = await client.query_domain("example.com")
    if result.found:
        print(f"Found {len(result.pulses)} pulses for example.com")
        for pulse in result.pulses:
            print(f"  - {pulse.name}: {pulse.description}")
```

### Query Different Indicator Types

```python
# Query URL
result = await client.query_url("https://malicious.com/payload")

# Query IP address
result = await client.query_ip("192.168.1.1")

# Query email
result = await client.query_email("attacker@example.com")

# Query file hash
result = await client.query_hash("5d41402abc4b2a76b9719d911017c592")
```

### Batch Queries

```python
# Query multiple indicators in parallel
indicators = ["example.com", "test.com", "192.168.1.1"]
results = await client.query_multiple(indicators)

for result in results:
    print(f"{result.indicator}: found={result.found}, confidence={result.confidence}")
```

### Get Pulses by Tag

```python
# Get recent phishing pulses
pulses = await client.get_pulses_by_tag("phishing", limit=10)

for pulse in pulses:
    print(f"Pulse: {pulse.name}")
    print(f"  Author: {pulse.author_name}")
    print(f"  Tags: {', '.join(pulse.tags)}")
    print(f"  Indicators: {len(pulse.indicators)}")
```

### Get Pulse Details

```python
# Get detailed information about a specific pulse
pulse = await client.get_pulse_details("pulse-id-here")

if pulse:
    print(f"Pulse: {pulse.name}")
    print(f"Description: {pulse.description}")
    print(f"Indicators:")
    for indicator in pulse.indicators:
        print(f"  - {indicator.type}: {indicator.value}")
```

## Integration with Threat Intelligence Service

The threat intelligence service automatically queries OTX along with other sources:

```python
from app.services.threat_intelligence_service import ThreatIntelligenceService
from app.services.otx_client import OTXClient

# Initialize OTX client
otx_client = OTXClient(api_key="your-api-key")

# Create threat intelligence service with OTX
ti_service = ThreatIntelligenceService(otx_client=otx_client)

# Query indicator from all sources (MISP, OTX, local DB)
matches = await ti_service.query_indicator("example.com")

for match in matches:
    print(f"Source: {match['source']}")
    print(f"Confidence: {match['confidence']}")
    print(f"Threat Level: {match['threat_level']}")
    print(f"Details: {match['details']}")
```

## Threat Feed Synchronization

The system can synchronize threat feeds from OTX periodically:

```python
# Sync threat feeds from all sources
result = await ti_service.sync_threat_feeds()

print(f"Sync timestamp: {result['timestamp']}")
print(f"Total indicators synced: {result['total_indicators']}")

for source, source_result in result['sources'].items():
    print(f"{source}: {source_result['status']}")
    print(f"  Indicators: {source_result['indicators_synced']}")
```

## Data Models

### OTXQueryResult

```python
class OTXQueryResult(BaseModel):
    indicator: str              # The queried indicator
    indicator_type: str         # Type of indicator
    found: bool                 # Whether indicator was found
    confidence: float           # Confidence score (0-1)
    pulses: List[OTXPulse]     # List of pulses containing indicator
    reputation: Optional[int]   # Reputation score
    last_updated: datetime      # When result was retrieved
    source: str = "OTX"         # Source identifier
```

### OTXPulse

```python
class OTXPulse(BaseModel):
    pulse_id: str               # Unique pulse identifier
    name: str                   # Pulse name
    description: str            # Pulse description
    created: datetime           # Creation timestamp
    modified: datetime          # Last modification timestamp
    author_name: str            # Pulse author
    tags: List[str]             # Threat tags (malware, phishing, etc.)
    indicators: List[OTXIndicator]  # Indicators in pulse
    revision: int               # Pulse revision number
    public: bool                # Whether pulse is public
```

### OTXIndicator

```python
class OTXIndicator(BaseModel):
    type: str                   # Indicator type
    value: str                  # Indicator value
    timestamp: datetime         # When indicator was added
    source: str = "OTX"         # Source
    pulse_id: Optional[str]     # Associated pulse ID
    pulse_name: Optional[str]   # Associated pulse name
    tags: List[str]             # Tags
    reputation: Optional[int]   # Reputation score
```

## Threat Level Detection

The system automatically determines threat levels based on OTX pulse tags:

- **HIGH**: Pulses tagged with malware, botnet, ransomware
- **MEDIUM**: Pulses tagged with phishing, suspicious
- **LOW**: Other pulses

## Caching

OTX query results are cached for 24 hours to improve performance:

```python
# Use cache (default)
result = await client.query_domain("example.com", use_cache=True)

# Bypass cache
result = await client.query_domain("example.com", use_cache=False)

# Clear cache
client.clear_cache()
```

## Error Handling

The OTX client handles errors gracefully:

```python
try:
    result = await client.query_domain("example.com")
except Exception as e:
    logger.error(f"OTX query failed: {e}")
    # Returns empty result with found=False
```

## Performance Considerations

- **Query Timeout**: 30 seconds (configurable)
- **Cache TTL**: 24 hours
- **Batch Queries**: Executed in parallel using asyncio
- **Rate Limiting**: OTX API has rate limits; consider implementing request throttling

## API Rate Limits

AlienVault OTX has the following rate limits:
- **Free tier**: 5 requests per minute
- **Premium tier**: Higher limits

Monitor your API usage and implement request throttling if needed.

## Testing

Run the OTX integration tests:

```bash
pytest tests/test_otx_integration.py -v
pytest tests/test_threat_intelligence_otx.py -v
```

## Troubleshooting

### Invalid API Key

**Error**: `401 Unauthorized`

**Solution**: Verify your OTX API key is correct and active in your `.env` file.

### Rate Limit Exceeded

**Error**: `429 Too Many Requests`

**Solution**: Implement request throttling or upgrade to a premium OTX account.

### Timeout Errors

**Error**: `Request timeout`

**Solution**: Increase the timeout value or check your network connectivity.

### No Results Found

**Note**: Not all indicators will have results in OTX. This is normal behavior.

## Security Considerations

1. **API Key Management**: Store API keys in environment variables, never in code
2. **HTTPS Only**: All OTX API calls use HTTPS
3. **Data Validation**: All responses are validated before use
4. **Error Logging**: Errors are logged but sensitive data is redacted

## References

- [AlienVault OTX API Documentation](https://otx.alienvault.com/api)
- [OTX Python SDK](https://github.com/AlienVault-OTX/OTX-Python-SDK)
- [Threat Intelligence Best Practices](https://www.alienvault.com/resource-center)

## Support

For issues or questions:
1. Check the [OTX API documentation](https://otx.alienvault.com/api)
2. Review the test files for usage examples
3. Check application logs for error details
