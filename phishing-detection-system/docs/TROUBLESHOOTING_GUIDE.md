# Troubleshooting Guide: Phishing Detection System

## Table of Contents

1. [Backend API Issues](#backend-api-issues)
2. [Database Connection Problems](#database-connection-problems)
3. [Redis Cache Issues](#redis-cache-issues)
4. [Browser Extension Problems](#browser-extension-problems)
5. [Email Plugin Issues](#email-plugin-issues)
6. [Docker & Deployment Issues](#docker--deployment-issues)
7. [Performance Problems](#performance-problems)
8. [External API Integration Issues](#external-api-integration-issues)
9. [Visual Detection Engine Issues](#visual-detection-engine-issues)
10. [Threat Intelligence Sync Failures](#threat-intelligence-sync-failures)
11. [Authentication & Authorization Problems](#authentication--authorization-problems)
12. [Logging & Monitoring Issues](#logging--monitoring-issues)

---

## Backend API Issues

### Issue 1.1: API Server Won't Start

**Symptoms:**
- FastAPI server fails to start
- Error: `Address already in use`
- Port 8000 is occupied

**Root Cause:**
Another process is using port 8000, or previous instance didn't shut down cleanly.

**Solution:**
```bash
# Check what's using port 8000
netstat -ano | findstr :8000  # Windows
lsof -i :8000                 # Linux/Mac

# Kill the process
taskkill /PID <PID> /F        # Windows
kill -9 <PID>                 # Linux/Mac

# Or change the port in .env file
PORT=8001
```

**Prevention:**
- Always use `Ctrl+C` to stop the server gracefully
- Use process managers like systemd or supervisord in production

---

### Issue 1.2: API Returns 500 Internal Server Error

**Symptoms:**
- All API endpoints return 500 errors
- Error logs show `ModuleNotFoundError` or `ImportError`

**Root Cause:**
Missing Python dependencies or incorrect virtual environment.

**Solution:**
```bash
# Activate virtual environment
source venv/bin/activate  # Linux/Mac
.\venv\Scripts\activate   # Windows

# Reinstall dependencies
pip install -r requirements.txt

# Verify installation
pip list | grep fastapi
pip list | grep pymongo

# Restart server
python main.py
```

**Prevention:**
- Always activate virtual environment before running
- Keep requirements.txt updated
- Use Docker for consistent environments

---

### Issue 1.3: Slow API Response Times (>100ms)

**Symptoms:**
- API responses take longer than 100ms
- Timeout errors in browser extension
- Performance degradation under load

**Root Cause:**
- Database queries not optimized
- Redis cache not working
- External API calls blocking
- Too many concurrent requests

**Solution:**
```bash
# Check Redis connection
redis-cli ping
# Should return: PONG

# Check MongoDB indexes
mongo
> use phishing_detection
> db.url_analysis.getIndexes()

# Monitor API performance
curl http://localhost:8000/api/v1/metrics

# Check logs for slow queries
tail -f logs/api.log | grep "slow_query"
```

**Optimization Steps:**
1. Enable Redis caching in `.env`:
   ```
   REDIS_ENABLED=true
   CACHE_TTL=3600
   ```

2. Add database indexes:
   ```python
   db.url_analysis.createIndex({"url": 1})
   db.url_analysis.createIndex({"domain": 1})
   db.url_analysis.createIndex({"timestamp": -1})
   ```

3. Enable parallel execution:
   ```python
   PARALLEL_DETECTION=true
   MAX_WORKERS=4
   ```

**Prevention:**
- Monitor response times with Prometheus/Grafana
- Set up alerts for p95 > 100ms
- Regular performance testing

---

## Database Connection Problems

### Issue 2.1: MongoDB Connection Failed

**Symptoms:**
- Error: `pymongo.errors.ServerSelectionTimeoutError`
- API can't connect to MongoDB
- Database operations fail

**Root Cause:**
- MongoDB service not running
- Incorrect connection string
- Network/firewall issues
- Authentication failure

**Solution:**
```bash
# Check if MongoDB is running
docker ps | grep mongo          # Docker
systemctl status mongod         # Linux
net start MongoDB               # Windows

# Test connection
mongo mongodb://localhost:27017
# Or with authentication
mongo mongodb://user:pass@localhost:27017/phishing_detection

# Check connection string in .env
MONGODB_URI=mongodb://localhost:27017/phishing_detection
MONGODB_USER=admin
MONGODB_PASSWORD=your_password

# Restart MongoDB
docker-compose restart mongodb  # Docker
systemctl restart mongod        # Linux
```

**Prevention:**
- Use connection pooling
- Implement retry logic with exponential backoff
- Monitor database health

---

### Issue 2.2: Database Queries Timing Out

**Symptoms:**
- Queries take >5 seconds
- `pymongo.errors.ExecutionTimeout` errors
- API becomes unresponsive

**Root Cause:**
- Missing indexes on frequently queried fields
- Large collection scans
- Insufficient database resources

**Solution:**
```javascript
// Connect to MongoDB
mongo

// Check slow queries
db.setProfilingLevel(2)
db.system.profile.find().sort({millis: -1}).limit(10)

// Add missing indexes
db.url_analysis.createIndex({"url": 1})
db.url_analysis.createIndex({"domain": 1, "timestamp": -1})
db.email_analysis.createIndex({"sender": 1})
db.threat_intel.createIndex({"indicator": 1, "source": 1})

// Check index usage
db.url_analysis.find({domain: "example.com"}).explain("executionStats")
```

**Prevention:**
- Create indexes during initial setup
- Monitor query performance
- Use aggregation pipelines for complex queries
- Implement query timeouts

---

## Redis Cache Issues

### Issue 3.1: Redis Connection Refused

**Symptoms:**
- Error: `redis.exceptions.ConnectionError: Connection refused`
- Cache operations fail
- API falls back to database for every request

**Root Cause:**
- Redis service not running
- Incorrect Redis host/port
- Redis maxmemory limit reached

**Solution:**
```bash
# Check if Redis is running
docker ps | grep redis          # Docker
systemctl status redis          # Linux
redis-cli ping                  # Should return PONG

# Check Redis configuration
redis-cli
> INFO memory
> CONFIG GET maxmemory

# Restart Redis
docker-compose restart redis    # Docker
systemctl restart redis         # Linux

# Update .env if needed
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_PASSWORD=your_password
```

**Prevention:**
- Set appropriate maxmemory policy
- Monitor Redis memory usage
- Implement connection pooling

---

### Issue 3.2: Cache Hit Rate Too Low (<50%)

**Symptoms:**
- Most requests hit database instead of cache
- Slow response times
- High database load

**Root Cause:**
- Cache TTL too short
- Cache keys not consistent
- Cache eviction policy too aggressive

**Solution:**
```bash
# Check cache statistics
redis-cli
> INFO stats
> INFO keyspace

# Check cache hit rate
# hits / (hits + misses) should be > 0.8

# Adjust TTL in .env
CACHE_TTL=3600  # 1 hour for domain reputation
URL_CACHE_TTL=86400  # 24 hours for URL analysis

# Check cache keys
redis-cli KEYS "domain:*"
redis-cli KEYS "url:*"
```

**Optimization:**
1. Increase cache TTL for stable data
2. Use consistent cache key format
3. Implement cache warming for popular domains
4. Set maxmemory-policy to `allkeys-lru`

**Prevention:**
- Monitor cache hit rate
- Set up alerts for hit rate < 70%
- Regular cache performance reviews

---

## Browser Extension Problems

### Issue 4.1: Extension Not Loading

**Symptoms:**
- Extension icon doesn't appear in browser
- Extension not listed in chrome://extensions
- Installation fails

**Root Cause:**
- Manifest.json errors
- Missing required files
- Browser version incompatibility

**Solution:**
```bash
# Check manifest.json syntax
cat manifest.json | python -m json.tool

# Verify all files exist
ls -la src/
ls -la icons/

# Check browser console for errors
# Open chrome://extensions
# Enable "Developer mode"
# Click "Load unpacked"
# Select extension directory

# Check for errors in console
```

**Common Manifest Errors:**
- Missing required permissions
- Invalid icon paths
- Incorrect manifest_version
- Missing background script

**Prevention:**
- Validate manifest.json before deployment
- Test on multiple browser versions
- Use manifest v3 for Chrome 88+

---

### Issue 4.2: Extension Can't Connect to Backend API

**Symptoms:**
- Extension shows "Connection Error"
- Network requests fail with CORS errors
- API calls timeout

**Root Cause:**
- Backend API not running
- CORS not configured
- Incorrect API URL in extension
- Network/firewall blocking requests

**Solution:**
```javascript
// Check API URL in extension config
// src/config.js
const API_URL = "http://localhost:8000/api/v1"

// Test API connection
fetch(`${API_URL}/health`)
  .then(r => r.json())
  .then(console.log)
  .catch(console.error)

// Check CORS configuration in backend
// main.py
app.add_middleware(
    CORSMiddleware,
    allow_origins=["chrome-extension://*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

**Prevention:**
- Configure CORS properly
- Use environment-specific API URLs
- Implement retry logic in extension

---

### Issue 4.3: Extension Shows Incorrect Verdicts

**Symptoms:**
- Known phishing sites marked as legitimate
- Legitimate sites marked as phishing
- Inconsistent results

**Root Cause:**
- Outdated threat intelligence
- Model needs retraining
- Cache serving stale data

**Solution:**
```bash
# Force threat intelligence sync
curl -X POST http://localhost:8000/api/v1/admin/sync-threat-feeds \
  -H "Authorization: Bearer $API_KEY"

# Clear cache for specific domain
redis-cli DEL "domain:suspicious-site.com"

# Check model version
curl http://localhost:8000/api/v1/admin/model-info

# Submit feedback
curl -X POST http://localhost:8000/api/v1/feedback \
  -H "Content-Type: application/json" \
  -d '{
    "scanId": "abc123",
    "userVerdict": false,
    "confidence": 0.9,
    "reason": "This is a legitimate site"
  }'
```

**Prevention:**
- Regular threat intelligence updates
- Monitor model accuracy
- Collect user feedback
- Implement A/B testing for model updates

---

## Email Plugin Issues

### Issue 5.1: Gmail Plugin Not Authorized

**Symptoms:**
- Error: `401 Unauthorized`
- Plugin can't access Gmail
- OAuth flow fails

**Root Cause:**
- OAuth token expired
- Insufficient permissions
- API credentials not configured

**Solution:**
```bash
# Re-authorize Gmail access
# 1. Go to plugin settings
# 2. Click "Disconnect Gmail"
# 3. Click "Connect Gmail"
# 4. Grant all requested permissions

# Check OAuth scopes in code
GMAIL_SCOPES = [
    'https://www.googleapis.com/auth/gmail.readonly',
    'https://www.googleapis.com/auth/gmail.modify'
]

# Verify API credentials
# Check .env file
GMAIL_CLIENT_ID=your_client_id
GMAIL_CLIENT_SECRET=your_client_secret
GMAIL_REDIRECT_URI=http://localhost:8000/auth/gmail/callback
```

**Prevention:**
- Implement token refresh logic
- Handle OAuth errors gracefully
- Store tokens securely

---

### Issue 5.2: Emails Not Being Analyzed

**Symptoms:**
- No phishing alerts in inbox
- Plugin appears inactive
- Email analysis not triggered

**Root Cause:**
- Plugin not enabled
- Email filters not configured
- API quota exceeded

**Solution:**
```bash
# Check plugin status
curl http://localhost:8000/api/v1/plugins/status \
  -H "Authorization: Bearer $API_KEY"

# Check email analysis logs
tail -f logs/email_plugin.log

# Verify email filters
# Settings > Filters > Check "Analyze incoming emails"

# Check API quota
curl http://localhost:8000/api/v1/admin/quota \
  -H "Authorization: Bearer $API_KEY"
```

**Prevention:**
- Monitor plugin health
- Set up quota alerts
- Implement rate limiting

---

## Docker & Deployment Issues

### Issue 6.1: Docker Compose Fails to Start

**Symptoms:**
- `docker-compose up` fails
- Containers exit immediately
- Port conflicts

**Root Cause:**
- Port already in use
- Missing environment variables
- Docker daemon not running
- Insufficient resources

**Solution:**
```bash
# Check Docker status
docker --version
docker ps

# Check for port conflicts
netstat -ano | findstr :8000  # Windows
lsof -i :8000                 # Linux/Mac

# Check environment variables
cat .env

# View container logs
docker-compose logs -f

# Restart Docker daemon
systemctl restart docker      # Linux
# Restart Docker Desktop      # Windows/Mac

# Clean up and restart
docker-compose down
docker-compose up --build
```

**Common Issues:**
- Missing `.env` file
- Incorrect MongoDB/Redis credentials
- Insufficient disk space
- Memory limits too low

**Prevention:**
- Use `.env.example` as template
- Document all required environment variables
- Set appropriate resource limits

---

### Issue 6.2: Container Keeps Restarting

**Symptoms:**
- Container status shows "Restarting"
- Application crashes on startup
- Health checks failing

**Root Cause:**
- Application error on startup
- Missing dependencies
- Database connection failure
- Configuration error

**Solution:**
```bash
# Check container logs
docker logs phishing-api

# Check health status
docker inspect phishing-api | grep Health

# Enter container for debugging
docker exec -it phishing-api /bin/bash

# Check application logs inside container
cat /app/logs/api.log

# Test database connection
docker exec -it phishing-api python -c "
from pymongo import MongoClient
client = MongoClient('mongodb://mongodb:27017')
print(client.server_info())
"
```

**Prevention:**
- Implement proper health checks
- Add startup probes
- Use init containers for dependencies

---

## Performance Problems

### Issue 7.1: High CPU Usage

**Symptoms:**
- CPU usage consistently >80%
- System becomes unresponsive
- Slow API responses

**Root Cause:**
- Too many concurrent requests
- Inefficient algorithms
- Visual detection engine overload
- Memory leaks

**Solution:**
```bash
# Check CPU usage
docker stats

# Identify CPU-intensive processes
top -c  # Linux
# Or use htop for better visualization

# Check API metrics
curl http://localhost:8000/api/v1/metrics

# Reduce concurrent workers
# In .env
MAX_WORKERS=2
PARALLEL_DETECTION=false

# Disable visual detection temporarily
VISUAL_DETECTION_ENABLED=false
```

**Optimization:**
1. Implement request queuing
2. Add rate limiting per user
3. Use async/await properly
4. Profile code to find bottlenecks

**Prevention:**
- Monitor CPU usage
- Set up auto-scaling
- Implement circuit breakers

---

### Issue 7.2: High Memory Usage

**Symptoms:**
- Memory usage grows over time
- Out of memory errors
- Container killed by OOM killer

**Root Cause:**
- Memory leaks
- Large objects not garbage collected
- Too many cached items
- Selenium browser instances not closed

**Solution:**
```bash
# Check memory usage
docker stats
free -h  # Linux

# Check Python memory usage
import tracemalloc
tracemalloc.start()
# ... run code ...
snapshot = tracemalloc.take_snapshot()
top_stats = snapshot.statistics('lineno')
for stat in top_stats[:10]:
    print(stat)

# Clear Redis cache
redis-cli FLUSHDB

# Restart containers
docker-compose restart

# Set memory limits
# docker-compose.yml
services:
  api:
    mem_limit: 2g
    mem_reservation: 1g
```

**Prevention:**
- Implement proper cleanup in Selenium
- Set Redis maxmemory limit
- Monitor memory usage
- Use memory profiling tools

---

## External API Integration Issues

### Issue 8.1: Gemini API Rate Limit Exceeded

**Symptoms:**
- Error: `429 Too Many Requests`
- NLP classification fails
- Fallback to rule-based detection

**Root Cause:**
- Too many API calls
- Quota exceeded
- No rate limiting implemented

**Solution:**
```bash
# Check API usage
curl https://generativelanguage.googleapis.com/v1/models \
  -H "Authorization: Bearer $GEMINI_API_KEY"

# Implement caching for identical requests
# In .env
GEMINI_CACHE_ENABLED=true
GEMINI_CACHE_TTL=3600

# Add rate limiting
# config.py
GEMINI_MAX_REQUESTS_PER_MINUTE=60
GEMINI_RETRY_AFTER=60

# Use exponential backoff
import time
from tenacity import retry, stop_after_attempt, wait_exponential

@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=4, max=10))
def call_gemini_api(prompt):
    # API call here
    pass
```

**Prevention:**
- Implement request caching
- Use rate limiting
- Monitor API usage
- Set up quota alerts

---

### Issue 8.2: MISP/OTX API Connection Timeout

**Symptoms:**
- Threat intelligence queries timeout
- Error: `requests.exceptions.Timeout`
- Stale threat data

**Root Cause:**
- Network latency
- API server overloaded
- Firewall blocking requests
- DNS resolution issues

**Solution:**
```bash
# Test connectivity
curl -v https://otx.alienvault.com/api/v1/indicators/domain/example.com

# Check DNS resolution
nslookup otx.alienvault.com
dig otx.alienvault.com

# Increase timeout
# In .env
THREAT_INTEL_TIMEOUT=30  # seconds

# Use fallback sources
THREAT_INTEL_FALLBACK_ENABLED=true

# Check firewall rules
# Allow outbound HTTPS to:
# - otx.alienvault.com
# - misp.example.com
```

**Prevention:**
- Implement retry logic
- Use multiple threat intelligence sources
- Cache threat data locally
- Monitor API health

---

## Visual Detection Engine Issues

### Issue 9.1: Selenium WebDriver Crashes

**Symptoms:**
- Error: `selenium.common.exceptions.WebDriverException`
- Screenshot capture fails
- Visual analysis unavailable

**Root Cause:**
- ChromeDriver version mismatch
- Chrome browser not installed
- Insufficient memory
- Timeout exceeded

**Solution:**
```bash
# Check Chrome and ChromeDriver versions
google-chrome --version
chromedriver --version
# Versions should match

# Update ChromeDriver
# Download from: https://chromedriver.chromium.org/
# Or use webdriver-manager
pip install webdriver-manager

# In code:
from selenium import webdriver
from webdriver_manager.chrome import ChromeDriverManager

driver = webdriver.Chrome(ChromeDriverManager().install())

# Increase timeout
# In .env
SELENIUM_TIMEOUT=30
SELENIUM_PAGE_LOAD_TIMEOUT=20

# Use headless mode
SELENIUM_HEADLESS=true
```

**Prevention:**
- Use webdriver-manager for automatic updates
- Implement proper cleanup (driver.quit())
- Set resource limits
- Monitor Selenium health

---

### Issue 9.2: Visual Analysis Takes Too Long

**Symptoms:**
- Visual detection exceeds 30 seconds
- API response time >100ms
- Timeouts in browser extension

**Root Cause:**
- Complex JavaScript on page
- Large images/resources
- Slow network
- Page never finishes loading

**Solution:**
```python
# Implement timeout and fallback
from selenium.common.exceptions import TimeoutException

try:
    driver.set_page_load_timeout(10)
    driver.get(url)
except TimeoutException:
    # Skip visual analysis
    return None

# Disable images for faster loading
chrome_options = Options()
prefs = {"profile.managed_default_content_settings.images": 2}
chrome_options.add_experimental_option("prefs", prefs)

# Use lazy loading
VISUAL_DETECTION_LAZY=true
VISUAL_DETECTION_ASYNC=true
```

**Prevention:**
- Make visual analysis optional
- Implement async processing
- Set strict timeouts
- Cache visual analysis results

---

## Threat Intelligence Sync Failures

### Issue 10.1: Feed Synchronization Fails

**Symptoms:**
- Threat data not updating
- Error: `Failed to sync threat feeds`
- Stale indicators in database

**Root Cause:**
- API credentials expired
- Network connectivity issues
- API format changed
- Database write failure

**Solution:**
```bash
# Check sync status
curl http://localhost:8000/api/v1/admin/threat-intel/status \
  -H "Authorization: Bearer $API_KEY"

# Manual sync
curl -X POST http://localhost:8000/api/v1/admin/threat-intel/sync \
  -H "Authorization: Bearer $API_KEY"

# Check sync logs
tail -f logs/threat_intel_sync.log

# Verify API credentials
# In .env
MISP_URL=https://misp.example.com
MISP_API_KEY=your_api_key
OTX_API_KEY=your_otx_key

# Test API connection
curl -H "Authorization: $MISP_API_KEY" \
  https://misp.example.com/attributes/restSearch
```

**Prevention:**
- Monitor sync job status
- Set up alerts for failed syncs
- Implement retry logic
- Keep API credentials updated

---

### Issue 10.2: Duplicate Threat Indicators

**Symptoms:**
- Same indicator appears multiple times
- Database size grows rapidly
- Slow threat lookups

**Root Cause:**
- No deduplication logic
- Multiple sources providing same data
- Sync job running multiple times

**Solution:**
```javascript
// Create unique index in MongoDB
db.threat_intel.createIndex(
  {"indicator": 1, "source": 1},
  {unique: true}
)

// Implement upsert logic
db.threat_intel.updateOne(
  {indicator: "example.com", source: "MISP"},
  {$set: {confidence: 0.9, timestamp: new Date()}},
  {upsert: true}
)

// Clean up duplicates
db.threat_intel.aggregate([
  {$group: {
    _id: {indicator: "$indicator", source: "$source"},
    count: {$sum: 1},
    ids: {$push: "$_id"}
  }},
  {$match: {count: {$gt: 1}}}
])
```

**Prevention:**
- Use unique indexes
- Implement upsert operations
- Regular database maintenance

---

## Authentication & Authorization Problems

### Issue 11.1: API Key Authentication Fails

**Symptoms:**
- Error: `401 Unauthorized`
- Valid API key rejected
- Authentication header missing

**Root Cause:**
- API key expired
- Incorrect header format
- API key not in database
- Rate limit exceeded

**Solution:**
```bash
# Check API key format
# Should be: Authorization: Bearer <api_key>

# Test with curl
curl -H "Authorization: Bearer your_api_key" \
  http://localhost:8000/api/v1/analyze/url \
  -d '{"url": "https://example.com"}'

# Generate new API key
curl -X POST http://localhost:8000/api/v1/auth/api-key \
  -H "Content-Type: application/json" \
  -d '{"userId": "user123", "name": "My API Key"}'

# Check API key in database
mongo
> use phishing_detection
> db.api_keys.find({key: "your_api_key"})

# Verify expiration
> db.api_keys.find({key: "your_api_key", expiresAt: {$gt: new Date()}})
```

**Prevention:**
- Set reasonable expiration times
- Implement key rotation
- Monitor authentication failures

---

### Issue 11.2: OAuth Token Expired

**Symptoms:**
- Email plugin stops working
- Error: `invalid_grant`
- Re-authentication required

**Root Cause:**
- Access token expired
- Refresh token not used
- Token revoked by user

**Solution:**
```python
# Implement token refresh
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request

def refresh_token_if_needed(credentials):
    if credentials.expired and credentials.refresh_token:
        credentials.refresh(Request())
        # Save updated credentials
        save_credentials(credentials)
    return credentials

# Use in API calls
credentials = load_credentials()
credentials = refresh_token_if_needed(credentials)
service = build('gmail', 'v1', credentials=credentials)
```

**Prevention:**
- Implement automatic token refresh
- Store refresh tokens securely
- Handle token expiration gracefully

---

## Logging & Monitoring Issues

### Issue 12.1: Logs Not Being Generated

**Symptoms:**
- Log files empty or missing
- Can't debug issues
- No audit trail

**Root Cause:**
- Logging not configured
- Incorrect log file path
- Insufficient permissions
- Log level too high

**Solution:**
```bash
# Check logging configuration
# config.py
LOGGING_LEVEL=INFO
LOG_FILE_PATH=/app/logs/api.log

# Create log directory
mkdir -p /app/logs
chmod 755 /app/logs

# Test logging
python -c "
import logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
logger.info('Test log message')
"

# Check log file permissions
ls -la /app/logs/

# Tail logs in real-time
tail -f /app/logs/api.log
```

**Prevention:**
- Configure logging early in application startup
- Use structured logging (JSON format)
- Implement log rotation

---

### Issue 12.2: Prometheus Metrics Not Available

**Symptoms:**
- `/metrics` endpoint returns 404
- Grafana dashboards empty
- No performance data

**Root Cause:**
- Prometheus client not installed
- Metrics endpoint not configured
- Firewall blocking access

**Solution:**
```bash
# Install Prometheus client
pip install prometheus-client

# Enable metrics endpoint
# main.py
from prometheus_client import make_asgi_app

metrics_app = make_asgi_app()
app.mount("/metrics", metrics_app)

# Test metrics endpoint
curl http://localhost:8000/metrics

# Check Prometheus configuration
# prometheus.yml
scrape_configs:
  - job_name: 'phishing-api'
    static_configs:
      - targets: ['localhost:8000']
```

**Prevention:**
- Include metrics in initial setup
- Document metrics endpoints
- Monitor metrics collection

---

## Getting Help

### When to Escalate

Escalate to the development team if:
- Issue persists after following troubleshooting steps
- Data loss or corruption occurs
- Security incident suspected
- System-wide outage
- Performance degradation affects all users

### Support Channels

- **GitHub Issues**: https://github.com/your-org/phishing-detection/issues
- **Slack**: #phishing-detection-support
- **Email**: support@example.com
- **On-call**: Use PagerDuty for production incidents

### Information to Provide

When reporting issues, include:
1. Error messages (full stack trace)
2. Steps to reproduce
3. Environment details (OS, Docker version, etc.)
4. Relevant log files
5. API request/response examples
6. Screenshots if applicable

---

## Appendix: Useful Commands

### Health Checks
```bash
# API health
curl http://localhost:8000/api/v1/health

# MongoDB health
mongo --eval "db.adminCommand('ping')"

# Redis health
redis-cli ping

# Docker health
docker ps --filter "health=unhealthy"
```

### Log Analysis
```bash
# Find errors in logs
grep -i error /app/logs/api.log

# Count error types
grep -i error /app/logs/api.log | cut -d':' -f2 | sort | uniq -c

# Monitor logs in real-time
tail -f /app/logs/api.log | grep -i "error\|warning"
```

### Performance Monitoring
```bash
# API response times
curl -w "@curl-format.txt" -o /dev/null -s http://localhost:8000/api/v1/analyze/url

# Database query performance
mongo --eval "db.setProfilingLevel(2)"

# Redis performance
redis-cli --latency
```

### Database Maintenance
```bash
# Compact database
mongo
> use phishing_detection
> db.runCommand({compact: 'url_analysis'})

# Rebuild indexes
> db.url_analysis.reIndex()

# Check database size
> db.stats()
```

---

**Last Updated:** 2026-04-15
**Version:** 1.0.0
