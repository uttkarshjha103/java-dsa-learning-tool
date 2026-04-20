# Authentication & Authorization Guide

## Overview

The Phishing Detection System implements a comprehensive authentication and authorization system supporting:
- OAuth 2.0 with JWT tokens
- API key authentication for service-to-service communication
- Role-based access control (RBAC)
- Token refresh mechanism
- Token blacklisting for logout

## Authentication Methods

### 1. JWT Token Authentication (OAuth 2.0)

Used for user login/registration and interactive API access.

**Endpoints:**
- `POST /api/v1/auth/register` - Register new user
- `POST /api/v1/auth/login` - Login with email/password
- `POST /api/v1/auth/refresh` - Refresh access token
- `POST /api/v1/auth/logout` - Logout (blacklist token)

**Token Structure:**
```json
{
  "user_id": "user_id_string",
  "email": "user@example.com",
  "role": "user|analyst|admin",
  "exp": 1234567890,
  "type": "access"
}
```

**Usage:**
```bash
# Register
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "full_name": "John Doe",
    "password": "secure_password",
    "role": "user"
  }'

# Login
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "password": "secure_password"
  }'

# Use token in requests
curl -X GET http://localhost:8000/api/v1/auth/me \
  -H "Authorization: Bearer <access_token>"
```

### 2. API Key Authentication

Used for service-to-service communication and automated tools.

**Endpoints:**
- `POST /api/v1/auth/api-key` - Create new API key

**Usage:**
```bash
# Create API key
curl -X POST http://localhost:8000/api/v1/auth/api-key \
  -H "Authorization: Bearer <access_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "My Integration",
    "expires_in_days": 90
  }'

# Use API key in requests
curl -X GET http://localhost:8000/api/v1/analysis/url \
  -H "X-API-Key: <api_key>"
```

## User Roles

### Admin
- Full system access
- User management
- Configuration management
- Threat intelligence management

### Analyst
- Access to all detection endpoints
- View threat intelligence
- Submit reports
- Cannot manage users or system configuration

### User
- Access to basic detection endpoints
- Submit feedback
- View own analysis history
- Limited threat intelligence access

## Role-Based Access Control (RBAC)

Endpoints can be protected with role requirements:

```python
from app.core.auth_middleware import require_role
from app.models.user import UserRole

@router.post("/admin/users")
async def admin_endpoint(current_user: TokenData = Depends(require_role(UserRole.ADMIN))):
    # Only admins can access this
    pass
```

## Token Management

### Access Token
- **Expiration:** 30 minutes (configurable via `ACCESS_TOKEN_EXPIRE_MINUTES`)
- **Usage:** Bearer token in Authorization header
- **Refresh:** Use refresh token to get new access token

### Refresh Token
- **Expiration:** 7 days (configurable via `REFRESH_TOKEN_EXPIRE_DAYS`)
- **Usage:** POST to `/api/v1/auth/refresh` endpoint
- **Security:** Stored securely, never exposed in responses

### Token Refresh Flow
```
1. User logs in → receives access_token + refresh_token
2. Access token expires after 30 minutes
3. Client uses refresh_token to get new access_token
4. Process repeats
```

## API Key Management

### Creating API Keys
```bash
curl -X POST http://localhost:8000/api/v1/auth/api-key \
  -H "Authorization: Bearer <access_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Production Integration",
    "expires_in_days": 365
  }'
```

**Response:**
```json
{
  "api_key": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "message": "Save this key securely. It won't be shown again."
}
```

### API Key Features
- **Unique:** Each key is cryptographically unique
- **Hashed:** Keys are hashed in database (plain key shown only once)
- **Expiration:** Optional expiration date
- **Revocation:** Can be revoked at any time
- **Tracking:** Last used timestamp recorded

### API Key Rotation
1. Create new API key
2. Update client configuration with new key
3. Revoke old API key

## Security Best Practices

### For Users
1. **Never share tokens** - Treat tokens like passwords
2. **Use HTTPS** - Always use HTTPS in production
3. **Rotate API keys** - Regularly rotate API keys (every 90 days recommended)
4. **Logout when done** - Explicitly logout to blacklist tokens
5. **Secure storage** - Store tokens in secure storage (not localStorage)

### For Developers
1. **Environment variables** - Store `SECRET_KEY` in environment variables
2. **HTTPS only** - Enforce HTTPS in production
3. **Token validation** - Always validate tokens before processing
4. **Rate limiting** - Implement rate limiting on auth endpoints
5. **Audit logging** - Log all authentication events

## Configuration

### Environment Variables
```bash
# JWT Configuration
SECRET_KEY=your-secret-key-change-in-production
ACCESS_TOKEN_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_DAYS=7

# Database
MONGODB_URL=mongodb://localhost:27017
MONGODB_DB_NAME=phishing_detection

# Redis (for token blacklist)
REDIS_URL=redis://localhost:6379
```

## Database Schema

### Users Collection
```javascript
{
  _id: ObjectId,
  email: String (unique),
  full_name: String,
  password_hash: String,
  role: String (admin|analyst|user),
  is_active: Boolean,
  created_at: DateTime,
  updated_at: DateTime,
  last_login: DateTime
}
```

### API Keys Collection
```javascript
{
  _id: ObjectId,
  user_id: ObjectId,
  name: String,
  key_hash: String (unique),
  created_at: DateTime,
  last_used: DateTime,
  is_active: Boolean,
  expires_at: DateTime
}
```

## Error Handling

### Common Errors

**401 Unauthorized**
```json
{
  "detail": "Invalid authentication credentials"
}
```

**403 Forbidden**
```json
{
  "detail": "This operation requires admin role"
}
```

**400 Bad Request**
```json
{
  "detail": "User already exists"
}
```

## Testing

Run authentication tests:
```bash
pytest tests/test_auth.py -v
```

Test coverage includes:
- Password hashing and verification
- Token generation and validation
- API key generation and verification
- Token expiration
- Role-based access control

## Troubleshooting

### Token Expired
- Use refresh token to get new access token
- If refresh token also expired, user must login again

### Invalid API Key
- Verify API key is correct
- Check if API key has expired
- Check if API key has been revoked

### Access Denied
- Verify user has required role
- Check if user account is active
- Verify token is not blacklisted

## Future Enhancements

- [ ] OAuth 2.0 provider integration (Google, GitHub)
- [ ] Multi-factor authentication (MFA)
- [ ] IP whitelisting for API keys
- [ ] Audit logging dashboard
- [ ] Token usage analytics
- [ ] Automatic token rotation
