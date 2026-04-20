# Distributed Tracing Guide

## Overview

The Phishing Detection System implements distributed tracing using OpenTelemetry and Jaeger to provide end-to-end visibility into request flows across all detection engines and external API calls.

## Architecture

### Components

1. **OpenTelemetry SDK**: Instrumentation library for tracing
2. **Jaeger**: Distributed tracing backend for trace collection and visualization
3. **FastAPI Instrumentation**: Automatic tracing of HTTP requests
4. **Custom Spans**: Manual instrumentation of detection engines and external APIs

### Trace Flow

```
Browser/Client Request
    ↓
FastAPI Endpoint (auto-instrumented)
    ↓
Detection Engine Orchestrator
    ├─→ NLP Engine (Gemini API)
    ├─→ URL Analysis Engine
    │   ├─→ Domain Reputation
    │   ├─→ SSL Validation
    │   ├─→ Redirect Detection
    │   └─→ WHOIS Check
    ├─→ Visual Detection Engine
    └─→ Graph Analysis Engine
    ↓
Threat Intelligence Services
    ├─→ MISP API
    └─→ AlienVault OTX API
    ↓
Response to Client
```

## Configuration

### Environment Variables

Add the following to your `.env` file:

```bash
# Distributed Tracing Configuration
TRACING_ENABLED=true
SERVICE_NAME=phishing-detection-api
JAEGER_HOST=jaeger-agent
JAEGER_PORT=6831
OTLP_ENDPOINT=
TRACING_SAMPLING_RATE=0.1
TRACING_CONSOLE_EXPORT=false
```

### Configuration Options

- **TRACING_ENABLED**: Enable/disable distributed tracing (default: `true`)
- **SERVICE_NAME**: Name of the service in traces (default: `phishing-detection-api`)
- **JAEGER_HOST**: Jaeger agent hostname (default: `jaeger-agent`)
- **JAEGER_PORT**: Jaeger agent port (default: `6831`)
- **OTLP_ENDPOINT**: Optional OTLP endpoint for alternative exporters
- **TRACING_SAMPLING_RATE**: Sampling rate from 0.0 to 1.0 (default: `0.1` = 10%)
- **TRACING_CONSOLE_EXPORT**: Enable console export for debugging (default: `false`)

### Sampling Strategy

The system uses **probabilistic sampling** with a default rate of 10% (0.1). This means:

- 10% of requests are traced in production
- 90% of requests skip tracing to reduce overhead
- Sampling is parent-based: if a parent span is sampled, all child spans are sampled

**Adjusting Sampling Rate:**

- **Development**: Set to `1.0` (100%) to trace all requests
- **Staging**: Set to `0.5` (50%) for more visibility
- **Production**: Set to `0.1` (10%) or lower for high-volume traffic
- **High-volume production**: Set to `0.01` (1%) for systems handling >10,000 req/s

## Deployment

### Kubernetes Deployment

Deploy Jaeger to your Kubernetes cluster:

```bash
# Deploy Jaeger
kubectl apply -f k8s/monitoring/jaeger-deployment.yaml

# Verify deployment
kubectl get pods -n phishing-detection -l app=jaeger

# Check Jaeger UI service
kubectl get svc -n phishing-detection jaeger-query
```

### Access Jaeger UI

**Port Forward (Development):**

```bash
kubectl port-forward -n phishing-detection svc/jaeger-query 16686:16686
```

Then access: http://localhost:16686

**Ingress (Production):**

Add Jaeger to your ingress configuration:

```yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: jaeger-ingress
  namespace: phishing-detection
spec:
  rules:
    - host: jaeger.yourdomain.com
      http:
        paths:
          - path: /
            pathType: Prefix
            backend:
              service:
                name: jaeger-query
                port:
                  number: 16686
```

### Docker Compose (Local Development)

Add Jaeger to your `docker-compose.yml`:

```yaml
services:
  jaeger:
    image: jaegertracing/all-in-one:1.51
    ports:
      - "5775:5775/udp"
      - "6831:6831/udp"
      - "6832:6832/udp"
      - "5778:5778"
      - "16686:16686"
      - "14268:14268"
      - "14250:14250"
      - "9411:9411"
      - "4317:4317"
      - "4318:4318"
    environment:
      - COLLECTOR_ZIPKIN_HOST_PORT=:9411
      - COLLECTOR_OTLP_ENABLED=true
    networks:
      - phishing-detection

  api:
    environment:
      - TRACING_ENABLED=true
      - JAEGER_HOST=jaeger
      - JAEGER_PORT=6831
      - TRACING_SAMPLING_RATE=1.0
```

## Instrumentation

### Automatic Instrumentation

The following are automatically instrumented:

1. **FastAPI**: All HTTP endpoints
2. **HTTPX**: External HTTP calls (Gemini, MISP, OTX)
3. **Redis**: Cache operations
4. **MongoDB**: Database queries

### Manual Instrumentation

Detection engines and services are manually instrumented with custom spans:

```python
from app.core.tracing import get_tracer, add_span_attributes, record_exception

tracer = get_tracer(__name__)

async def analyze_url(url: str):
    with tracer.start_as_current_span("url_analyzer.analyze_url") as span:
        # Add attributes to span
        add_span_attributes(
            url=url,
            detection_engine="url_analysis"
        )
        
        try:
            # Your analysis logic
            result = await perform_analysis(url)
            
            # Add result attributes
            add_span_attributes(
                is_phishing=result.is_phishing,
                risk_score=result.risk_score
            )
            
            return result
        except Exception as e:
            # Record exception in span
            record_exception(e)
            raise
```

### Instrumented Components

The following components have custom tracing:

- **URL Analyzer** (`url_analyzer.py`)
- **NLP Detector** (`nlp_detector.py`)
- **Gemini Service** (`gemini_service.py`)
- **MISP Client** (`misp_client.py`)
- **OTX Client** (`otx_client.py`)
- **Visual Detection** (Selenium, CNN)
- **Graph Analysis** (NetworkX, GNN)

## Trace Correlation with Logs

### Trace IDs in Logs

All logs automatically include trace IDs for correlation:

```json
{
  "timestamp": "2024-01-15T10:30:45.123Z",
  "level": "INFO",
  "message": "URL analysis completed",
  "trace_id": "a1b2c3d4e5f6g7h8i9j0k1l2m3n4o5p6",
  "span_id": "1234567890abcdef",
  "url": "https://example.com",
  "risk_score": 75.5
}
```

### Finding Logs for a Trace

**In Kibana:**

1. Copy trace ID from Jaeger
2. Search in Kibana: `trace_id:"a1b2c3d4e5f6g7h8i9j0k1l2m3n4o5p6"`

**In Jaeger:**

1. Click on a span
2. View "Logs" tab to see correlated log entries

## Using Jaeger UI

### Finding Traces

1. **Service**: Select `phishing-detection-api`
2. **Operation**: Select specific endpoint (e.g., `/api/v1/analyze/url`)
3. **Tags**: Filter by attributes:
   - `http.status_code=200`
   - `error=true`
   - `url=example.com`
4. **Lookback**: Select time range
5. Click **Find Traces**

### Analyzing a Trace

**Trace Timeline:**
- Shows all spans in chronological order
- Visualizes parent-child relationships
- Displays duration of each operation

**Span Details:**
- **Tags**: Attributes added to span (URL, risk score, etc.)
- **Logs**: Events within the span
- **Process**: Service information
- **References**: Parent/child relationships

**Performance Analysis:**
- Identify slow operations
- Find bottlenecks in detection pipeline
- Analyze external API latencies

### Common Queries

**Find slow requests:**
```
service=phishing-detection-api
minDuration=500ms
```

**Find errors:**
```
service=phishing-detection-api
error=true
```

**Find specific URL analysis:**
```
service=phishing-detection-api
operation=url_analyzer.analyze_url
url=suspicious-domain.com
```

**Find Gemini API calls:**
```
service=phishing-detection-api
external_api=gemini
```

## Performance Impact

### Overhead

- **Sampling at 10%**: ~1-2% CPU overhead
- **Sampling at 100%**: ~5-10% CPU overhead
- **Memory**: ~50MB additional memory for trace buffers

### Best Practices

1. **Use appropriate sampling rates**:
   - Development: 100%
   - Staging: 50%
   - Production: 10% or lower

2. **Limit span attributes**:
   - Don't add large payloads to spans
   - Redact sensitive data (PII)
   - Use meaningful attribute names

3. **Batch span export**:
   - Default batch size: 512 spans
   - Default batch timeout: 5 seconds
   - Configured in `tracing.py`

4. **Monitor Jaeger resource usage**:
   - Memory: 256-512MB for all-in-one
   - CPU: 100-500m
   - Storage: In-memory (10,000 traces max)

## Troubleshooting

### Traces Not Appearing

**Check tracing is enabled:**
```bash
kubectl logs -n phishing-detection deployment/phishing-detection-api | grep "Tracing initialized"
```

**Check Jaeger connectivity:**
```bash
kubectl exec -n phishing-detection deployment/phishing-detection-api -- nc -zv jaeger-agent 6831
```

**Check sampling rate:**
- If sampling rate is too low, traces may not appear
- Temporarily increase to 1.0 for testing

### Jaeger UI Not Accessible

**Check Jaeger pods:**
```bash
kubectl get pods -n phishing-detection -l app=jaeger
```

**Check Jaeger service:**
```bash
kubectl get svc -n phishing-detection jaeger-query
```

**Port forward for debugging:**
```bash
kubectl port-forward -n phishing-detection svc/jaeger-query 16686:16686
```

### High Memory Usage

**Reduce trace retention:**
- Default: 10,000 traces in memory
- Adjust `MEMORY_MAX_TRACES` in Jaeger deployment

**Use persistent storage:**
- Switch from memory to Elasticsearch or Cassandra
- See Jaeger documentation for production storage

### Missing Spans

**Check instrumentation:**
- Ensure `tracer.start_as_current_span()` is used
- Verify span is properly closed (use context manager)

**Check for exceptions:**
- Exceptions may prevent span export
- Use `record_exception()` to capture errors

## Production Considerations

### Storage Backend

For production, use persistent storage instead of in-memory:

**Elasticsearch:**
```yaml
env:
  - name: SPAN_STORAGE_TYPE
    value: "elasticsearch"
  - name: ES_SERVER_URLS
    value: "http://elasticsearch:9200"
```

**Cassandra:**
```yaml
env:
  - name: SPAN_STORAGE_TYPE
    value: "cassandra"
  - name: CASSANDRA_SERVERS
    value: "cassandra:9042"
```

### High Availability

Deploy Jaeger components separately:

1. **Jaeger Collector**: Receives traces (scale horizontally)
2. **Jaeger Query**: Serves UI (scale horizontally)
3. **Jaeger Agent**: Runs as DaemonSet on each node

### Security

**Authentication:**
- Add OAuth2 proxy in front of Jaeger UI
- Use network policies to restrict access

**TLS:**
- Enable TLS for collector endpoints
- Use mTLS for agent-collector communication

### Monitoring Jaeger

**Metrics:**
- Jaeger exposes Prometheus metrics on port 14269
- Monitor span ingestion rate, storage usage, query latency

**Alerts:**
- Alert on high span drop rate
- Alert on storage capacity
- Alert on query errors

## Advanced Features

### Custom Sampling

Implement custom sampling logic:

```python
from opentelemetry.sdk.trace.sampling import Sampler, SamplingResult

class CustomSampler(Sampler):
    def should_sample(self, context, trace_id, name, kind, attributes, links):
        # Sample all error requests
        if attributes.get("error") == "true":
            return SamplingResult(Decision.RECORD_AND_SAMPLE)
        
        # Sample 10% of normal requests
        return SamplingResult(Decision.RECORD_AND_SAMPLE if trace_id % 10 == 0 else Decision.DROP)
```

### Trace Context Propagation

Traces automatically propagate across services using W3C Trace Context headers:

```
traceparent: 00-a1b2c3d4e5f6g7h8i9j0k1l2m3n4o5p6-1234567890abcdef-01
```

### Integration with DataDog

Use OTLP exporter for DataDog:

```bash
OTLP_ENDPOINT=https://trace.agent.datadoghq.com:4317
```

## References

- [OpenTelemetry Documentation](https://opentelemetry.io/docs/)
- [Jaeger Documentation](https://www.jaegertracing.io/docs/)
- [W3C Trace Context](https://www.w3.org/TR/trace-context/)
- [OpenTelemetry Python SDK](https://opentelemetry-python.readthedocs.io/)
