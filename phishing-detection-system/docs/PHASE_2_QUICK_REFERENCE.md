# Phase 2 Quick Reference Guide

## Detection Services Overview

### 1. Gemini Service
**File:** `app/services/gemini_service.py`

```python
from app.services.gemini_service import get_gemini_service

gemini = get_gemini_service()

# Email classification
result = await gemini.classify_email(
    email_text="Verify your account",
    sender="noreply@bank.com",
    subject="Urgent"
)
# Returns: EmailClassificationResult

# Phishing intent detection
intent = await gemini.detect_phishing_intent("Verify account now!")
# Returns: dict with intent analysis

# AI-generated detection
ai_gen = await gemini.detect_ai_generated("Some text")
# Returns: dict with AI generation probability
```

---

### 2. NLP Detector
**File:** `app/services/nlp_detector.py`

```python
from app.services.nlp_detector import get_nlp_detector

nlp = get_nlp_detector()

result = await nlp.detect("Urgent: Verify your account!")
# Returns: NLPDetectionResult
# - is_phishing: bool
# - confidence: 0-100
# - indicators: list of detected patterns
```

---

### 3. URL Analyzer
**File:** `app/services/url_analyzer.py`

```python
from app.services.url_analyzer import get_url_analyzer

analyzer = get_url_analyzer()

result = await analyzer.analyze_url("https://example.com")
# Returns: URLAnalysisResult
# - risk_score: 0-100
# - indicators: list of detected issues
# - domain: extracted domain
# - has_ip: bool
```

---

### 4. Domain Reputation Scorer
**File:** `app/services/domain_reputation_scorer.py`

```python
from app.services.domain_reputation_scorer import get_domain_reputation_scorer

scorer = get_domain_reputation_scorer()

result = await scorer.score_domain("example.com")
# Returns: DomainReputationScore
# - score: 0-100
# - is_phishing: bool
# - risk_level: low/medium/high/critical
# - indicators: list of risk factors
```

---

### 5. SSL Validator
**File:** `app/services/ssl_validator.py`

```python
from app.services.ssl_validator import get_ssl_validator

validator = get_ssl_validator()

result = await validator.validate_ssl("https://example.com")
# Returns: SSLValidationResult
# - is_valid: bool
# - certificate_expired: bool
# - issuer: string
# - days_until_expiry: int
# - risk_score: 0-100
```

---

### 6. Redirect Detector
**File:** `app/services/redirect_detector.py`

```python
from app.services.redirect_detector import get_redirect_detector

detector = get_redirect_detector()

result = await detector.detect_redirects("https://example.com")
# Returns: RedirectChain
# - redirects: list of redirect URLs
# - redirect_count: int
# - is_suspicious: bool
# - risk_score: 0-100
```

---

### 7. WHOIS Checker
**File:** `app/services/whois_checker.py`

```python
from app.services.whois_checker import get_whois_checker

checker = get_whois_checker()

result = await checker.check_domain_age("example.com")
# Returns: DomainAgeInfo
# - age_days: int
# - is_new: bool
# - creation_date: string
# - expiry_date: string
# - risk_score: 0-100
```

---

## API Endpoints

### Email Detection
```
POST /api/v1/detection/email
Authorization: Bearer {token}

{
  "email_text": "string",
  "sender": "string",
  "subject": "string"
}

Response: EmailClassificationResult
```

### URL Detection
```
POST /api/v1/detection/url
Authorization: Bearer {token}

{
  "url": "string"
}

Response: URLAnalysisResult
```

### Text Detection (NLP)
```
POST /api/v1/detection/text
Authorization: Bearer {token}

{
  "text": "string"
}

Response: NLPDetectionResult
```

### Combined Detection
```
POST /api/v1/detection/combined
Authorization: Bearer {token}

{
  "email_text": "string",
  "sender": "string",
  "subject": "string",
  "urls": ["string"]
}

Response: CombinedAnalysisResult
```

### Phishing Intent
```
POST /api/v1/detection/phishing-intent
Authorization: Bearer {token}

{
  "text": "string"
}

Response: Intent analysis
```

### AI-Generated Detection
```
POST /api/v1/detection/ai-generated
Authorization: Bearer {token}

{
  "text": "string"
}

Response: AI generation analysis
```

---

## Risk Scoring

### Overall Risk Calculation
```
overall_risk = (
  email_risk * 0.4 +
  url_risk * 0.3 +
  nlp_risk * 0.3
)
```

### Risk Levels
- **0-25:** Low (Safe)
- **25-50:** Medium (Caution)
- **50-75:** High (Suspicious)
- **75-100:** Critical (Block)

### Recommendations
- **>80:** BLOCK - High confidence phishing
- **60-80:** WARN - Suspicious, verify sender
- **40-60:** CAUTION - Some indicators
- **<40:** ALLOW - Low risk

---

## Configuration

### Environment Variables
```bash
# Required for Gemini API
GEMINI_API_KEY=your_api_key_here

# Database
MONGODB_URL=mongodb://localhost:27017
REDIS_URL=redis://localhost:6379

# Server
HOST=127.0.0.1
PORT=8000
```

### Getting Gemini API Key
1. Visit: https://makersuite.google.com/app/apikey
2. Click "Create API Key"
3. Copy the key
4. Set environment variable: `export GEMINI_API_KEY=your_key`

---

## Testing

### Run All Detection Tests
```bash
pytest tests/test_detection_services.py -v
```

### Run Specific Test
```bash
pytest tests/test_detection_services.py::TestURLAnalyzer -v
```

### Test with Coverage
```bash
pytest tests/test_detection_services.py --cov=app.services -v
```

---

## Performance Tips

### Caching
- Domain reputation: 24-hour cache
- SSL validation: In-memory cache
- WHOIS results: 24-hour cache

### Optimization
- Use combined endpoint for batch analysis
- Cache results for repeated URLs
- Parallel execution of detection services

### Timeouts
- SSL validation: 5 seconds
- Redirect detection: 10 seconds
- Gemini API: Depends on API response

---

## Common Issues

### Gemini API Not Working
```
Error: GEMINI_API_KEY not set
Solution: Set environment variable and restart server
```

### WHOIS Lookup Failed
```
Error: WHOIS lookup failed
Solution: Domain may not have public WHOIS info
```

### SSL Certificate Error
```
Error: Could not get certificate
Solution: Domain may not have SSL or firewall blocking
```

### Redirect Detection Timeout
```
Error: Timeout following redirects
Solution: URL may have infinite redirects or slow server
```

---

## Example Usage

### Python Client
```python
import httpx
import asyncio

async def test_detection():
    async with httpx.AsyncClient() as client:
        # Login
        login_response = await client.post(
            "http://localhost:8000/api/v1/auth/login",
            json={
                "email": "user@example.com",
                "password": "password"
            }
        )
        token = login_response.json()["access_token"]
        
        # Analyze email
        headers = {"Authorization": f"Bearer {token}"}
        response = await client.post(
            "http://localhost:8000/api/v1/detection/email",
            headers=headers,
            json={
                "email_text": "Verify your account now!",
                "sender": "noreply@bank.com",
                "subject": "Urgent"
            }
        )
        print(response.json())

asyncio.run(test_detection())
```

### cURL
```bash
# Get token
TOKEN=$(curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"user@example.com","password":"password"}' \
  | jq -r '.access_token')

# Analyze email
curl -X POST http://localhost:8000/api/v1/detection/email \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "email_text": "Verify your account now!",
    "sender": "noreply@bank.com",
    "subject": "Urgent"
  }'
```

---

## Next Steps

1. **Set up Gemini API key** for email classification
2. **Test detection endpoints** with sample data
3. **Integrate with frontend** for user interface
4. **Proceed to Phase 3** for visual detection

---

**Phase 2 Complete!** Ready for Phase 3 implementation.

