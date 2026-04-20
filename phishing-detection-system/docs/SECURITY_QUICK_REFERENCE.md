# Security Quick Reference Guide

## Quick Start

This guide provides quick examples for using the security features implemented in Phase 10.

## Input Validation and Sanitization

### Sanitize User Input

```python
from app.core.request_validator import InputSanitizer

# Sanitize a string
user_input = "<script>alert('XSS')</script>Hello"
safe_input = InputSanitizer.sanitize_string(user_input)
# Result: "Hello"

# Sanitize a dictionary
data = {
    "name": "<script>alert('XSS')</script>John",
    "email": "john@example.com"
}
safe_data = InputSanitizer.sanitize_dict(data)

# Validate for injection patterns
if not InputSanitizer.validate_no_injection(user_input):
    raise ValueError("Injection attempt detected")
```

## MongoDB Query Sanitization

### Safe Query Building

```python
from app.core.query_sanitizer import QuerySanitizer, ParameterizedQuery

# Build safe find query
filters = {"email": "user@example.com", "active": True}
safe_query = ParameterizedQuery.build_find_query(filters)
# Result: {"email": {"$eq": "user@example.com"}, "active": {"$eq": True}}

# Build safe update query
updates = {"name": "New Name", "status": "active"}
safe_update = ParameterizedQuery.build_update_query(updates)
# Result: {"$set": {"name": "New Name", "status": "active"}}

# Sanitize existing query
query = {"email": {"$eq": "user@example.com"}}
sanitized = QuerySanitizer.sanitize_query(query)
```

### Dangerous Patterns (Blocked)

```python
# These will raise ValueError
dangerous_queries = [
    {"$where": "this.password == 'test'"},  # JavaScript execution
    {"name": "function() { return true; }"},  # JavaScript code
    {"$function": "..."},  # JavaScript execution
]
```

## CSRF Protection

### Generate CSRF Token

```python
from app.core.csrf_protection import CSRFProtection

csrf = CSRFProtection("your-secret-key")
session_id = "user-session-123"

# Generate token
token = csrf.generate_token(session_id)

# Validate token
is_valid = csrf.validate_token(token, session_id)
```

### Client-Side Usage

```javascript
// Get CSRF token from response header
const csrfToken = response.headers['X-CSRF-Token'];

// Include in subsequent requests
fetch('/api/v1/report', {
    method: 'POST',
    headers: {
        'Content-Type': 'application/json',
        'X-CSRF-Token': csrfToken
    },
    body: JSON.stringify(data)
});
```

## Credential Management

### Encrypt and Store Credentials

```python
from app.core.credential_manager import CredentialManager, get_secure_api_key

# Initialize manager
manager = CredentialManager("master-encryption-key")

# Encrypt credential
api_key = "sk-1234567890abcdefghij"
encrypted = manager.store_encrypted_credential("GEMINI_API_KEY", api_key)
# Result: "enc:gAAAAABh..."

# Store in environment variable
# GEMINI_API_KEY=enc:gAAAAABh...

# Retrieve and decrypt
api_key = get_secure_api_key("GEMINI_API_KEY")
```

### Mask Credentials for Logging

```python
from app.core.credential_manager import CredentialManager

api_key = "sk-1234567890abcdefghij"
masked = CredentialManager.mask_credential(api_key)
# Result: "******************ghij"

logger.info(f"Using API key: {masked}")
```

### Rotate API Keys

```python
from app.core.credential_manager import SecretRotation

manager = CredentialManager()
rotation = SecretRotation(manager)

old_key = "old-api-key-1234567890"
new_key = "new-api-key-0987654321"

success = rotation.rotate_api_key(old_key, new_key)
```

## Audit Logging

### Log Authentication Events

```python
from app.core.audit_logger import get_audit_logger, AuditEventType

audit_logger = get_audit_logger()

# Log successful login
await audit_logger.log_authentication(
    event_type=AuditEventType.LOGIN_SUCCESS,
    user_id="user123",
    ip_address="192.168.1.1",
    user_agent="Mozilla/5.0",
    success=True,
)

# Log failed login
await audit_logger.log_authentication(
    event_type=AuditEventType.LOGIN_FAILURE,
    user_id=None,
    ip_address="192.168.1.1",
    user_agent="Mozilla/5.0",
    success=False,
    error_message="Invalid credentials",
)
```

### Log Security Events

```python
# Log WAF block
await audit_logger.log_security_event(
    event_type=AuditEventType.WAF_BLOCK,
    ip_address="192.168.1.1",
    user_agent="sqlmap/1.0",
    details={"reason": "Suspicious user agent"},
    severity=AuditSeverity.WARNING,
)

# Log injection attempt
await audit_logger.log_security_event(
    event_type=AuditEventType.INJECTION_ATTEMPT,
    ip_address="192.168.1.1",
    user_agent="Mozilla/5.0",
    details={"payload": "' OR '1'='1", "endpoint": "/api/v1/analyze/url"},
    severity=AuditSeverity.ERROR,
)
```

### Log Data Access

```python
# Log data read
await audit_logger.log_data_access(
    action="read",
    resource="user_profile",
    user_id="user123",
    ip_address="192.168.1.1",
    details={"profile_id": "profile456"},
    success=True,
)

# Log data update
await audit_logger.log_data_access(
    action="update",
    resource="user_settings",
    user_id="user123",
    ip_address="192.168.1.1",
    details={"setting": "email_notifications", "value": True},
    success=True,
)
```

### Log Analysis Events

```python
# Log URL analysis
await audit_logger.log_analysis(
    analysis_type="url",
    user_id="user123",
    ip_address="192.168.1.1",
    target="https://suspicious-site.com",
    result={"verdict": "phishing", "confidence": 0.95},
    phishing_detected=True,
)
```

### Query Audit Logs

```python
# Query by event type
logs = await audit_logger.query_audit_logs(
    event_type=AuditEventType.LOGIN_FAILURE,
    limit=100,
)

# Query by user
logs = await audit_logger.query_audit_logs(
    user_id="user123",
    limit=50,
)

# Query by IP address
logs = await audit_logger.query_audit_logs(
    ip_address="192.168.1.1",
    limit=50,
)

# Query by time range
from datetime import datetime, timedelta

start_time = datetime.utcnow() - timedelta(hours=24)
logs = await audit_logger.query_audit_logs(
    start_time=start_time,
    limit=100,
)
```

## Security Audit

### Run Security Audit

```python
from app.core.security_audit import run_security_audit

# Run full security audit
result = await run_security_audit("http://localhost:8000")

# Access results
print(f"Total vulnerabilities: {result['summary']['total_vulnerabilities']}")
print(f"Critical: {result['summary']['severity_counts']['critical']}")
print(f"High: {result['summary']['severity_counts']['high']}")

# List vulnerabilities
for vuln in result['vulnerabilities']:
    print(f"{vuln['severity']}: {vuln['description']}")
    print(f"Location: {vuln['location']}")
    print(f"Recommendation: {vuln['recommendation']}")
```

### API Endpoint (Admin Only)

```bash
# Run security audit
curl -X POST http://localhost:8000/api/v1/security/audit/run \
  -H "Authorization: Bearer <admin-token>" \
  -H "Content-Type: application/json" \
  -d '{"base_url": "http://localhost:8000"}'

# Query audit logs
curl -X POST http://localhost:8000/api/v1/security/audit/logs/query \
  -H "Authorization: Bearer <admin-token>" \
  -H "Content-Type: application/json" \
  -d '{"event_type": "login_failure", "limit": 100}'

# Get audit summary
curl -X GET http://localhost:8000/api/v1/security/audit/summary \
  -H "Authorization: Bearer <admin-token>"
```

## WAF Rules

### Check Request Safety

```python
from app.core.ddos_protection import WAFRules

# Check user agent
is_suspicious, reason = WAFRules.check_user_agent("sqlmap/1.0")
if is_suspicious:
    print(f"Blocked: {reason}")

# Check request path
is_suspicious, reason = WAFRules.check_request_path("/api/../../../etc/passwd")
if is_suspicious:
    print(f"Blocked: {reason}")

# Check request size
is_suspicious, reason = WAFRules.check_request_size(20 * 1024 * 1024)
if is_suspicious:
    print(f"Blocked: {reason}")
```

## Common Patterns

### Secure Endpoint Pattern

```python
from fastapi import APIRouter, Depends, HTTPException
from app.core.audit_logger import get_audit_logger, AuditEventType, AuditSeverity
from app.core.request_validator import InputSanitizer
from app.models.user import User
from app.api.v1.endpoints.auth import get_current_user

router = APIRouter()

@router.post("/secure-endpoint")
async def secure_endpoint(
    data: dict,
    current_user: User = Depends(get_current_user),
):
    # Sanitize input
    safe_data = InputSanitizer.sanitize_dict(data)
    
    # Validate input
    if not InputSanitizer.validate_no_injection(safe_data.get("field", "")):
        # Log security event
        audit_logger = get_audit_logger()
        await audit_logger.log_security_event(
            event_type=AuditEventType.INJECTION_ATTEMPT,
            ip_address=request.client.host,
            user_agent=request.headers.get("User-Agent", ""),
            details={"payload": data.get("field", "")},
            severity=AuditSeverity.ERROR,
        )
        raise HTTPException(status_code=400, detail="Invalid input")
    
    # Process request
    result = process_data(safe_data)
    
    # Log data access
    await audit_logger.log_data_access(
        action="create",
        resource="secure_resource",
        user_id=str(current_user.id),
        ip_address=request.client.host,
        details={"data": safe_data},
        success=True,
    )
    
    return result
```

### Secure Database Query Pattern

```python
from app.core.query_sanitizer import ParameterizedQuery, QuerySanitizer

async def find_user_by_email(email: str):
    # Build safe query
    filters = {"email": email}
    query = ParameterizedQuery.build_find_query(filters)
    
    # Execute query
    collection = db["users"]
    user = await collection.find_one(query)
    
    return user

async def update_user(user_id: str, updates: dict):
    # Build safe update
    update_doc = ParameterizedQuery.build_update_query(updates)
    
    # Execute update
    collection = db["users"]
    result = await collection.update_one(
        {"_id": user_id},
        update_doc
    )
    
    return result
```

## Environment Configuration

### Required Environment Variables

```bash
# Security
SECRET_KEY=your-secret-key-change-in-production
MASTER_ENCRYPTION_KEY=your-master-encryption-key

# CSRF
CSRF_TOKEN_EXPIRY_HOURS=24

# DDoS Protection
DDOS_MAX_REQUESTS_PER_SECOND=10
DDOS_MAX_REQUESTS_PER_MINUTE=100
DDOS_BAN_DURATION_MINUTES=60

# API Keys (can be encrypted)
GEMINI_API_KEY=enc:gAAAAABh...
MISP_API_KEY=enc:gAAAAABh...
OTX_API_KEY=enc:gAAAAABh...
```

## Testing

### Run Security Tests

```bash
# Run all security tests
pytest tests/test_security_hardening.py -v

# Run specific test class
pytest tests/test_security_hardening.py::TestInputValidation -v

# Run with coverage
pytest tests/test_security_hardening.py --cov=app.core --cov-report=html
```

## Troubleshooting

### CSRF Token Issues

```python
# Issue: CSRF token missing
# Solution: Ensure client includes X-CSRF-Token header

# Issue: CSRF token expired
# Solution: Get new token from GET request response headers

# Issue: CSRF token invalid
# Solution: Ensure session ID matches between token generation and validation
```

### Audit Logging Issues

```python
# Issue: Audit logs not persisting
# Solution: Check MongoDB connection

# Issue: Audit logs not appearing in queries
# Solution: Verify collection name and query parameters
```

### Credential Management Issues

```python
# Issue: Cannot decrypt credential
# Solution: Ensure MASTER_ENCRYPTION_KEY matches the key used for encryption

# Issue: API key validation fails
# Solution: Check API key format (minimum 20 characters, no spaces)
```

## Best Practices

1. **Always sanitize user input** before processing
2. **Use parameterized queries** for database operations
3. **Log all security events** for audit trail
4. **Rotate credentials regularly** (every 90 days)
5. **Monitor audit logs** for suspicious activity
6. **Run security audits** weekly
7. **Keep dependencies updated** for security patches
8. **Use HTTPS** in production
9. **Set strong SECRET_KEY** and MASTER_ENCRYPTION_KEY
10. **Review and update WAF rules** regularly

## Additional Resources

- [OWASP Top 10](https://owasp.org/www-project-top-ten/)
- [OWASP ASVS](https://owasp.org/www-project-application-security-verification-standard/)
- [MongoDB Security Checklist](https://docs.mongodb.com/manual/administration/security-checklist/)
- [FastAPI Security](https://fastapi.tiangolo.com/tutorial/security/)
