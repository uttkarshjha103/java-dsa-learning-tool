# Content Script API Reference

## Overview

The enhanced content script (`src/content/content.js`) provides comprehensive threat alert display capabilities for the Phishing Detection Shield extension.

## Public Functions

### Alert Display

#### `displayThreatAlert(result)`

Displays a fixed banner alert at the top of the page.

**Parameters**:
```javascript
result: {
  url: string,              // URL being analyzed
  verdict: string,          // 'PHISHING', 'SUSPICIOUS', or 'LEGITIMATE'
  confidence: number,       // 0.0 to 1.0
  riskScore: number,        // 0 to 100
  // ... other detection data
}
```

**Returns**: void

**Example**:
```javascript
displayThreatAlert({
  url: 'https://phishing-site.com',
  verdict: 'PHISHING',
  confidence: 0.95,
  riskScore: 92
});
```

**Behavior**:
- Creates fixed banner at top of page
- Applies threat-level-specific styling
- Tracks alert to prevent duplicates
- Includes report and dismiss buttons
- Displays confidence and risk scores

---

#### `blockFormSubmission(result)`

Displays a modal dialog blocking form submission.

**Parameters**:
```javascript
result: {
  url: string,              // URL being analyzed
  verdict: string,          // 'PHISHING' or 'SUSPICIOUS'
  confidence: number,       // 0.0 to 1.0
  riskScore: number,        // 0 to 100
}
```

**Returns**: void

**Example**:
```javascript
blockFormSubmission({
  url: 'https://phishing-site.com/login',
  verdict: 'PHISHING',
  confidence: 0.92,
  riskScore: 88
});
```

**Behavior**:
- Creates semi-transparent overlay
- Displays centered modal with warning
- Prevents form submission
- Provides three action buttons:
  - Go Back (recommended)
  - Report Phishing
  - Proceed Anyway

---

#### `dismissAlert(alertContainer, alertKey)`

Dismisses an active alert with animation.

**Parameters**:
- `alertContainer` (HTMLElement): The alert DOM element
- `alertKey` (string): URL key for tracking

**Returns**: void

**Example**:
```javascript
const alert = document.getElementById('phishing-alert-container');
dismissAlert(alert, 'https://phishing-site.com');
```

**Behavior**:
- Applies slide-up animation
- Removes from DOM after animation
- Cleans up active alerts tracking

---

### Link Highlighting

#### `highlightSuspiciousLinks()`

Scans and highlights all suspicious links on the page.

**Parameters**: None

**Returns**: void

**Example**:
```javascript
highlightSuspiciousLinks();
```

**Behavior**:
- Finds all `<a>` tags with href
- Checks each link against backend API
- Applies visual indicators:
  - Red background for phishing
  - Yellow background for suspicious
- Adds hover tooltips with confidence
- Staggered requests (100ms intervals)

---

### User Actions

#### `reportPhishing(result, sourceElement)`

Reports a phishing URL to the backend.

**Parameters**:
```javascript
result: {
  url: string,              // URL to report
  verdict: string,          // Detection verdict
  confidence: number,       // Confidence score
  riskScore: number         // Risk score
}
sourceElement: HTMLElement  // Element that triggered report
```

**Returns**: void

**Example**:
```javascript
reportPhishing({
  url: 'https://phishing-site.com',
  verdict: 'PHISHING',
  confidence: 0.95,
  riskScore: 92
}, alertElement);
```

**Behavior**:
- Sends report to background script
- Shows success/error notification
- Logs report submission

---

#### `showNotification(message, type)`

Displays a temporary notification.

**Parameters**:
- `message` (string): Notification text
- `type` (string): 'success', 'error', or 'info' (default: 'info')

**Returns**: void

**Example**:
```javascript
showNotification('✓ Report submitted successfully', 'success');
showNotification('✗ Failed to submit report', 'error');
```

**Behavior**:
- Creates fixed notification at bottom-right
- Auto-removes after 4 seconds
- Color-coded by type
- Smooth animations

---

### Utility Functions

#### `getThreatLevelInfo(verdict, confidence)`

Returns threat level metadata and styling information.

**Parameters**:
- `verdict` (string): 'PHISHING', 'SUSPICIOUS', or 'LEGITIMATE'
- `confidence` (number): 0.0 to 1.0

**Returns**:
```javascript
{
  level: string,            // 'phishing', 'suspicious', or 'legitimate'
  color: string,            // Hex color code
  bgGradient: string,       // CSS gradient
  icon: string,             // Unicode emoji
  title: string,            // Alert title
  description: string       // Alert description
}
```

**Example**:
```javascript
const info = getThreatLevelInfo('PHISHING', 0.95);
console.log(info.color);      // '#ff4444'
console.log(info.icon);       // '🚨'
console.log(info.title);      // 'Phishing Alert'
```

---

## Message Handlers

### Incoming Messages

#### `displayThreatAlert` Message

Sent by background script to display alert.

**Format**:
```javascript
{
  action: 'displayThreatAlert',
  result: {
    url: string,
    verdict: string,
    confidence: number,
    riskScore: number,
    // ... other data
  }
}
```

**Handler**:
```javascript
chrome.runtime.onMessage.addListener((request, sender, sendResponse) => {
  if (request.action === 'displayThreatAlert') {
    displayThreatAlert(request.result);
    sendResponse({ success: true });
  }
});
```

---

#### `blockFormSubmission` Message

Sent by background script to block form submission.

**Format**:
```javascript
{
  action: 'blockFormSubmission',
  result: {
    url: string,
    verdict: string,
    confidence: number,
    riskScore: number
  }
}
```

---

### Outgoing Messages

#### `analyzeURL` Message

Requests URL analysis from background script.

**Format**:
```javascript
{
  action: 'analyzeURL',
  url: string,
  context: object  // Optional context data
}
```

**Response**:
```javascript
{
  success: boolean,
  data: {
    url: string,
    verdict: string,
    confidence: number,
    riskScore: number,
    fromCache: boolean,
    responseTimeMs: number
  }
}
```

---

#### `reportPhishing` Message

Submits phishing report to backend.

**Format**:
```javascript
{
  action: 'reportPhishing',
  url: string,
  details: {
    type: string,           // 'phishing'
    description: string,
    confidence: number,
    riskScore: number
  }
}
```

**Response**:
```javascript
{
  success: boolean,
  data: {
    reportId: string,
    timestamp: string,
    status: string
  }
}
```

---

## Constants

### Threat Levels

```javascript
const THREAT_LEVEL = {
  PHISHING: 'phishing',
  SUSPICIOUS: 'suspicious',
  LEGITIMATE: 'legitimate'
};
```

### DOM IDs

```javascript
const ALERT_CONTAINER_ID = 'phishing-alert-container';
const FORM_BLOCK_CONTAINER_ID = 'form-block-container';
const LINK_INDICATOR_CLASS = 'phishing-link-indicator';
```

---

## Styling Reference

### Alert Banner Colors

| Threat Level | Background | Text Color | Icon |
|---|---|---|---|
| Phishing | `#ff4444` to `#cc0000` | White | 🚨 |
| Suspicious | `#ff9800` to `#f57c00` | White | ⚠️ |
| Legitimate | `#4CAF50` to `#388E3C` | White | ✓ |

### Link Highlighting

| Threat Level | Background | Border |
|---|---|---|
| Phishing | `#ffcccc` | `2px solid #ff4444` |
| Suspicious | `#fff3cd` | `2px solid #ff9800` |

---

## Event Listeners

### Form Submission Interception

```javascript
document.addEventListener('submit', (event) => {
  // Analyzes form action URL
  // Blocks if phishing detected
  // Displays modal warning
}, true);  // Capture phase
```

### Message Listener

```javascript
chrome.runtime.onMessage.addListener((request, sender, sendResponse) => {
  // Handles messages from background script
  // Returns true for async responses
});
```

---

## Performance Considerations

### Link Checking
- Staggered at 100ms intervals
- Prevents API rate limiting
- Graceful error handling

### Alert Display
- <50ms DOM insertion
- Smooth 300ms animations
- Minimal reflows/repaints

### Memory Management
- Active alerts tracked in Map
- Cleaned up on dismissal
- No memory leaks

---

## Error Handling

### Network Errors
- Graceful fallback to cached data
- Error notifications to user
- Logging for debugging

### DOM Errors
- Safe element creation
- Null checks before manipulation
- Try-catch blocks for critical sections

---

## Browser Compatibility

- **Chrome 90+**: Full support
- **Edge 90+**: Full support
- **Firefox**: Requires manifest v2 adjustments

---

## Examples

### Complete Alert Flow

```javascript
// 1. Background script analyzes URL
chrome.runtime.sendMessage(
  { action: 'analyzeURL', url: 'https://phishing-site.com' },
  (response) => {
    if (response.success && response.data.verdict === 'PHISHING') {
      // 2. Display alert
      displayThreatAlert(response.data);
      
      // 3. User can report
      // reportPhishing(response.data, alertElement);
      
      // 4. User can dismiss
      // dismissAlert(alertElement, response.data.url);
    }
  }
);
```

### Form Submission Blocking

```javascript
// 1. User submits form
document.addEventListener('submit', (event) => {
  const form = event.target;
  const formAction = form.action || window.location.href;
  
  // 2. Analyze form target
  chrome.runtime.sendMessage(
    { action: 'analyzeURL', url: formAction },
    (response) => {
      if (response.success && response.data.verdict === 'PHISHING') {
        // 3. Block submission
        event.preventDefault();
        
        // 4. Display modal
        blockFormSubmission(response.data);
      }
    }
  );
}, true);
```

### Link Highlighting

```javascript
// 1. Find all links
const links = document.querySelectorAll('a[href]');

// 2. Check each link
links.forEach((link, index) => {
  const href = link.getAttribute('href');
  
  // 3. Stagger requests
  setTimeout(() => {
    chrome.runtime.sendMessage(
      { action: 'analyzeURL', url: href },
      (response) => {
        if (response.success && response.data.verdict === 'PHISHING') {
          // 4. Highlight link
          link.style.backgroundColor = '#ffcccc';
          link.style.borderBottom = '2px solid #ff4444';
        }
      }
    );
  }, index * 100);
});
```

---

## Debugging

### Enable Logging

All functions include console logging with `[Phishing Detection]` prefix:

```javascript
console.log('[Phishing Detection] Alert displayed for https://phishing-site.com');
console.log('[Phishing Detection] Form submission blocked');
console.log('[Phishing Detection] Suspicious link highlighted: https://...');
```

### Check Active Alerts

```javascript
// In browser console
console.log(activeAlerts);
// Map { 'https://phishing-site.com' => { container, result, threatInfo } }
```

### Inspect Alert Elements

```javascript
// In browser console
document.getElementById('phishing-alert-container');
document.getElementById('form-block-container');
```

---

## Support

For issues or questions, refer to:
- `TASK_6_3_IMPLEMENTATION.md` - Detailed implementation guide
- `ARCHITECTURE.md` - System architecture overview
- `README.md` - General extension documentation
