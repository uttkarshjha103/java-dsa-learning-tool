/**
 * Background Service Worker
 * Handles URL interception, API communication, and cache management
 * 
 * Features:
 * - Real-time URL interception via webNavigation.onBeforeNavigate
 * - Backend API communication with Bearer token authentication
 * - Exponential backoff retry logic (max 3 attempts)
 * - 5-second timeout for API requests
 * - Sub-100ms response time for cache hits
 * - Graceful fallback to cached data on API failures
 * - Comprehensive logging for debugging
 * - Local domain reputation cache with 24-hour TTL
 * - Cache statistics tracking and management
 */

// Configuration constants
const API_BASE_URL = 'http://localhost:8000/api/v1';
const CACHE_DURATION = 24 * 60 * 60 * 1000; // 24 hours
const CACHE_KEY_PREFIX = 'phishing_cache_';
const API_TIMEOUT = 5000; // 5 seconds
const MAX_RETRY_ATTEMPTS = 3;
const INITIAL_RETRY_DELAY = 1000; // 1 second
const CACHE_CLEANUP_INTERVAL = 6 * 60 * 60 * 1000; // 6 hours
const MAX_CACHE_SIZE = 5 * 1024 * 1024; // 5MB max cache size
const DOMAIN_CACHE_KEY = 'domainReputationCache';
const CACHE_STATS_KEY = 'cacheStatistics';
const OFFLINE_MODE_KEY = 'offlineMode';
const NETWORK_STATUS_KEY = 'networkStatus';

// Tracking for pending requests to avoid duplicate API calls
const pendingRequests = new Map();

// Offline mode state
let offlineMode = false;
let isOnline = navigator.onLine;

/**
 * Logger utility for consistent logging
 */
const Logger = {
  log: (message, data = null) => {
    const timestamp = new Date().toISOString();
    console.log(`[${timestamp}] [INFO] ${message}`, data || '');
  },
  
  error: (message, error = null) => {
    const timestamp = new Date().toISOString();
    console.error(`[${timestamp}] [ERROR] ${message}`, error || '');
  },
  
  warn: (message, data = null) => {
    const timestamp = new Date().toISOString();
    console.warn(`[${timestamp}] [WARN] ${message}`, data || '');
  },
  
  debug: (message, data = null) => {
    const timestamp = new Date().toISOString();
    console.debug(`[${timestamp}] [DEBUG] ${message}`, data || '');
  }
};

/**
 * Domain Reputation Cache Manager
 * Provides efficient O(1) lookup for domain reputation scores
 * Implements 24-hour TTL, cache statistics, and storage management
 */
class DomainReputationCache {
  constructor() {
    this.cache = new Map(); // In-memory cache for fast lookups
    this.initialized = false;
  }

  /**
   * Initialize cache from Chrome storage
   */
  async initialize() {
    return new Promise((resolve) => {
      chrome.storage.local.get([DOMAIN_CACHE_KEY, CACHE_STATS_KEY], (result) => {
        const cachedData = result[DOMAIN_CACHE_KEY] || {};
        
        // Load cache into memory
        for (const [domain, entry] of Object.entries(cachedData)) {
          this.cache.set(domain, entry);
        }
        
        this.initialized = true;
        Logger.log(`Domain reputation cache initialized with ${this.cache.size} entries`);
        resolve();
      });
    });
  }

  /**
   * Get domain reputation from cache (O(1) lookup)
   * Returns null if not found or expired
   */
  get(domain) {
    if (!domain || typeof domain !== 'string') {
      return null;
    }

    const entry = this.cache.get(domain.toLowerCase());
    
    if (!entry) {
      return null;
    }

    // Check if entry has expired
    if (Date.now() - entry.timestamp > CACHE_DURATION) {
      this.cache.delete(domain.toLowerCase());
      this.updateStats('expirations');
      return null;
    }

    this.updateStats('hits');
    return entry.reputation;
  }

  /**
   * Set domain reputation in cache
   * Includes reputation score, confidence, and timestamp
   */
  async set(domain, reputation) {
    if (!domain || typeof domain !== 'string') {
      throw new Error('Invalid domain');
    }

    if (!reputation || typeof reputation !== 'object') {
      throw new Error('Invalid reputation object');
    }

    const normalizedDomain = domain.toLowerCase();
    const entry = {
      reputation: reputation,
      timestamp: Date.now(),
      ttl: CACHE_DURATION
    };

    // Check cache size before adding
    const currentSize = this.calculateCacheSize();
    if (currentSize > MAX_CACHE_SIZE * 0.9) {
      await this.cleanup();
    }

    this.cache.set(normalizedDomain, entry);
    this.updateStats('misses'); // Count as miss since we're adding new data
    
    // Persist to Chrome storage
    await this.persistToStorage();
    
    Logger.debug(`Cached reputation for domain: ${normalizedDomain}`);
  }

  /**
   * Check if domain exists in cache and is not expired
   */
  has(domain) {
    if (!domain || typeof domain !== 'string') {
      return false;
    }

    const entry = this.cache.get(domain.toLowerCase());
    if (!entry) {
      return false;
    }

    // Check expiration
    if (Date.now() - entry.timestamp > CACHE_DURATION) {
      this.cache.delete(domain.toLowerCase());
      return false;
    }

    return true;
  }

  /**
   * Get cache statistics
   * Returns: size, hits, misses, entries count
   */
  async getStats() {
    return new Promise((resolve) => {
      chrome.storage.local.get([CACHE_STATS_KEY], (result) => {
        const stats = result[CACHE_STATS_KEY] || {
          hits: 0,
          misses: 0,
          expirations: 0,
          cleanups: 0,
          totalRequests: 0
        };
        
        stats.size = this.calculateCacheSize();
        stats.entriesCount = this.cache.size;
        stats.hitRate = stats.totalRequests > 0 
          ? ((stats.hits / stats.totalRequests) * 100).toFixed(2) + '%'
          : '0%';
        
        resolve(stats);
      });
    });
  }

  /**
   * Calculate current cache size in bytes
   */
  calculateCacheSize() {
    let size = 0;
    for (const [domain, entry] of this.cache.entries()) {
      size += domain.length + JSON.stringify(entry).length;
    }
    return size;
  }

  /**
   * Clean up expired entries
   * Removes entries older than 24 hours
   */
  async cleanup() {
    const now = Date.now();
    let removedCount = 0;

    for (const [domain, entry] of this.cache.entries()) {
      if (now - entry.timestamp > CACHE_DURATION) {
        this.cache.delete(domain);
        removedCount++;
      }
    }

    if (removedCount > 0) {
      await this.persistToStorage();
      this.updateStats('cleanups');
      Logger.log(`Cleaned up ${removedCount} expired domain reputation entries`);
    }

    return removedCount;
  }

  /**
   * Clear entire cache
   */
  async clear() {
    const count = this.cache.size;
    this.cache.clear();
    
    return new Promise((resolve) => {
      chrome.storage.local.remove([DOMAIN_CACHE_KEY], () => {
        Logger.log(`Cleared domain reputation cache (${count} entries removed)`);
        resolve(count);
      });
    });
  }

  /**
   * Reset cache statistics
   */
  async resetStats() {
    return new Promise((resolve) => {
      const emptyStats = {
        hits: 0,
        misses: 0,
        expirations: 0,
        cleanups: 0,
        totalRequests: 0
      };
      
      chrome.storage.local.set({ [CACHE_STATS_KEY]: emptyStats }, () => {
        Logger.log('Cache statistics reset');
        resolve();
      });
    });
  }

  /**
   * Get all cached domains
   */
  getAllDomains() {
    const domains = [];
    for (const [domain, entry] of this.cache.entries()) {
      if (Date.now() - entry.timestamp <= CACHE_DURATION) {
        domains.push({
          domain: domain,
          reputation: entry.reputation,
          timestamp: entry.timestamp,
          age: Date.now() - entry.timestamp
        });
      }
    }
    return domains;
  }

  /**
   * Persist cache to Chrome storage
   */
  async persistToStorage() {
    return new Promise((resolve) => {
      const cacheData = {};
      for (const [domain, entry] of this.cache.entries()) {
        cacheData[domain] = entry;
      }
      
      chrome.storage.local.set({ [DOMAIN_CACHE_KEY]: cacheData }, () => {
        resolve();
      });
    });
  }

  /**
   * Update cache statistics
   */
  updateStats(statName) {
    chrome.storage.local.get([CACHE_STATS_KEY], (result) => {
      const stats = result[CACHE_STATS_KEY] || {
        hits: 0,
        misses: 0,
        expirations: 0,
        cleanups: 0,
        totalRequests: 0
      };
      
      if (statName in stats) {
        stats[statName]++;
      }
      stats.totalRequests++;
      
      chrome.storage.local.set({ [CACHE_STATS_KEY]: stats });
    });
  }

  /**
   * Get cache size in MB
   */
  getCacheSizeInMB() {
    return (this.calculateCacheSize() / (1024 * 1024)).toFixed(2);
  }

  /**
   * Check if cache is approaching size limit
   */
  isNearSizeLimit() {
    return this.calculateCacheSize() > MAX_CACHE_SIZE * 0.8;
  }
}

// Initialize global cache instance
const domainCache = new DomainReputationCache();

/**
 * Initialize background service worker
 */
chrome.runtime.onInstalled.addListener(() => {
  Logger.log('Phishing Detection Shield installed');
  initializeCache();
  domainCache.initialize().then(() => {
    setupPeriodicCleanup();
    setupNetworkListeners();
    loadOfflineModeSetting();
  });
});

/**
 * Setup network connectivity listeners
 */
function setupNetworkListeners() {
  // Listen for online/offline events
  window.addEventListener('online', handleOnline);
  window.addEventListener('offline', handleOffline);
  
  // Initial status
  updateNetworkStatus();
}

/**
 * Handle online event
 */
function handleOnline() {
  isOnline = true;
  updateNetworkStatus();
  Logger.log('Network is online');
  
  // Notify popup of network status change
  chrome.runtime.sendMessage({
    action: 'networkStatusChanged',
    isOnline: true,
    offlineMode: offlineMode
  }).catch(() => {
    // Popup may not be open, ignore error
  });
}

/**
 * Handle offline event
 */
function handleOffline() {
  isOnline = false;
  updateNetworkStatus();
  Logger.warn('Network is offline');
  
  // Notify popup of network status change
  chrome.runtime.sendMessage({
    action: 'networkStatusChanged',
    isOnline: false,
    offlineMode: offlineMode
  }).catch(() => {
    // Popup may not be open, ignore error
  });
}

/**
 * Update network status in storage
 */
function updateNetworkStatus() {
  chrome.storage.local.set({
    [NETWORK_STATUS_KEY]: {
      isOnline: isOnline,
      timestamp: Date.now()
    }
  });
}

/**
 * Load offline mode setting from storage
 */
function loadOfflineModeSetting() {
  chrome.storage.sync.get([OFFLINE_MODE_KEY], (result) => {
    offlineMode = result[OFFLINE_MODE_KEY] || false;
    Logger.log(`Offline mode loaded: ${offlineMode}`);
  });
}

/**
 * Initialize local cache storage
 */
function initializeCache() {
  chrome.storage.local.get(['cacheInitialized'], (result) => {
    if (!result.cacheInitialized) {
      chrome.storage.local.set({
        cacheInitialized: true,
        domainCache: {},
        urlCache: {},
        stats: {
          cacheHits: 0,
          cacheMisses: 0,
          apiCalls: 0,
          apiErrors: 0,
          retries: 0
        }
      });
      Logger.log('Cache initialized');
    }
  });
}

/**
 * Setup periodic cache cleanup
 */
function setupPeriodicCleanup() {
  chrome.alarms.create('cleanupCache', { periodInMinutes: 360 });
  chrome.alarms.onAlarm.addListener((alarm) => {
    if (alarm.name === 'cleanupCache') {
      cleanupExpiredCache();
    }
  });
}

/**
 * Listen for messages from content scripts and popup
 */
chrome.runtime.onMessage.addListener((request, sender, sendResponse) => {
  if (request.action === 'analyzeURL') {
    analyzeURL(request.url, request.context)
      .then(result => sendResponse({ success: true, data: result }))
      .catch(error => sendResponse({ success: false, error: error.message }));
    return true; // Keep channel open for async response
  }

  if (request.action === 'submitFeedback') {
    submitFeedback(request.scanId, request.feedback)
      .then(result => sendResponse({ success: true, data: result }))
      .catch(error => sendResponse({ success: false, error: error.message }));
    return true;
  }

  if (request.action === 'reportPhishing') {
    reportPhishing(request.url, request.details)
      .then(result => sendResponse({ success: true, data: result }))
      .catch(error => sendResponse({ success: false, error: error.message }));
    return true;
  }

  if (request.action === 'getCachedReputation') {
    getCachedReputation(request.domain)
      .then(result => sendResponse({ success: true, data: result }))
      .catch(error => sendResponse({ success: false, error: error.message }));
    return true;
  }

  if (request.action === 'getStats') {
    getStats()
      .then(result => sendResponse({ success: true, data: result }))
      .catch(error => sendResponse({ success: false, error: error.message }));
    return true;
  }

  if (request.action === 'getDomainCacheStats') {
    domainCache.getStats()
      .then(result => sendResponse({ success: true, data: result }))
      .catch(error => sendResponse({ success: false, error: error.message }));
    return true;
  }

  if (request.action === 'clearDomainCache') {
    domainCache.clear()
      .then(result => sendResponse({ success: true, data: { cleared: result } }))
      .catch(error => sendResponse({ success: false, error: error.message }));
    return true;
  }

  if (request.action === 'cleanupDomainCache') {
    domainCache.cleanup()
      .then(result => sendResponse({ success: true, data: { removed: result } }))
      .catch(error => sendResponse({ success: false, error: error.message }));
    return true;
  }

  if (request.action === 'getAllCachedDomains') {
    const domains = domainCache.getAllDomains();
    sendResponse({ success: true, data: domains });
    return true;
  }

  if (request.action === 'resetDomainCacheStats') {
    domainCache.resetStats()
      .then(result => sendResponse({ success: true, data: result }))
      .catch(error => sendResponse({ success: false, error: error.message }));
    return true;
  }

  if (request.action === 'setOfflineMode') {
    offlineMode = request.enabled;
    chrome.storage.sync.set({ [OFFLINE_MODE_KEY]: offlineMode });
    Logger.log(`Offline mode set to: ${offlineMode}`);
    sendResponse({ success: true, data: { offlineMode: offlineMode } });
    return true;
  }

  if (request.action === 'getNetworkStatus') {
    sendResponse({
      success: true,
      data: {
        isOnline: isOnline,
        offlineMode: offlineMode
      }
    });
    return true;
  }
});

/**
 * Analyze URL with caching and retry logic
 * Ensures sub-100ms response time for cache hits
 * Supports offline mode with cached data fallback
 */
async function analyzeURL(url, context = {}) {
  const startTime = performance.now();
  
  try {
    // Validate URL
    if (!url || typeof url !== 'string') {
      throw new Error('Invalid URL provided');
    }

    // Check cache first (should be <100ms)
    const cached = await getCachedResult(url);
    if (cached) {
      const responseTime = performance.now() - startTime;
      Logger.log(`Cache hit for URL: ${url} (${responseTime.toFixed(2)}ms)`);
      updateStats('cacheHits');
      
      // Also cache domain reputation if available
      try {
        const domain = new URL(url).hostname;
        if (cached.domainReputation) {
          await domainCache.set(domain, cached.domainReputation);
        }
      } catch (e) {
        Logger.debug('Could not extract domain from URL for reputation caching');
      }
      
      return { ...cached, fromCache: true, responseTimeMs: responseTime };
    }

    updateStats('cacheMisses');

    // If offline mode is enabled or network is offline, use cached data only
    if (offlineMode || !isOnline) {
      Logger.warn(`Offline mode active (offlineMode: ${offlineMode}, isOnline: ${isOnline}). Using cached data only.`);
      
      // Try to get cached result
      const fallback = await getCachedResult(url);
      if (fallback) {
        const responseTime = performance.now() - startTime;
        return {
          ...fallback,
          fromCache: true,
          offlineMode: true,
          responseTimeMs: responseTime,
          warning: 'Using cached data - offline mode active'
        };
      }
      
      // No cached data available
      return {
        url: url,
        verdict: 'UNKNOWN',
        confidence: 0,
        error: 'No cached data available and offline mode is active',
        fromCache: false,
        offlineMode: true,
        responseTimeMs: performance.now() - startTime
      };
    }

    // Check if request is already pending to avoid duplicate API calls
    if (pendingRequests.has(url)) {
      Logger.debug(`Waiting for pending request: ${url}`);
      return pendingRequests.get(url);
    }

    // Create promise for this request
    const requestPromise = performAPIAnalysis(url, context);
    pendingRequests.set(url, requestPromise);

    try {
      const result = await requestPromise;
      const responseTime = performance.now() - startTime;
      result.responseTimeMs = responseTime;
      
      // Cache the result
      await cacheResult(url, result);
      
      // Cache domain reputation separately for fast lookups
      try {
        const domain = new URL(url).hostname;
        if (result.domainReputation) {
          await domainCache.set(domain, result.domainReputation);
        }
      } catch (e) {
        Logger.debug('Could not extract domain from URL for reputation caching');
      }
      
      Logger.log(`API analysis completed for URL: ${url} (${responseTime.toFixed(2)}ms)`);
      
      return result;
    } finally {
      pendingRequests.delete(url);
    }
  } catch (error) {
    Logger.error(`URL analysis error for ${url}:`, error);
    updateStats('apiErrors');
    
    // Fall back to local cache if API fails
    const fallback = await getCachedResult(url);
    if (fallback) {
      Logger.log(`Falling back to cached data for URL: ${url}`);
      return { ...fallback, fromCache: true, fallbackUsed: true };
    }
    
    // Return error response
    return {
      url: url,
      verdict: 'UNKNOWN',
      confidence: 0,
      error: error.message,
      fromCache: false,
      fallbackUsed: false
    };
  }
}

/**
 * Perform API analysis with retry logic and timeout
 */
async function performAPIAnalysis(url, context = {}) {
  let lastError;
  
  for (let attempt = 0; attempt < MAX_RETRY_ATTEMPTS; attempt++) {
    try {
      updateStats('apiCalls');
      
      const result = await makeAPIRequest(
        '/analyze/url',
        {
          method: 'POST',
          body: { url, context }
        },
        API_TIMEOUT
      );
      
      Logger.log(`API analysis successful on attempt ${attempt + 1} for URL: ${url}`);
      return result;
    } catch (error) {
      lastError = error;
      
      if (attempt < MAX_RETRY_ATTEMPTS - 1) {
        const delay = INITIAL_RETRY_DELAY * Math.pow(2, attempt);
        Logger.warn(`API analysis failed on attempt ${attempt + 1}, retrying in ${delay}ms:`, error.message);
        updateStats('retries');
        await sleep(delay);
      } else {
        Logger.error(`API analysis failed after ${MAX_RETRY_ATTEMPTS} attempts for URL: ${url}`, error);
      }
    }
  }
  
  throw lastError;
}

/**
 * Make API request with timeout handling
 */
async function makeAPIRequest(endpoint, options = {}, timeout = API_TIMEOUT) {
  const url = `${API_BASE_URL}${endpoint}`;
  const authToken = await getAuthToken();
  
  const config = {
    method: options.method || 'GET',
    headers: {
      'Content-Type': 'application/json',
      ...(authToken && { 'Authorization': `Bearer ${authToken}` }),
      ...options.headers
    }
  };

  if (options.body) {
    config.body = JSON.stringify(options.body);
  }

  // Create abort controller for timeout
  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), timeout);

  try {
    const response = await fetch(url, {
      ...config,
      signal: controller.signal
    });

    clearTimeout(timeoutId);

    if (!response.ok) {
      throw new Error(`HTTP ${response.status}: ${response.statusText}`);
    }

    return await response.json();
  } catch (error) {
    clearTimeout(timeoutId);
    
    if (error.name === 'AbortError') {
      throw new Error(`API request timeout after ${timeout}ms`);
    }
    
    throw error;
  }
}

/**
 * Submit user feedback on analysis verdict
 */
async function submitFeedback(scanId, feedback) {
  try {
    Logger.log(`Submitting feedback for scan: ${scanId}`);
    
    const result = await makeAPIRequest('/feedback', {
      method: 'POST',
      body: {
        scanId: scanId,
        userVerdict: feedback.verdict,
        confidence: feedback.confidence,
        reason: feedback.reason
      }
    });

    Logger.log(`Feedback submitted successfully for scan: ${scanId}`);
    return result;
  } catch (error) {
    Logger.error(`Feedback submission error for scan ${scanId}:`, error);
    throw error;
  }
}

/**
 * Report phishing URL to backend
 */
async function reportPhishing(url, details = {}) {
  try {
    Logger.log(`Reporting phishing URL: ${url}`);
    
    const result = await makeAPIRequest('/report', {
      method: 'POST',
      body: {
        url: url,
        reportType: details.type || 'phishing',
        description: details.description,
        timestamp: new Date().toISOString()
      }
    });

    Logger.log(`Phishing report submitted successfully for URL: ${url}`);
    return result;
  } catch (error) {
    Logger.error(`Phishing report error for URL ${url}:`, error);
    throw error;
  }
}

/**
 * Get cached analysis result for URL
 */
async function getCachedResult(url) {
  return new Promise((resolve) => {
    chrome.storage.local.get([CACHE_KEY_PREFIX + url], (result) => {
      const cached = result[CACHE_KEY_PREFIX + url];
      if (cached && Date.now() - cached.timestamp < CACHE_DURATION) {
        resolve(cached.data);
      } else {
        resolve(null);
      }
    });
  });
}

/**
 * Cache analysis result with TTL
 */
async function cacheResult(url, data) {
  return new Promise((resolve) => {
    const cacheData = {
      [CACHE_KEY_PREFIX + url]: {
        data: data,
        timestamp: Date.now(),
        ttl: CACHE_DURATION
      }
    };
    chrome.storage.local.set(cacheData, () => {
      Logger.debug(`Cached result for URL: ${url}`);
      resolve();
    });
  });
}

/**
 * Get cached domain reputation
 */
async function getCachedReputation(domain) {
  if (!domain || typeof domain !== 'string') {
    throw new Error('Invalid domain');
  }

  const reputation = domainCache.get(domain);
  if (reputation) {
    Logger.debug(`Domain reputation cache hit for: ${domain}`);
    return reputation;
  }

  Logger.debug(`Domain reputation cache miss for: ${domain}`);
  return null;
}

/**
 * Get authentication token from storage
 */
async function getAuthToken() {
  return new Promise((resolve) => {
    chrome.storage.sync.get(['authToken'], (result) => {
      resolve(result.authToken || '');
    });
  });
}

/**
 * Listen for web navigation events to intercept URLs
 * Monitors webNavigation.onBeforeNavigate for all URL navigations
 */
chrome.webNavigation.onBeforeNavigate.addListener((details) => {
  // Only process main frame navigations
  if (details.frameId === 0) {
    const url = details.url;
    const tabId = details.tabId;
    
    Logger.debug(`Navigation detected: ${url} (Tab: ${tabId})`);
    
    // Analyze URL in background without blocking navigation
    analyzeURL(url).then(result => {
      if (result.verdict === 'PHISHING') {
        Logger.warn(`Phishing detected: ${url}`);
        
        // Notify content script to display alert
        chrome.tabs.sendMessage(tabId, {
          action: 'displayThreatAlert',
          result: result
        }).catch((error) => {
          Logger.debug(`Could not send message to tab ${tabId}:`, error.message);
        });
      }
    }).catch(error => {
      Logger.error(`Error analyzing URL during navigation: ${url}`, error);
    });
  }
});

/**
 * Clean up expired cache entries
 */
function cleanupExpiredCache() {
  chrome.storage.local.get(null, (items) => {
    const now = Date.now();
    const keysToRemove = [];

    for (const [key, value] of Object.entries(items)) {
      if (key.startsWith(CACHE_KEY_PREFIX)) {
        if (now - value.timestamp > CACHE_DURATION) {
          keysToRemove.push(key);
        }
      }
    }

    if (keysToRemove.length > 0) {
      chrome.storage.local.remove(keysToRemove, () => {
        Logger.log(`Cleaned up ${keysToRemove.length} expired cache entries`);
      });
    }
  });

  // Also cleanup domain reputation cache
  domainCache.cleanup().catch(error => {
    Logger.error('Error during domain cache cleanup:', error);
  });
}

/**
 * Update statistics
 */
function updateStats(statName) {
  chrome.storage.local.get(['stats'], (result) => {
    const stats = result.stats || {
      cacheHits: 0,
      cacheMisses: 0,
      apiCalls: 0,
      apiErrors: 0,
      retries: 0
    };
    
    if (statName in stats) {
      stats[statName]++;
    }
    
    chrome.storage.local.set({ stats });
  });
}

/**
 * Get current statistics
 */
async function getStats() {
  return new Promise((resolve) => {
    chrome.storage.local.get(['stats'], (result) => {
      const stats = result.stats || {
        cacheHits: 0,
        cacheMisses: 0,
        apiCalls: 0,
        apiErrors: 0,
        retries: 0
      };
      
      // Add domain cache info
      domainCache.getStats().then(domainStats => {
        stats.domainCache = domainStats;
        resolve(stats);
      });
    });
  });
}

/**
 * Sleep utility for retry delays
 */
function sleep(ms) {
  return new Promise(resolve => setTimeout(resolve, ms));
}
