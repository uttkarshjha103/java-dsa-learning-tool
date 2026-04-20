# Chrome Extension Architecture

## Overview

The Phishing Detection Shield extension is built with a modular architecture that separates concerns across different components:

```
┌─────────────────────────────────────────────────────────────┐
│                    User Interface Layer                      │
├─────────────────────────────────────────────────────────────┤
│  Popup UI          │  Content Scripts      │  Injected Code  │
│  (popup.html)      │  (content.js)         │  (injected.js)  │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│                  Background Service Worker                   │
│                    (background.js)                           │
│  - URL Interception                                          │
│  - API Communication                                         │
│  - Cache Management                                          │
│  - Message Routing                                           │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│                    Utility Modules                           │
├─────────────────────────────────────────────────────────────┤
│  Logger      │  Storage Manager  │  API Client  │  Config   │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│                  Backend API (FastAPI)                       │
│              http://localhost:8000/api/v1                    │
└─────────────────────────────────────────────────────────────┘
```

## Component Details

### 1. Popup UI (popup.html, popup.css, popup.js)

**Purpose**: User-facing interface for extension controls

**Responsibilities**:
- Display current page URL
- Show analysis results
- Provide quick action buttons
- Manage user settings
- Display cache status
- Collect user feedback

**Key Features**:
- Real-time result display
- Settings persistence
- Feedback modal
- Cache management UI

### 2. Content Script (content.js)

**Purpose**: Runs in page context to interact with DOM

**Responsibilities**:
- Intercept form submissions
- Display threat alerts
- Highlight suspicious links
- Block dangerous form submissions
- Listen for background messages

**Key Features**:
- Form submission interception
- Alert banner display
- Modal dialogs for blocking
- Link highlighting
- User interaction handling

### 3. Background Service Worker (background.js)

**Purpose**: Central orchestration and API communication

**Responsibilities**:
- Intercept URL navigation
- Send URLs to backend API
- Manage local cache
- Route messages between components
- Handle authentication
- Perform cache cleanup

**Key Features**:
- Web navigation listener
- API request handling
- Cache management
- Message routing
- Error handling with fallbacks

### 4. Injected Script (injected.js)

**Purpose**: Runs in page context with elevated privileges

**Responsibilities**:
- Monitor form submissions
- Detect password fields
- Monitor clipboard access
- Detect login forms
- Collect sensitive interaction data

**Key Features**:
- Form monitoring
- Password field detection
- Clipboard access tracking
- Login form detection

### 5. Utility Modules

#### Logger (utils/logger.js)
- Centralized logging
- Multiple log levels (DEBUG, INFO, WARN, ERROR)
- In-memory and persistent storage
- Console output

#### Storage Manager (utils/storage.js)
- Promise-based Chrome storage API
- Local and sync storage support
- Batch operations
- Type-safe access

#### API Client (utils/api.js)
- HTTP request handling
- Automatic retry logic
- Timeout management
- Endpoint helpers

#### Config (config.js)
- Centralized configuration
- Feature flags
- Threshold settings
- API endpoints

## Data Flow

### URL Analysis Flow

```
User navigates to URL
        ↓
Web Navigation Listener (background.js)
        ↓
Check Cache (local storage)
        ↓
Cache Hit? → Return cached result
        ↓
Cache Miss → Send to API
        ↓
Backend Analysis
        ↓
Receive Result
        ↓
Cache Result (24-hour TTL)
        ↓
Send to Content Script
        ↓
Display Alert (if phishing)
```

### Form Submission Flow

```
User submits form
        ↓
Content Script intercepts
        ↓
Send to Background (analyzeURL)
        ↓
Check Cache
        ↓
Get Analysis Result
        ↓
Phishing detected?
        ↓
Yes → Block form, show modal
        ↓
No → Allow submission
```

### Feedback Flow

```
User provides feedback
        ↓
Popup collects verdict
        ↓
Send to Background (submitFeedback)
        ↓
Send to API
        ↓
API stores feedback
        ↓
Triggers model retraining
        ↓
User confirmation
```

## Message Protocol

### Background ↔ Content Script

**Message Format**:
```javascript
{
  action: 'analyzeURL' | 'displayThreatAlert' | 'blockFormSubmission',
  url: string,
  result: DetectionResult,
  context: object
}
```

**Example**:
```javascript
// Content → Background
chrome.runtime.sendMessage({
  action: 'analyzeURL',
  url: 'https://example.com'
});

// Background → Content
chrome.tabs.sendMessage(tabId, {
  action: 'displayThreatAlert',
  result: { verdict: 'PHISHING', confidence: 0.95 }
});
```

## Storage Schema

### Local Storage

```javascript
{
  // Cache entries
  'phishing_cache_https://example.com': {
    data: DetectionResult,
    timestamp: number
  },
  
  // Domain cache
  'domainCache': {
    'example.com': {
      reputation: ReputationScore,
      timestamp: number
    }
  },
  
  // URL cache
  'urlCache': {
    'https://example.com': {
      verdict: string,
      timestamp: number
    }
  },
  
  // Initialization flag
  'cacheInitialized': boolean,
  
  // Extension logs
  'extensionLogs': LogEntry[]
}
```

### Sync Storage

```javascript
{
  // Authentication
  'authToken': string,
  
  // Settings
  'autoScan': boolean,
  'showAlerts': boolean,
  'offlineMode': boolean,
  
  // User preferences
  'theme': 'light' | 'dark',
  'language': string
}
```

## API Integration

### Authentication

All API requests include Bearer token:
```
Authorization: Bearer {authToken}
```

### Request/Response Format

**Request**:
```json
{
  "url": "https://example.com",
  "context": {
    "timestamp": "2024-01-01T00:00:00Z",
    "userAgent": "Chrome/120.0"
  }
}
```

**Response**:
```json
{
  "scanId": "uuid",
  "url": "https://example.com",
  "verdict": "PHISHING",
  "confidence": 0.95,
  "riskScore": 85.5,
  "analysisTimeMs": 45,
  "threatIntelMatches": []
}
```

## Error Handling

### API Failures

1. **Timeout**: Retry with exponential backoff (max 3 attempts)
2. **Network Error**: Use cached data if available
3. **Auth Error**: Prompt user to re-authenticate
4. **Server Error**: Log error, use fallback verdict

### Graceful Degradation

- **Offline Mode**: Use cached domain reputation only
- **API Down**: Continue with cached results
- **Cache Empty**: Conservative verdict (SUSPICIOUS)

## Performance Optimization

### Caching Strategy

- **URL Results**: 24-hour TTL
- **Domain Reputation**: 24-hour TTL
- **Max Cache Size**: 1000 entries
- **Cleanup**: Every 6 hours

### Parallel Processing

- URL analysis and cache lookup run in parallel
- Multiple URLs analyzed concurrently
- Non-blocking UI updates

### Memory Management

- Automatic cache cleanup
- Log rotation (max 500 entries)
- Efficient data structures

## Security Considerations

### Content Security Policy

- Inline scripts not allowed
- External scripts from trusted sources only
- No eval() or dynamic code execution

### Data Protection

- No sensitive data stored locally
- Authentication tokens in sync storage
- HTTPS-only API communication
- PII redaction in logs

### Isolation

- Content scripts isolated from page context
- Injected scripts have limited access
- Message passing for cross-context communication

## Testing Strategy

### Unit Tests

- Logger functionality
- Storage manager operations
- API client request handling
- Configuration management

### Integration Tests

- Background ↔ Content script communication
- API request/response handling
- Cache operations
- Message routing

### End-to-End Tests

- URL analysis workflow
- Form submission blocking
- Feedback submission
- Settings persistence

## Deployment

### Build Process

```bash
npm install
npm run build
```

### Loading in Chrome

1. Open `chrome://extensions/`
2. Enable "Developer mode"
3. Click "Load unpacked"
4. Select extension directory

### Distribution

- Chrome Web Store submission
- Manifest v3 compliance
- Security review process

## Future Enhancements

- Email plugin integration
- SMS phishing detection
- Visual phishing detection
- Graph-based campaign detection
- Advanced threat intelligence
- Machine learning model updates
- Offline mode improvements
- Performance optimizations
