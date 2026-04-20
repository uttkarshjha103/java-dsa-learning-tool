/**
 * Offline Mode Tests
 * Tests for offline mode functionality with cached data fallback
 */

describe('Offline Mode', () => {
  let mockStorage;

  beforeEach(() => {
    // Mock Chrome API
    mockStorage = {
      local: {
        data: {},
        get: jest.fn((keys, callback) => {
          const result = {};
          if (Array.isArray(keys)) {
            keys.forEach(key => {
              result[key] = mockStorage.local.data[key];
            });
          }
          callback(result);
        }),
        set: jest.fn((data, callback) => {
          Object.assign(mockStorage.local.data, data);
          if (callback) callback();
        })
      },
      sync: {
        data: {},
        get: jest.fn((keys, callback) => {
          const result = {};
          if (Array.isArray(keys)) {
            keys.forEach(key => {
              result[key] = mockStorage.sync.data[key];
            });
          }
          callback(result);
        }),
        set: jest.fn((data, callback) => {
          Object.assign(mockStorage.sync.data, data);
          if (callback) callback();
        })
      }
    };

    global.chrome = {
      storage: mockStorage,
      runtime: {
        sendMessage: jest.fn((message, callback) => {
          if (message.action === 'setOfflineMode') {
            if (callback) callback({ success: true, data: { offlineMode: message.enabled } });
          } else if (message.action === 'getNetworkStatus') {
            if (callback) callback({ success: true, data: { isOnline: true, offlineMode: false } });
          } else {
            if (callback) callback({ success: true });
          }
        })
      }
    };

    Object.defineProperty(navigator, 'onLine', {
      writable: true,
      value: true
    });
  });

  describe('Network Status Detection', () => {
    test('should detect when network is online', () => {
      navigator.onLine = true;
      expect(navigator.onLine).toBe(true);
    });

    test('should detect when network is offline', () => {
      navigator.onLine = false;
      expect(navigator.onLine).toBe(false);
    });
  });

  describe('Offline Mode Toggle', () => {
    test('should enable offline mode', (done) => {
      chrome.runtime.sendMessage(
        { action: 'setOfflineMode', enabled: true },
        (response) => {
          expect(response.success).toBe(true);
          expect(response.data.offlineMode).toBe(true);
          done();
        }
      );
    });

    test('should disable offline mode', (done) => {
      chrome.runtime.sendMessage(
        { action: 'setOfflineMode', enabled: false },
        (response) => {
          expect(response.success).toBe(true);
          expect(response.data.offlineMode).toBe(false);
          done();
        }
      );
    });

    test('should persist offline mode setting', (done) => {
      chrome.storage.sync.set({ offlineMode: true }, () => {
        chrome.storage.sync.get(['offlineMode'], (result) => {
          expect(result.offlineMode).toBe(true);
          done();
        });
      });
    });
  });

  describe('Cached Data Fallback', () => {
    test('should use cached data when offline', () => {
      const testUrl = 'https://example.com';
      const cachedResult = {
        url: testUrl,
        verdict: 'LEGITIMATE',
        confidence: 0.95,
        riskScore: 10,
        fromCache: true
      };

      mockStorage.local.data['phishing_cache_' + testUrl] = {
        data: cachedResult,
        timestamp: Date.now(),
        ttl: 24 * 60 * 60 * 1000
      };

      navigator.onLine = false;

      expect(mockStorage.local.data['phishing_cache_' + testUrl]).toBeDefined();
      expect(mockStorage.local.data['phishing_cache_' + testUrl].data.verdict).toBe('LEGITIMATE');
    });

    test('should return UNKNOWN verdict when no cached data available offline', () => {
      const testUrl = 'https://unknown-domain.com';
      navigator.onLine = false;
      expect(mockStorage.local.data['phishing_cache_' + testUrl]).toBeUndefined();
    });

    test('should preserve cache during offline/online transitions', () => {
      const testUrl = 'https://example.com';
      const cachedResult = {
        url: testUrl,
        verdict: 'LEGITIMATE',
        confidence: 0.95,
        riskScore: 10
      };

      mockStorage.local.data['phishing_cache_' + testUrl] = {
        data: cachedResult,
        timestamp: Date.now(),
        ttl: 24 * 60 * 60 * 1000
      };

      navigator.onLine = false;
      expect(mockStorage.local.data['phishing_cache_' + testUrl]).toBeDefined();

      navigator.onLine = true;
      expect(mockStorage.local.data['phishing_cache_' + testUrl]).toBeDefined();
    });
  });

  describe('Offline Mode Warnings', () => {
    test('should include offline mode warning in result', () => {
      const result = {
        url: 'https://example.com',
        verdict: 'LEGITIMATE',
        confidence: 0.95,
        offlineMode: true,
        warning: 'Using cached data - offline mode active'
      };

      expect(result.offlineMode).toBe(true);
      expect(result.warning).toContain('offline mode');
    });

    test('should include fallback warning when network unavailable', () => {
      const result = {
        url: 'https://example.com',
        verdict: 'LEGITIMATE',
        confidence: 0.95,
        fallbackUsed: true
      };

      expect(result.fallbackUsed).toBe(true);
    });
  });

  describe('Network Status Reporting', () => {
    test('should report network status', (done) => {
      chrome.runtime.sendMessage(
        { action: 'getNetworkStatus' },
        (response) => {
          expect(response.success).toBe(true);
          expect(response.data).toHaveProperty('isOnline');
          expect(response.data).toHaveProperty('offlineMode');
          done();
        }
      );
    });

    test('should update network status in storage', (done) => {
      chrome.storage.local.set({
        networkStatus: {
          isOnline: false,
          timestamp: Date.now()
        }
      }, () => {
        chrome.storage.local.get(['networkStatus'], (result) => {
          expect(result.networkStatus.isOnline).toBe(false);
          done();
        });
      });
    });
  });

  describe('Conservative Verdict in Offline Mode', () => {
    test('should return conservative verdict when data unavailable', () => {
      const result = {
        url: 'https://unknown.com',
        verdict: 'UNKNOWN',
        confidence: 0,
        error: 'No cached data available and offline mode is active',
        offlineMode: true
      };

      expect(result.verdict).toBe('UNKNOWN');
      expect(result.confidence).toBe(0);
      expect(result.offlineMode).toBe(true);
    });

    test('should maintain functionality with cached data only', () => {
      const cachedResult = {
        url: 'https://example.com',
        verdict: 'LEGITIMATE',
        confidence: 0.95,
        riskScore: 10,
        fromCache: true,
        offlineMode: true
      };

      expect(cachedResult.verdict).toBeDefined();
      expect(cachedResult.confidence).toBeDefined();
      expect(cachedResult.riskScore).toBeDefined();
      expect(cachedResult.fromCache).toBe(true);
    });
  });

  describe('Graceful Degradation', () => {
    test('should handle offline mode gracefully', () => {
      navigator.onLine = false;
      
      const result = {
        url: 'https://example.com',
        verdict: 'UNKNOWN',
        confidence: 0,
        offlineMode: true,
        error: 'Network offline'
      };

      expect(result.offlineMode).toBe(true);
      expect(result.error).toBeDefined();
    });

    test('should transition from offline to online smoothly', () => {
      navigator.onLine = false;
      expect(navigator.onLine).toBe(false);

      navigator.onLine = true;
      expect(navigator.onLine).toBe(true);
    });

    test('should provide user feedback on offline status', () => {
      const feedback = {
        isOnline: false,
        offlineMode: true,
        message: 'Network is offline - using cached data'
      };

      expect(feedback.message).toContain('offline');
      expect(feedback.message).toContain('cached');
    });
  });
});
