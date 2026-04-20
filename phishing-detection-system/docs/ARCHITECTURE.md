# Phishing Detection System - Architecture Documentation

## Table of Contents

1. [System Overview](#system-overview)
2. [Architecture Principles](#architecture-principles)
3. [System Architecture](#system-architecture)
4. [Component Architecture](#component-architecture)
5. [Data Architecture](#data-architecture)
6. [Deployment Architecture](#deployment-architecture)
7. [Security Architecture](#security-architecture)
8. [Integration Architecture](#integration-architecture)
9. [Performance Architecture](#performance-architecture)
10. [Monitoring & Observability](#monitoring--observability)

---

## System Overview

The Phishing Detection System is a real-time AI/ML-based platform designed to detect and prevent phishing attacks across multiple channels (URLs, emails, SMS). The system combines multiple detection engines including NLP-based classification, URL analysis, visual detection, and graph-based campaign detection to provide comprehensive protection with sub-100ms response times.

### Key Capabilities

- Real-time URL analysis with <100ms response time
- Email phishing detection using Google Gemini API
- SMS phishing detection
- Visual webpage analysis for fake login pages
- Graph-based phishing campaign detection
- Threat intelligence integration (MISP, AlienVault OTX)
- Browser extension and email plugin integration
- Continuous learning from user feedback

### Technology Stack

**Backend**:
- FastAPI (Python web framework)
- MongoDB (document database)
- Redis (caching layer)
- Celery (async task processing)

**AI/ML**:
- Google Gemini API (NLP classification)
- TensorFlow/PyTorch (CNN for visual detection)
- NetworkX (graph analysis)

**Infrastructure**:
- Docker (containerization)
- Kubernetes (orchestration)
- AWS (cloud platform)
- Prometheus/Grafana (monitoring)
- ELK Stack (logging)

---

## Architecture Principles

### 1. Performance First
- Sub-100ms response time for URL analysis
- Parallel execution of detection engines
- Aggressive caching strategy
- Lazy loading for non-critical operations

### 2. Scalability
- Horizontal scaling of all components
- Stateless API design
- Distributed caching
- Database sharding support

### 3. Reliability
- No single point of failure
- Graceful degradation
- Automatic failover
- Circuit breakers for external dependencies

### 4. Security
- Defense in depth
- Zero trust architecture
- Encryption at rest and in transit
- Comprehensive audit logging

### 5. Observability
- Structured logging
- Distributed tracing
- Real-time metrics
- Comprehensive alerting

---

## System Architecture

### High-Level Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                        User Interface Layer                      │
│  ┌──────────────────┐  ┌──────────────────┐  ┌───────────────┐ │
│  │ Browser Extension│  │   Email Plugin   │  │  Mobile App   │ │
│  │  (Chrome/Firefox)│  │ (Gmail/Outlook)  │  │   (Future)    │ │
│  └──────────────────┘  └──────────────────┘  └───────────────┘ │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                      API Gateway Layer                           │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  FastAPI Backend (Load Balanced)                         │  │
│  │  - Authentication & Authorization                        │  │
│  │  - Rate Limiting                                         │  │
│  │  - Request Validation                                    │  │
│  │  - Response Caching                                      │  │
│  └──────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                     Detection Engine Layer                       │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────────┐   │
│  │   NLP    │  │   URL    │  │  Visual  │  │    Graph     │   │
│  │  Engine  │  │ Analysis │  │ Detection│  │   Analysis   │   │
│  │ (Gemini) │  │  Engine  │  │  Engine  │  │    Engine    │   │
│  └──────────┘  └──────────┘  └──────────┘  └──────────────┘   │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                    Intelligence & Storage Layer                  │
│  ┌──────────────┐  ┌──────────────┐  ┌────────────────────┐   │
│  │   MongoDB    │  │    Redis     │  │  Threat Intel      │   │
│  │  (Primary    │  │   (Cache)    │  │  (MISP/OTX)        │   │
│  │   Database)  │  │              │  │                    │   │
│  └──────────────┘  └──────────────┘  └────────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                    ML Pipeline Layer                             │
│  ┌──────────────┐  ┌──────────────┐  ┌────────────────────┐   │
│  │   Feedback   │  │   Training   │  │  Model Deployment  │   │
│  │  Collection  │  │   Pipeline   │  │   & Versioning     │   │
│  └──────────────┘  └──────────────┘  └────────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
```

### Request Flow

1. **User Request**: Browser extension or email plugin sends URL/email for analysis
2. **API Gateway**: Authenticates, validates, and routes request
3. **Detection Orchestration**: Parallel execution of detection engines
4. **Result Aggregation**: Combines results from all engines
5. **Decision Logic**: Applies rules to determine final verdict
6. **Response**: Returns detection result with confidence score
7. **Caching**: Stores result for future queries
8. **Logging**: Records analysis for audit and learning

---

## Component Architecture

### 1. FastAPI Backend

**Responsibilities**:
- Request routing and orchestration
- Authentication and authorization
- Rate limiting and throttling
- Input validation and sanitization
- Response caching
- Error handling

**Key Modules**:
```
app/
├── api/
│   └── v1/
│       ├── endpoints/
│       │   ├── analysis.py      # URL/email/SMS analysis
│       │   ├── reputation.py    # Domain reputation
│       │   ├── feedback.py      # User feedback
│       │   ├── reports.py       # Phishing reports
│       │   ├── health.py        # Health checks
│       │   └── metrics.py       # Prometheus metrics
│       └── api.py               # Router aggregation
├── core/
│   ├── config.py                # Configuration management
│   ├── database.py              # MongoDB connection
│   ├── cache.py                 # Redis connection
│   ├── middleware.py            # Custom middleware
│   ├── error_handler.py         # Error handling
│   └── logging.py               # Logging setup
├── models/
│   ├── request.py               # Request models
│   ├── response.py              # Response models
│   └── database.py              # Database models
└── services/
    ├── detection_service.py     # Detection orchestration
    ├── nlp_service.py           # NLP detection
    ├── url_service.py           # URL analysis
    ├── visual_service.py        # Visual detection
    ├── graph_service.py         # Graph analysis
    └── threat_intel_service.py  # Threat intelligence
```

**Scaling Strategy**:
- Horizontal scaling with load balancer
- Stateless design for easy replication
- Connection pooling for databases
- Async I/O for concurrent requests

### 2. NLP Detection Engine

**Responsibilities**:
- Email classification using Gemini API
- Phishing intent detection
- AI-generated content detection
- Suspicious pattern extraction
- Language anomaly detection

**Architecture**:
```python
class NLPDetectionEngine:
    def __init__(self):
        self.gemini_client = GeminiClient()
        self.pattern_extractor = PatternExtractor()
        self.intent_detector = IntentDetector()
    
    async def analyze(self, content: str) -> NLPResult:
        # Parallel execution
        tasks = [
            self.gemini_client.classify(content),
            self.intent_detector.detect(content),
            self.pattern_extractor.extract(content)
        ]
        results = await asyncio.gather(*tasks)
        return self.aggregate_results(results)
```

**Performance Optimizations**:
- Response caching for identical content
- Batch processing for multiple emails
- Timeout handling with fallback to rule-based detection
- Connection pooling for Gemini API

### 3. URL Analysis Engine

**Responsibilities**:
- URL structure validation
- Domain age checking
- SSL/TLS certificate validation
- Redirect chain detection
- Domain reputation scoring
- Threat intelligence lookup

**Analysis Pipeline**:
```
URL Input
    ↓
Parse & Validate
    ↓
┌─────────────────────────────────┐
│  Parallel Analysis              │
│  ├─ Domain Age Check            │
│  ├─ SSL Validation              │
│  ├─ Redirect Detection          │
│  ├─ Threat Intel Lookup         │
│  └─ Reputation Query            │
└─────────────────────────────────┘
    ↓
Risk Score Calculation
    ↓
Verdict Determination
```

**Caching Strategy**:
- Domain reputation: 24 hours TTL
- SSL validation: 7 days TTL
- Threat intel: 6 hours TTL
- Full analysis: 1 hour TTL

### 4. Visual Detection Engine

**Responsibilities**:
- Webpage screenshot capture
- Fake login page detection
- Logo misuse detection
- Visual similarity comparison

**Architecture**:
```
URL Input
    ↓
Selenium WebDriver
    ↓
Screenshot Capture
    ↓
┌─────────────────────────────────┐
│  CNN Model Processing           │
│  ├─ Login Form Detection        │
│  ├─ Logo Extraction             │
│  └─ Visual Feature Extraction   │
└─────────────────────────────────┘
    ↓
Similarity Comparison
    ↓
Confidence Score
```

**Performance Considerations**:
- Lazy loading (optional if time permits)
- Timeout after 30 seconds
- Headless browser mode
- Screenshot caching
- GPU acceleration for CNN inference

### 5. Graph Analysis Engine

**Responsibilities**:
- Domain relationship graph construction
- Phishing campaign detection
- Domain clustering
- Campaign expansion prediction

**Graph Structure**:
```python
class DomainGraph:
    nodes: Dict[str, DomainNode]  # domain -> node
    edges: List[DomainEdge]        # relationships
    
    class DomainNode:
        domain: str
        registration_date: datetime
        registrar: str
        ip_addresses: List[str]
        ssl_cert_hash: str
        phishing_score: float
    
    class DomainEdge:
        source: str
        target: str
        relationship_type: str  # similar_name, same_ip, same_registrar
        weight: float
```

**Clustering Algorithm**:
- Community detection using Louvain method
- Similarity threshold: 0.7
- Minimum cluster size: 3 domains
- Update frequency: Real-time for new domains

### 6. Threat Intelligence Integration

**Responsibilities**:
- MISP API integration
- AlienVault OTX integration
- Threat feed aggregation
- Local database synchronization
- Indicator correlation

**Sync Architecture**:
```
┌─────────────────────────────────┐
│  Threat Feed Scheduler          │
│  (Runs every 6 hours)           │
└─────────────────────────────────┘
    ↓
┌─────────────────────────────────┐
│  Parallel Feed Sync             │
│  ├─ MISP Sync                   │
│  └─ OTX Sync                    │
└─────────────────────────────────┘
    ↓
┌─────────────────────────────────┐
│  Indicator Processing           │
│  ├─ Deduplication               │
│  ├─ Validation                  │
│  └─ Enrichment                  │
└─────────────────────────────────┘
    ↓
┌─────────────────────────────────┐
│  Local Database Update          │
│  (MongoDB)                      │
└─────────────────────────────────┘
```

---

## Data Architecture

### Database Schema

**MongoDB Collections**:

1. **url_analyses**
```json
{
  "_id": "ObjectId",
  "url": "string",
  "domain": "string",
  "verdict": "enum(phishing, legitimate, suspicious)",
  "confidence": "float",
  "risk_score": "float",
  "analysis": {
    "nlp": {},
    "url": {},
    "visual": {},
    "graph": {}
  },
  "timestamp": "datetime",
  "analysis_time_ms": "int"
}
```

2. **email_analyses**
```json
{
  "_id": "ObjectId",
  "message_id": "string",
  "sender": "string",
  "subject": "string",
  "verdict": "enum",
  "confidence": "float",
  "patterns": ["array"],
  "urls": ["array"],
  "timestamp": "datetime"
}
```

3. **domain_reputation**
```json
{
  "_id": "ObjectId",
  "domain": "string",
  "reputation_score": "float",
  "domain_age_days": "int",
  "ssl_valid": "boolean",
  "threat_intel_matches": ["array"],
  "last_updated": "datetime",
  "scan_count": "int"
}
```

4. **user_feedback**
```json
{
  "_id": "ObjectId",
  "scan_id": "string",
  "user_id": "string",
  "user_verdict": "boolean",
  "confidence": "float",
  "reason": "string",
  "timestamp": "datetime"
}
```

5. **threat_indicators**
```json
{
  "_id": "ObjectId",
  "indicator_type": "enum(url, domain, ip, hash)",
  "indicator_value": "string",
  "source": "enum(misp, otx, internal)",
  "confidence": "float",
  "first_seen": "datetime",
  "last_seen": "datetime",
  "tags": ["array"]
}
```

### Indexing Strategy

**Performance Indexes**:
- `url_analyses`: `{url: 1, timestamp: -1}`
- `email_analyses`: `{sender: 1, timestamp: -1}`
- `domain_reputation`: `{domain: 1}`
- `threat_indicators`: `{indicator_value: 1, indicator_type: 1}`
- `user_feedback`: `{scan_id: 1, user_id: 1}`

**TTL Indexes**:
- `url_analyses`: 90 days
- `email_analyses`: 90 days
- `domain_reputation`: No TTL (updated in place)

### Caching Strategy

**Redis Cache Structure**:

1. **Domain Reputation Cache**
   - Key: `domain:reputation:{domain}`
   - TTL: 24 hours
   - Value: JSON serialized reputation data

2. **URL Analysis Cache**
   - Key: `url:analysis:{url_hash}`
   - TTL: 1 hour
   - Value: JSON serialized analysis result

3. **Threat Intel Cache**
   - Key: `threat:indicator:{indicator}`
   - TTL: 6 hours
   - Value: JSON serialized threat data

4. **Rate Limiting**
   - Key: `ratelimit:{user_id}:{endpoint}`
   - TTL: 1 minute
   - Value: Request count

---

## Deployment Architecture

### Container Architecture

**Docker Containers**:

1. **API Container**
   - Image: `phishing-detection-api:latest`
   - Replicas: 3-10 (auto-scaled)
   - Resources: 2 CPU, 4GB RAM
   - Health check: `/health`

2. **Worker Container**
   - Image: `phishing-detection-worker:latest`
   - Replicas: 2-5 (auto-scaled)
   - Resources: 4 CPU, 8GB RAM
   - Purpose: Async tasks (visual analysis, model training)

3. **MongoDB Container**
   - Image: `mongo:6.0`
   - Replicas: 3 (replica set)
   - Resources: 4 CPU, 16GB RAM
   - Persistent volume: 500GB

4. **Redis Container**
   - Image: `redis:7.0`
   - Replicas: 3 (cluster mode)
   - Resources: 2 CPU, 8GB RAM
   - Persistent volume: 100GB

### Kubernetes Deployment

**Namespace**: `phishing-detection`

**Deployments**:
```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: api
spec:
  replicas: 3
  selector:
    matchLabels:
      app: phishing-detection-api
  template:
    spec:
      containers:
      - name: api
        image: phishing-detection-api:latest
        ports:
        - containerPort: 8000
        resources:
          requests:
            cpu: "1"
            memory: "2Gi"
          limits:
            cpu: "2"
            memory: "4Gi"
        livenessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 30
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /health/ready
            port: 8000
          initialDelaySeconds: 10
          periodSeconds: 5
```

**Services**:
- API Service: LoadBalancer type
- MongoDB Service: ClusterIP type
- Redis Service: ClusterIP type

**Auto-scaling**:
```yaml
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: api-hpa
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: api
  minReplicas: 3
  maxReplicas: 10
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 70
  - type: Resource
    resource:
      name: memory
      target:
        type: Utilization
        averageUtilization: 80
```

### AWS Infrastructure

**Compute**:
- EKS cluster for Kubernetes orchestration
- EC2 instances: t3.xlarge (4 vCPU, 16GB RAM)
- Auto Scaling Groups for dynamic scaling

**Storage**:
- EBS volumes for persistent storage
- S3 for model artifacts and backups
- ElastiCache for Redis (cluster mode)

**Networking**:
- VPC with public and private subnets
- Application Load Balancer (ALB)
- NAT Gateway for outbound traffic
- Security Groups for access control

**Database**:
- DocumentDB (MongoDB-compatible) or self-managed MongoDB on EC2
- Multi-AZ deployment for high availability
- Automated backups every 6 hours

---

## Security Architecture

### Authentication & Authorization

**OAuth 2.0 Flow**:
```
User → Browser Extension → API Gateway
                              ↓
                        OAuth Provider
                              ↓
                        Access Token
                              ↓
                        API Endpoints
```

**API Key Management**:
- API keys stored hashed in database
- Rate limiting per API key
- Key rotation every 90 days
- Audit logging for all key usage

### Network Security

**Defense Layers**:
1. **WAF (Web Application Firewall)**
   - SQL injection protection
   - XSS protection
   - Rate limiting
   - IP blacklisting

2. **TLS/SSL**
   - TLS 1.3 for all connections
   - Certificate pinning for mobile apps
   - HSTS enabled

3. **Network Segmentation**
   - Public subnet: Load balancer only
   - Private subnet: API servers, databases
   - No direct internet access for databases

### Data Security

**Encryption**:
- At rest: AES-256 encryption for MongoDB
- In transit: TLS 1.3 for all network communication
- Secrets: AWS Secrets Manager for credentials

**PII Protection**:
- Email addresses hashed before storage
- IP addresses anonymized in logs
- User data redacted from error messages

### Security Monitoring

**Audit Logging**:
- All authentication attempts
- All API key usage
- All admin operations
- All data access

**Intrusion Detection**:
- AWS GuardDuty for threat detection
- CloudWatch alarms for suspicious activity
- Automated response to security events

---

## Integration Architecture

### External API Integrations

**Google Gemini API**:
- Protocol: HTTPS REST
- Authentication: API Key
- Rate limit: 60 requests/minute
- Timeout: 5 seconds
- Retry: 3 attempts with exponential backoff

**MISP API**:
- Protocol: HTTPS REST
- Authentication: API Key
- Sync frequency: Every 6 hours
- Timeout: 30 seconds
- Fallback: Use cached data

**AlienVault OTX API**:
- Protocol: HTTPS REST
- Authentication: API Key
- Sync frequency: Every 6 hours
- Timeout: 30 seconds
- Fallback: Use cached data

### Browser Extension Integration

**Communication Protocol**:
```
Browser Extension ←→ Background Script ←→ API Gateway
     (Content)          (Service Worker)      (HTTPS)
```

**Message Flow**:
1. Extension intercepts URL navigation
2. Background script sends URL to API
3. API returns detection result
4. Extension displays alert if phishing detected

**Offline Mode**:
- Local cache of domain reputations
- Fallback to rule-based detection
- Sync when connection restored

### Email Plugin Integration

**Gmail API Integration**:
- OAuth 2.0 authentication
- Read email messages
- Modify labels and categories
- Send notifications

**Outlook API Integration**:
- OAuth 2.0 authentication
- Read email messages
- Modify categories
- Send notifications

---

## Performance Architecture

### Response Time Optimization

**Target**: <100ms for URL analysis

**Optimization Strategies**:

1. **Parallel Execution**
```python
async def analyze_url(url: str):
    tasks = [
        nlp_engine.analyze(url),
        url_engine.analyze(url),
        threat_intel.lookup(url)
    ]
    results = await asyncio.gather(*tasks)
    return aggregate_results(results)
```

2. **Caching**
   - L1: In-memory cache (LRU, 10K entries)
   - L2: Redis cache (1M entries)
   - L3: Database (persistent)

3. **Connection Pooling**
   - MongoDB: 100 connections per instance
   - Redis: 50 connections per instance
   - HTTP clients: 20 connections per host

4. **Lazy Loading**
   - Visual analysis only if other engines inconclusive
   - Graph analysis only for suspicious domains
   - Detailed threat intel only for high-risk URLs

### Scalability Architecture

**Horizontal Scaling**:
- API servers: Scale based on CPU/memory
- Workers: Scale based on queue depth
- Databases: Sharding by domain hash

**Load Balancing**:
- Algorithm: Least connections
- Health checks: Every 10 seconds
- Session affinity: None (stateless)

**Database Sharding**:
```
Shard Key: hash(domain) % num_shards

Shard 0: domains with hash % 4 == 0
Shard 1: domains with hash % 4 == 1
Shard 2: domains with hash % 4 == 2
Shard 3: domains with hash % 4 == 3
```

---

## Monitoring & Observability

### Logging Architecture

**Log Levels**:
- ERROR: System errors, exceptions
- WARN: Degraded performance, fallbacks
- INFO: Request/response, state changes
- DEBUG: Detailed execution flow

**Log Format** (JSON):
```json
{
  "timestamp": "2026-04-13T10:30:00Z",
  "level": "INFO",
  "service": "api",
  "trace_id": "abc123",
  "span_id": "def456",
  "message": "URL analysis completed",
  "context": {
    "url": "https://example.com",
    "verdict": "legitimate",
    "analysis_time_ms": 87
  }
}
```

**Log Aggregation**:
- ELK Stack (Elasticsearch, Logstash, Kibana)
- Retention: 90 days
- Indexing: By service, level, timestamp

### Metrics Architecture

**Key Metrics**:

1. **API Metrics**
   - Request rate (requests/second)
   - Response time (p50, p95, p99)
   - Error rate (errors/total requests)
   - Cache hit rate

2. **Detection Metrics**
   - Detection accuracy
   - False positive rate
   - False negative rate
   - Confidence distribution

3. **System Metrics**
   - CPU utilization
   - Memory utilization
   - Disk I/O
   - Network throughput

**Metrics Collection**:
- Prometheus for metrics collection
- Grafana for visualization
- Alert Manager for alerting

### Distributed Tracing

**OpenTelemetry Integration**:
```python
from opentelemetry import trace

tracer = trace.get_tracer(__name__)

@tracer.start_as_current_span("analyze_url")
async def analyze_url(url: str):
    span = trace.get_current_span()
    span.set_attribute("url", url)
    
    result = await detection_service.analyze(url)
    
    span.set_attribute("verdict", result.verdict)
    span.set_attribute("confidence", result.confidence)
    
    return result
```

**Trace Export**:
- Jaeger for trace storage and visualization
- Sampling rate: 10% of requests
- Retention: 7 days

### Alerting

**Alert Rules**:

1. **Critical Alerts** (PagerDuty)
   - API error rate > 5%
   - Response time p99 > 500ms
   - Database connection failures
   - Service unavailable

2. **Warning Alerts** (Slack)
   - API error rate > 1%
   - Response time p95 > 200ms
   - Cache hit rate < 50%
   - Threat feed sync failures

3. **Info Alerts** (Email)
   - Model retraining completed
   - Daily performance summary
   - Weekly security report

---

## Disaster Recovery

### Backup Strategy

**Database Backups**:
- Full backup: Daily at 2 AM UTC
- Incremental backup: Every 6 hours
- Retention: 30 days
- Storage: S3 with versioning

**Configuration Backups**:
- Kubernetes manifests: Git repository
- Environment variables: AWS Secrets Manager
- Infrastructure as Code: Terraform state in S3

### Recovery Procedures

**RTO (Recovery Time Objective)**: 1 hour
**RPO (Recovery Point Objective)**: 6 hours

**Recovery Steps**:
1. Restore database from latest backup
2. Deploy application from Docker images
3. Restore configuration from Git/Secrets Manager
4. Verify health checks
5. Resume traffic

### High Availability

**Multi-AZ Deployment**:
- API servers in 3 availability zones
- Database replica set across 3 AZs
- Redis cluster across 3 AZs

**Failover**:
- Automatic failover for database
- Load balancer health checks for API
- Circuit breakers for external dependencies

---

## Future Enhancements

### Planned Features

1. **Mobile App Integration**
   - iOS and Android apps
   - Real-time SMS scanning
   - Push notifications for threats

2. **Advanced ML Models**
   - Transformer-based NLP models
   - GNN for graph analysis
   - Federated learning for privacy

3. **Additional Integrations**
   - Slack integration
   - Microsoft Teams integration
   - SIEM integration

4. **Enhanced Analytics**
   - Threat trend analysis
   - Campaign attribution
   - Predictive threat modeling

### Scalability Roadmap

**Phase 1** (Current): 10K users, 1K requests/second
**Phase 2** (6 months): 100K users, 10K requests/second
**Phase 3** (12 months): 1M users, 100K requests/second

---

## Appendix

### Glossary

- **NLP**: Natural Language Processing
- **CNN**: Convolutional Neural Network
- **GNN**: Graph Neural Network
- **MISP**: Malware Information Sharing Platform
- **OTX**: Open Threat Exchange
- **TTL**: Time To Live
- **RTO**: Recovery Time Objective
- **RPO**: Recovery Point Objective

### References

- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [MongoDB Best Practices](https://docs.mongodb.com/manual/administration/production-notes/)
- [Redis Best Practices](https://redis.io/topics/best-practices)
- [Kubernetes Documentation](https://kubernetes.io/docs/)
- [OpenTelemetry Documentation](https://opentelemetry.io/docs/)

---

**Document Version**: 1.0
**Last Updated**: 2026-04-13
**Author**: Phishing Detection System Team
