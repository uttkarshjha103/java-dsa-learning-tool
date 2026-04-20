# Quick Reference: URL Interception and Scanning

## Key Features at a Glance

### 1. URL Interception
- **Event:** `webNavigation.onBeforeNavigate`
- **Scope:** Main frame only (frameId === 0)
- **Behavior:** Non-blocking, asynchronous analysis
- **Result:** Threat alert sent to content script if phishing detected

### 2. Caching
- **Storage:** Chrome local storage
- **TTL:** 24 hours
- **Response Time:** 5-15ms (target: <100ms)
- **Cleanup:** Every 6 hours

### 3. API Communication
- **Endpoint:** POST `/api/v1/analyze/url`
- **Authentication:** Bearer token
- **Timeout:** 5 seconds
- **Retry:** 3 attempts with exponential backoff (1s, 2s, 4s)

### 4. Error Handling
- **Fallback 1:** Return cached data if available
- **Fallback 2:** Return error response if no cache
- **Logging:** All errors logged with context

## Code Examples

### Analyze a URL
```javascript
// From content script
chrome.runtime.sendMessage({
  action: 'analyzeURL',
  url: 'https://example.com',
  context: { referrer: 'https://google.com' }
}, (response) => {
  if (response.success) {
    console.log('Verdict:', response.data.verdict);
  }
});
```

### Submit Feedback
```javascript
chrome.runtime.sendMessage({
  action: 'submitFeedback',
  scanId: 'scan_12345',
  feedback: {
    verdict: false, // false = legitimate
    confidence: 0.9,
    reason: 'This is my bank'
  }
}, (response) => {
  if (response.success) {
    console.log('Feedback submitted');
  }
});
```

### Report Phishing
```javascript
chrome.runtime.sendMessage({
  action: 'reportPhishing',
  url: 'https://malicious-site.com',
  details: {
    type: 'phishing',
    description: 'Fake login page'
  }
}, (response) => {
  if (response.success) {
    console.log('Report submitted');
  }
});
```

### Get Statistics
```javascript
chrome.runtime.sendMessage({
  action: 'getStats'
}, (response) => {
  if (response.success) {
    console.log('Cache hits:', response.data.cacheHits);
    console.log('API errors:', response.data.apiErrors);
  }
});
```

## Configuration

### API Base URL
```javascript
// In background.js
const API_BASE_URL = 'http://localhost:8000/api/v1';
```

### Timeouts and Retries
```javascript
const API_TIMEOUT = 5000; // 5 seconds
const MAX_RETRY_ATTEMPTS = 3;
const INITIAL_RETRY_DELAY = 1000; // 1 second
```

### Cache Settings
```javascript
const CACHE_DURATION = 24 * 60 * 60 * 1000; // 24 hours
const CACHE_CLEANUP_INTERVAL = 6 * 60 * 60 * 1000; // 6 hours
```

## Response Format

### Success Response
```json
{
  "url": "https://example.com",
  "verdict": "LEGITIMATE",
  "confidence": 0.95,
  "riskScore": 0.05,
  "analysisTimeMs": 45,
  "fromCache": false,
  "responseTimeMs": 52
}
```

### Phishing Response
```json
{
  "url": "https://malicious-site.com",
  "verdict": "PHISHING",
  "confidence": 0.92,
  "riskScore": 0.92,
  "analysisTimeMs": 78,
  "fromCache": false,
  "responseTimeMs": 85
}
```

### Error Response
```json
{
  "url": "https://example.com",
  "verdict": "UNKNOWN",
  "confidence": 0,
  "error": "API request timeout after 5000ms",
  "fromCache": false,
  "fallbackUsed": false
}
```

### Fallback Response
```json
{
  "url": "https://example.com",
  "verdict": "LEGITIMATE",
  "confidence": 0.95,
  "fromCache": true,
  "fallbackUsed": true,
  "responseTimeMs": 8
}
```

## Logging

### Log Levels
- **INFO:** Normal operations
- **WARN:** Retry attempts, fallback usage
- **ERROR:** API failures, analysis errors
- **DEBUG:** Detailed operation tracking

### Example Logs
```
[2024-01-15T10:30:45.123Z] [INFO] Cache hit for URL: https://example.com (45.23ms)
[2024-01-15T10:30:46.456Z] [WARN] API analysis failed on attempt 1, retrying in 1000ms: Network error
[2024-01-15T10:30:47.789Z] [ERROR] API analysis failed after 3 attempts for URL: https://example.com
[2024-01-15T10:30:48.012Z] [DEBUG] Navigation detected: https://example.com (Tab: 1)
```

## Performance Targets

| Metric | Target | Typical |
|--------|--------|---------|
| Cache Hit | <100ms | 5-15ms |
| API Success | <500ms | 100-300ms |
| API Timeout | 5000ms | 5000ms |
| Retry Max | ~7s | 6-7s |

## Troubleshooting

### Cache not working?
1. Check Chrome storage permissions
2. Verify cache initialization: `chrome.storage.local.get(null, console.log)`
3. Clear cache: `chrome.storage.local.clear()`

### API requests timing out?
1. Verify backend is running: `curl http://localhost:8000/api/v1/health`
2. Check network connectivity
3. Increase timeout if needed

### Auth token not found?
1. Set token: `chrome.storage.sync.set({ authToken: 'your_token' })`
2. Verify token format (should be valid JWT)
3. Check token expiration

### High error rate?
1. Check backend logs
2. Verify API endpoint URLs
3. Check network connectivity
4. Review extension error logs

## Testing

### Run Unit Tests
```bash
npm test -- src/background/background.test.js
```

### Manual Testing
1. Navigate to a URL
2. Check logs: chrome://extensions/ → Details → Errors
3. Verify cache hit on second navigation
4. Test with backend stopped to verify fallback

## Files

### Main Implementation
- `src/background/background.js` - Enhanced background service worker

### Tests
- `src/background/background.test.js` - Comprehensive unit tests

### Documentation
- `IMPLEMENTATION_GUIDE.md` - Detailed implementation guide
- `TASK_6_2_SUMMARY.md` - Task completion summary
- `QUICK_REFERENCE.md` - This file

## Key Functions

### analyzeURL(url, context)
Main entry point for URL analysis. Handles caching, API calls, and fallback.

### performAPIAnalysis(url, context)
Performs API analysis with retry logic and exponential backoff.

### makeAPIRequest(endpoint, options, timeout)
Makes HTTP request with timeout handling and error management.

### getCachedResult(url)
Retrieves cached analysis result if available and not expired.

### cacheResult(url, data)
Stores analysis result in cache with TTL.

### cleanupExpiredCache()
Removes expired cache entries (>24 hours old).

## Constants

```javascript
const API_BASE_URL = 'http://localhost:8000/api/v1';
const CACHE_DURATION = 24 * 60 * 60 * 1000;
const CACHE_KEY_PREFIX = 'phishing_cache_';
const API_TIMEOUT = 5000;
const MAX_RETRY_ATTEMPTS = 3;
const INITIAL_RETRY_DELAY = 1000;
const CACHE_CLEANUP_INTERVAL = 6 * 60 * 60 * 1000;
```

## Chrome Permissions

Required permissions in manifest.json:
- `activeTab` - Access current tab
- `scripting` - Execute scripts
- `webRequest` - Monitor requests
- `tabs` - Tab management
- `storage` - Local/sync storage
- `webNavigation` - Monitor navigation
- `alarms` - Periodic tasks

## Next Steps

1. **Deploy:** Build and load in Chrome
2. **Configure:** Set API base URL and auth token
3. **Test:** Run unit tests and manual testing
4. **Monitor:** Check logs and statistics
5. **Optimize:** Adjust timeouts and cache settings as needed

## Support

For detailed information, see:
- `IMPLEMENTATION_GUIDE.md` - Full implementation details
- `background.test.js` - Test examples
- Chrome Extension API docs - https://developer.chrome.com/docs/extensions/
