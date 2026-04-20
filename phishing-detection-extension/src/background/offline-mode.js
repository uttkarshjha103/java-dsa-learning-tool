/**
 * Offline Mode Implementation
 * Handles offline detection and cached data fallback
 */

class OfflineMode {
  constructor() {
    this.isOnline = navigator.onLine;
    this.offlineModeEnabled = false;
    this.cachePrefix = 'phishing_cache_';
    this.cacheTTL = 24 * 60 * 60 * 1000; // 24 hours
    
    this.init();
  }

  init() {
    // Listen for online/offline events
    window.addEventListener('online', () => this.handleOnline());
    window.addEventListener('offline', () => this.handleOffline());
    
    // Load offline mode setting
    this.loadSettings();
    
    // Set up periodic cache cleanup
    setInterval(() => this.cleanupExpiredCache(), 60 * 60 * 1000); // Every hour
  }

  loadSettings() {
    chrome.storage.sync.get(['offlineMode'], (result) => {
      this.offlineModeEnabled = result.offlineMode || false;
    });
  }

  handleOnline() {
    this.isOnline = true;
    console.log('[OfflineMode] Network is online');
    
    // Update network status in storage
    chrome.storage.local.set({
      networkStatus: {
        isOnline: true,
        timestamp: Date.now()
      }
    });
    
    // Notify popup
    chrome.runtime.sendMessage({
      action: 'networkStatusChanged',
      isOnline: true
    });
  }

  handleOffline() {
    this.isOnline = false;
    console.log('[OfflineMode] Network is offline');
    
    // Update network status in storage
    chrome.storage.local.set({
      networkStatus: {
        isOnline: false,
        timestamp: Date.now()
      }
    });
    
    // Notify popup
    chrome.runtime.sendMessage({
      action: 'networkStatusChanged',
      isOnline: false
    });
  }

  async setOfflineMode(enabled) {
    this.offlineModeEnabled = enabled;
    
    return new Promise((resolve) => {
      chrome.storage.sync.set({ offlineMode: enabled }, () => {
        console.log(`[OfflineMode] Offline mode ${enabled ? 'enabled' : 'disabled'}`);
        resolve({ success: true, offlineMode: enabled });
      });
    });
  }

  getNetworkStatus() {
    return {
      isOnline: this.isOnline,
      offlineMode: this.offlineModeEnabled
    };
  }

  async cacheResult(url, result) {
    const cacheKey = this.cachePrefix + url;
    const cacheEntry = {
      data: result,
      timestamp: Date.now(),
      ttl: this.cacheTTL
    };

    return new Promise((resolve) => {
      chrome.storage.local.set({ [cacheKey]: cacheEntry }, () => {
        console.log(`[OfflineMode] Cached result for ${url}`);
        resolve();
      });
    });
  }

  async getCachedResult(url) {
    const cacheKey = this.cachePrefix + url;

    return new Promise((resolve) => {
      chrome.storage.local.get([cacheKey], (result) => {
        const cacheEntry = result[cacheKey];
        
        if (!cacheEntry) {
          resolve(null);
          return;
        }

        // Check if cache is expired
        const age = Date.now() - cacheEntry.timestamp;
        if (age > cacheEntry.ttl) {
          console.log(`[OfflineMode] Cache expired for ${url}`);
          this.removeCachedResult(url);
          resolve(null);
          return;
        }

        console.log(`[OfflineMode] Using cached result for ${url}`);
        resolve({
          ...cacheEntry.data,
          fromCache: true,
          cacheAge: age,
          offlineMode: !this.isOnline
        });
      });
    });
  }

  async removeCachedResult(url) {
    const cacheKey = this.cachePrefix + url;
    
    return new Promise((resolve) => {
      chrome.storage.local.remove([cacheKey], () => {
        resolve();
      });
    });
  }

  async cleanupExpiredCache() {
    console.log('[OfflineMode] Cleaning up expired cache entries');
    
    chrome.storage.local.get(null, (items) => {
      const now = Date.now();
      const keysToRemove = [];

      for (const [key, value] of Object.entries(items)) {
        if (key.startsWith(this.cachePrefix)) {
          const age = now - value.timestamp;
          if (age > value.ttl) {
            keysToRemove.push(key);
          }
        }
      }

      if (keysToRemove.length > 0) {
        chrome.storage.local.remove(keysToRemove, () => {
          console.log(`[OfflineMode] Removed ${keysToRemove.length} expired cache entries`);
        });
      }
    });
  }

  async analyzeWithFallback(url, analyzeFunction) {
    // If online and offline mode is not forced, use normal analysis
    if (this.isOnline && !this.offlineModeEnabled) {
      try {
        const result = await analyzeFunction(url);
        // Cache the result for offline use
        await this.cacheResult(url, result);
        return result;
      } catch (error) {
        console.error('[OfflineMode] Analysis failed, trying cache:', error);
        // Fall back to cache if analysis fails
        const cachedResult = await this.getCachedResult(url);
        if (cachedResult) {
          return {
            ...cachedResult,
            warning: 'Using cached data - analysis failed'
          };
        }
        throw error;
      }
    }

    // Offline or offline mode enabled - use cache
    const cachedResult = await this.getCachedResult(url);
    
    if (cachedResult) {
      return {
        ...cachedResult,
        warning: this.isOnline 
          ? 'Using cached data - offline mode active'
          : 'Using cached data - network offline'
      };
    }

    // No cached data available
    return {
      url: url,
      verdict: 'UNKNOWN',
      confidence: 0,
      riskScore: 0,
      error: 'No cached data available and network is offline',
      offlineMode: true,
      warning: 'Cannot analyze URL - no network connection and no cached data'
    };
  }

  async getCacheStats() {
    return new Promise((resolve) => {
      chrome.storage.local.get(null, (items) => {
        const cacheEntries = Object.entries(items)
          .filter(([key]) => key.startsWith(this.cachePrefix));
        
        const stats = {
          totalEntries: cacheEntries.length,
          totalSize: JSON.stringify(cacheEntries).length,
          oldestEntry: null,
          newestEntry: null
        };

        if (cacheEntries.length > 0) {
          const timestamps = cacheEntries.map(([, value]) => value.timestamp);
          stats.oldestEntry = new Date(Math.min(...timestamps));
          stats.newestEntry = new Date(Math.max(...timestamps));
        }

        resolve(stats);
      });
    });
  }

  async clearCache() {
    return new Promise((resolve) => {
      chrome.storage.local.get(null, (items) => {
        const cacheKeys = Object.keys(items)
          .filter(key => key.startsWith(this.cachePrefix));
        
        if (cacheKeys.length > 0) {
          chrome.storage.local.remove(cacheKeys, () => {
            console.log(`[OfflineMode] Cleared ${cacheKeys.length} cache entries`);
            resolve({ cleared: cacheKeys.length });
          });
        } else {
          resolve({ cleared: 0 });
        }
      });
    });
  }
}

// Initialize offline mode
const offlineMode = new OfflineMode();

// Export for use in other scripts
if (typeof module !== 'undefined' && module.exports) {
  module.exports = OfflineMode;
}
