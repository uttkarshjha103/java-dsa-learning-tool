# Offline Mode Implementation Guide

## Overview

This document describes the offline mode functionality implemented in the Phishing Detection Shield extension. Offline mode allows the extension to continue functioning when the network is unavailable by using cached domain reputation data.

## Features Implemented

### 1. Network Connectivity Detection

**File**: `src/background/background.js`

- Uses `navigator.onLine` to detect network status
- Listens for `online` and `offline` events
- Maintains `isOnline` state variable
- Updates network status in Chrome storage

```javascript
// Network status tracking
let isOnline = navigator.onLine;

// Event listeners
window.addEventListener('online', handleOnline);
window.addEventListener('offline', handleOffline);
```

### 2. Offline Mode Toggle

**Files**: 
- `src/popup/popup.html` - Checkbox in settings
- `src/popup/popup.js` - Toggle handler
- `src/background/background.js` - Mode management

Users can enable/disable offline mode via the settings checkbox:

```html
<label>
  <input type="checkbox" id="offline-mode">
  Offline mode (cached data only)
</label>
```

When toggled, the setting is persisted to Chrome sync storage and communicated to the background script.

### 3. Cached Data Fallback

**File**: `src/background/background.js`

When offline mode is enabled or network is unavailable:

1. Check if URL result is cached
2. If cached and not expired (24-hour TTL), return cached result
3. If not cached, return UNKNOWN verdict with appropriate warning
4. Skip all API calls

```javascript
// In analyzeURL function
if (offlineMode || !isOnline) {
  Logger.warn(`Offline mode active. Using cached data only.`);
  
  const fallback = await getCachedResult(url);
  if (fallback) {
    return {
      ...fallback,
      fromCache: true,
      offlineMode: true,
      warning: 'Using cached data - offline mode active'
    };
  }
  
  return {
    url: url,
    verdict: 'UNKNOWN',
    confidence: 0,
    error: 'No cached data available and offline mode is active',
    offlineMode: true
  };
}
```

### 4. Offline Indicator in UI

**Files**:
- `src/popup/popup.js` - Network status display logic
- `src/popup/popup.css` - Styling for indicators

The popup displays visual indicators when offline:

- **Red indicator** (🔴): Network is offline
- **Yellow indicator** (⚠️): Offline mode is enabled

```javascript
function updateNetworkIndicator() {
  if (!isOnline || offlineMode) {
    const indicator = document.createElement('div');
    indicator.className = 'network-indicator';
    
    if (!isOnline) {
      indicator.innerHTML = '🔴 Offline - Using cached data only';
    } else if (offlineMode) {
      indicator.innerHTML = '⚠️ Offline mode enabled - Using cached data only';
    }
    
    urlDisplay.parentElement.appendChild(indicator);
  }
}
```

### 5. Offline/Online Transitions

**File**: `src/background/background.js`

Graceful handling of network state changes:

```javascript
function handleOnline() {
  isOnline = true;
  updateNetworkStatus();
  Logger.log('Network is online');
  
  // Notify popup of status change
  chrome.runtime.sendMessage({
    action: 'networkStatusChanged',
    isOnline: true,
    offlineMode: offlineMode
  }).catch(() => {});
}

function handleOffline() {
  isOnline = false;
  updateNetworkStatus();
  Logger.warn('Network is offline');
  
  // Notify popup of status change
  chrome.runtime.sendMessage({
    action: 'networkStatusChanged',
    isOnline: false,
    offlineMode: offlineMode
  }).catch(() => {});
}
```

### 6. Cached Data Management

**File**: `src/background/background.js`

The `DomainReputationCache` class manages cached domain data:

- **24-hour TTL**: Cached entries expire after 24 hours
- **Automatic cleanup**: Expired entries are removed periodically
- **Size management**: Cache is limited to 5MB
- **Statistics tracking**: Hit rate, miss rate, and cleanup metrics

```javascript
class DomainReputationCache {
  async set(domain, reputation) {
    const entry = {
      reputation: reputation,
      timestamp: Date.now(),
      ttl: CACHE_DURATION
    };
    
    this.cache.set(normalizedDomain, entry);
    await this.persistToStorage();
  }
  
  get(domain) {
    const entry = this.cache.get(domain.toLowerCase());
    
    if (!entry) return null;
    
    // Check if expired
    if (Date.now() - entry.timestamp > CACHE_DURATION) {
      this.cache.delete(domain.toLowerCase());
      return null;
    }
    
    return entry.reputation;
  }
}
```

### 7. Conservative Verdict Handling

When offline and no cached data is available:

- Returns `UNKNOWN` verdict
- Sets confidence to 0
- Includes error message explaining the situation
- Marks result as `offlineMode: true`

This ensures users are informed that the verdict is not based on current threat intelligence.

### 8. User Feedback

**Files**:
- `src/popup/popup.js` - Notification display
- `src/popup/popup.css` - Notification styling

Users receive notifications about offline status:

```javascript
function handleOffline() {
  isOnline = false;
  updateNetworkStatus();
  showNotification('Network is offline - using cached data', 'warning');
}

function handleOnline() {
  isOnline = true;
  updateNetworkStatus();
  showNotification('Network is online', 'success');
}
```

## Architecture

### Data Flow

```
User Action (Scan URL)
    ↓
popup.js sends analyzeURL message
    ↓
background.js receives message
    ↓
Check if offline mode or network offline?
    ├─ YES → Check cache
    │   ├─ Found → Return cached result with warning
    │   └─ Not found → Return UNKNOWN verdict
    └─ NO → Perform API analysis
        ├─ Success → Cache result and return
        └─ Failure → Fall back to cache
```

### State Management

**Background Script State**:
```javascript
let offlineMode = false;        // User-enabled offline mode
let isOnline = navigator.onLine; // Network connectivity status
```

**Storage Keys**:
- `offlineMode` (sync storage) - User preference
- `networkStatus` (local storage) - Current network state
- `domainReputationCache` (local storage) - Cached domain data
- `phishing_cache_*` (local storage) - URL analysis results

## Configuration

**File**: `src/config.js`

```javascript
cache: {
  duration: 24 * 60 * 60 * 1000,  // 24 hours
  cleanupInterval: 6 * 60 * 60 * 1000, // 6 hours
  maxSize: 1000 // Maximum cached items
}
```

## Testing

**File**: `src/background/offline-mode.test.js`

Comprehensive test suite covering:

1. **Network Status Detection**
   - Online/offline detection
   - Event handling

2. **Offline Mode Toggle**
   - Enable/disable functionality
   - Setting persistence

3. **Cached Data Fallback**
   - Cache retrieval when offline
   - Handling missing cache entries
   - Cache preservation during transitions

4. **Offline Mode Warnings**
   - Warning inclusion in results
   - Fallback warning display

5. **Network Status Reporting**
   - Status message handling
   - Storage updates

6. **Conservative Verdict**
   - UNKNOWN verdict when data unavailable
   - Functionality with cached data only

7. **Graceful Degradation**
   - Offline mode handling
   - Smooth transitions
   - User feedback

## Usage Examples

### Enabling Offline Mode

1. Open extension popup
2. Scroll to Settings section
3. Check "Offline mode (cached data only)"
4. Extension will now use only cached data

### Viewing Offline Status

- **Red indicator**: Network is offline
- **Yellow indicator**: Offline mode is enabled
- **Notification**: Appears when network status changes

### Offline Analysis

When offline:
1. User scans a URL
2. Extension checks cache
3. If cached: Returns cached verdict with warning
4. If not cached: Returns UNKNOWN verdict

## Performance Considerations

- **Cache hits**: <100ms response time
- **Cache misses offline**: Immediate UNKNOWN verdict
- **Cache cleanup**: Runs every 6 hours
- **Storage limit**: 5MB maximum cache size

## Security Considerations

- Cached data is stored in Chrome's local storage (encrypted by browser)
- No sensitive data is cached beyond domain reputation
- Cache entries expire after 24 hours
- User can manually clear cache anytime

## Future Enhancements

1. **Predictive Caching**: Pre-cache popular domains
2. **Sync Across Devices**: Sync cache across Chrome profiles
3. **Offline Analytics**: Track offline usage patterns
4. **Smart Cache Eviction**: Prioritize frequently accessed domains
5. **Offline Mode Profiles**: Different cache strategies for different scenarios

## Troubleshooting

### Cache Not Working

1. Check if offline mode is enabled
2. Verify cache has entries (check Cache Status)
3. Clear cache and rescan

### Offline Indicator Not Showing

1. Check network connectivity
2. Verify offline mode setting
3. Reload extension

### Slow Performance

1. Check cache size (may need cleanup)
2. Verify network connectivity
3. Check browser resources

## References

- Chrome Extension Storage API: https://developer.chrome.com/docs/extensions/reference/storage/
- Navigator.onLine: https://developer.mozilla.org/en-US/docs/Web/API/Navigator/onLine
- Service Workers: https://developer.chrome.com/docs/extensions/mv3/service_workers/
